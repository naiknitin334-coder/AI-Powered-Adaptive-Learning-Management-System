from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsOwner
from ai_engine.services import (
    AIConfigurationError,
    AIGenerationError,
    AIProviderUnavailableError,
    explain_study_plan_topic,
    generate_topic_questions,
    get_question_generator,
)
from courses.models import Course
from courses.services import get_ordered_course_lessons
from materials.models import Material
from quizzes.serializers import QuizDetailSerializer
from quizzes.services import create_quiz_from_generated_questions
from .models import StudyPlanItem
from .serializers import (
    PracticeTopicRequestSerializer,
    StudyPlanCustomCreateSerializer,
    StudyPlanExplainRequestSerializer,
    StudyPlanItemSerializer,
    StudyPlanStatusUpdateSerializer,
)
from .services import (
    build_recommendations_for_user,
    generate_study_plan_for_user,
    sync_study_plan_for_user,
)


class RecommendationsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = build_recommendations_for_user(request.user)
        return Response(data, status=status.HTTP_200_OK)


class StudyPlanListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        items = StudyPlanItem.objects.filter(owner=request.user).select_related('material', 'course')
        if not items.exists() or request.query_params.get('sync') == '1':
            items = sync_study_plan_for_user(request.user)
        serializer = StudyPlanItemSerializer(items, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = StudyPlanCustomCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        tags = data.get('tags') or []
        topic = (data.get('topic') or (tags[0] if tags else '') or data['title']).strip()[:150]
        if topic and topic not in tags:
            tags = [topic, *tags][:5]

        item = StudyPlanItem.objects.create(
            owner=request.user,
            title=data['title'],
            topic=topic,
            tags=tags,
            priority=data['priority'],
            task_type=StudyPlanItem.TYPE_PERSONAL,
            estimated_minutes=data['estimated_minutes'],
            classification='personal',
            recommendation=f'Custom study task added to your weekly checklist: {data["title"]}.',
            reason=f'Personal priority task ({data["priority"]} priority · {data["estimated_minutes"]} min).',
            suggested_date=timezone.localdate(),
            status=StudyPlanItem.STATUS_PENDING,
        )
        return Response(StudyPlanItemSerializer(item).data, status=status.HTTP_201_CREATED)


class StudyPlanSyncView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        items = sync_study_plan_for_user(request.user)
        serializer = StudyPlanItemSerializer(items, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class StudyPlanGenerateView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'ai_generate'

    def post(self, request):
        allow_sample = bool(request.data.get('sample', False))
        result = generate_study_plan_for_user(request.user, allow_sample=allow_sample)
        serializer = StudyPlanItemSerializer(result['items'], many=True)
        return Response(
            {
                'items': serializer.data,
                'generated_count': result['generated_count'],
                'used_fallback': result['used_fallback'],
                'no_quiz_history': result['no_quiz_history'],
            },
            status=status.HTTP_200_OK,
        )


class StartTopicPracticeView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'ai_generate'

    def post(self, request):
        serializer = PracticeTopicRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        topic = data['topic'].strip()
        question_count = data['question_count']
        difficulty = data['difficulty']

        material = None
        course = None
        study_text = ''

        if data.get('material_id'):
            material = Material.objects.filter(
                id=data['material_id'],
                owner=request.user,
                processing_status=Material.STATUS_PROCESSED,
            ).first()
            if material:
                study_text = material.extracted_text

        if not study_text and data.get('course_id'):
            course = Course.objects.filter(id=data['course_id'], is_published=True).first()
            if course:
                lessons = get_ordered_course_lessons(course)
                study_text = '\n\n'.join(f'{l.title}\n{l.description}\n{l.content}' for l in lessons)

        try:
            if study_text:
                generator = get_question_generator()
                ai_result = generator.generate_questions(
                    study_text=study_text,
                    question_count=question_count,
                    difficulty=difficulty,
                    material_title=topic,
                )
            else:
                ai_result = generate_topic_questions(
                    topic=topic,
                    question_count=question_count,
                    difficulty=difficulty,
                )
        except (AIConfigurationError, AIProviderUnavailableError, AIGenerationError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        quiz = create_quiz_from_generated_questions(
            owner=request.user,
            title=f'{topic} Practice Quiz',
            difficulty=difficulty,
            generated_questions=ai_result['questions'],
            material=material,
            course=course,
        )
        payload = QuizDetailSerializer(quiz).data
        payload['quizId'] = quiz.id
        payload['used_fallback'] = ai_result['used_fallback']
        return Response(payload, status=status.HTTP_201_CREATED)


class StudyPlanExplainView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'ai_generate'

    def post(self, request):
        serializer = StudyPlanExplainRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        title = serializer.validated_data['title']
        tags = serializer.validated_data['tags']

        try:
            ai_result = explain_study_plan_topic(title=title, tags=tags)
        except AIConfigurationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except (AIProviderUnavailableError, AIGenerationError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        return Response(
            {
                'title': title,
                'tags': tags,
                'explanation': ai_result['explanation'],
                'used_fallback': ai_result['used_fallback'],
                'provider': ai_result['provider'],
            },
            status=status.HTTP_200_OK,
        )


class StudyPlanDetailUpdateView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_serializer_class(self):
        if self.request.method in ('PATCH', 'PUT'):
            return StudyPlanStatusUpdateSerializer
        return StudyPlanItemSerializer

    def get_object(self):
        obj = get_object_or_404(
            StudyPlanItem.objects.select_related('material', 'course'),
            pk=self.kwargs['pk'],
        )
        self.check_object_permissions(self.request, obj)
        return obj

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        item = serializer.save()
        return Response(StudyPlanItemSerializer(item).data, status=status.HTTP_200_OK)
