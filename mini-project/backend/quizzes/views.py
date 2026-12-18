from datetime import timedelta
from django.http import HttpResponse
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
    generate_topic_questions,
    get_question_generator,
)
from courses.models import Course
from courses.services import get_ordered_course_lessons
from materials.models import Material
from .certificates import (
    get_pass_percentage,
    issue_certificate_for_attempt,
    render_certificate_pdf,
)
from .models import Certificate, Quiz, QuizAttempt
from .serializers import (
    CertificateSerializer,
    QuizAttemptDetailSerializer,
    QuizAttemptListSerializer,
    QuizDetailSerializer,
    QuizListSerializer,
    SubmitAttemptSerializer,
    TopicQuizGenerateSerializer,
)
from .services import create_quiz_from_generated_questions, score_quiz_attempt


class QuizListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = QuizListSerializer

    def get_queryset(self):
        return Quiz.objects.filter(owner=self.request.user).select_related(
            'material', 'course', 'module', 'lesson', 'lesson__module__course'
        )


class QuizGenerateView(APIView):
    """Flexible quiz generation endpoint supporting materialId, courseId, or standalone topic."""
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'ai_generate'

    def post(self, request):
        serializer = TopicQuizGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        topic = data['resolved_topic']
        mat_id = data['resolved_material_id']
        course_id = data['resolved_course_id']
        count = data['resolved_count']
        difficulty = data['difficulty']

        material = None
        course = None

        if mat_id:
            material = get_object_or_404(Material, pk=mat_id)
            if material.owner_id != request.user.id:
                return Response({'detail': 'You do not have permission to access this material.'}, status=status.HTTP_403_FORBIDDEN)
            if material.processing_status != Material.STATUS_PROCESSED or not material.extracted_text.strip():
                return Response({'detail': 'Study material has no extracted text yet.'}, status=status.HTTP_400_BAD_REQUEST)

        if course_id and not material:
            course = get_object_or_404(Course, pk=course_id, is_published=True)

        try:
            if material:
                generator = get_question_generator()
                ai_result = generator.generate_questions(
                    study_text=material.extracted_text,
                    question_count=count,
                    difficulty=difficulty,
                    material_title=topic or material.title,
                )
                quiz_title = f'{topic or material.title} Practice Quiz'
            elif course:
                lessons = get_ordered_course_lessons(course)
                study_text = '\n\n'.join(f'{l.title}\n{l.description}\n{l.content}' for l in lessons)
                generator = get_question_generator()
                ai_result = generator.generate_questions(
                    study_text=study_text,
                    question_count=count,
                    difficulty=difficulty,
                    material_title=topic or course.title,
                )
                quiz_title = f'{topic or course.title} Practice Quiz'
            else:
                ai_result = generate_topic_questions(
                    topic=topic,
                    question_count=count,
                    difficulty=difficulty,
                )
                quiz_title = f'{topic} Practice Quiz'
        except AIConfigurationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except (AIProviderUnavailableError, AIGenerationError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        duration_seconds = max(300, count * 90)
        quiz = create_quiz_from_generated_questions(
            owner=request.user,
            material=material,
            course=course,
            generated_questions=ai_result['questions'],
            title=quiz_title,
            difficulty=difficulty,
            duration_seconds=duration_seconds,
        )
        payload = QuizDetailSerializer(quiz).data
        payload['quizId'] = quiz.id
        payload['used_fallback'] = ai_result['used_fallback']
        return Response(payload, status=status.HTTP_201_CREATED)


class QuizDetailView(generics.RetrieveDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    serializer_class = QuizDetailSerializer

    def get_object(self):
        obj = get_object_or_404(
            Quiz.objects.select_related('material', 'course', 'module', 'lesson', 'lesson__module__course'),
            pk=self.kwargs['pk'],
        )
        self.check_object_permissions(self.request, obj)
        return obj


class StartQuizAttemptView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def post(self, request, pk):
        quiz = get_object_or_404(Quiz.objects.select_related('material'), pk=pk)
        self.check_object_permissions(request, quiz)

        if quiz.quiz_questions.count() == 0:
            return Response(
                {'detail': 'This quiz has no questions.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        force_new = bool(request.data.get('force_new', False))
        existing = QuizAttempt.objects.filter(
            owner=request.user,
            quiz=quiz,
            status=QuizAttempt.STATUS_IN_PROGRESS,
        ).order_by('-started_at').first()

        if existing:
            deadline = existing.started_at + timedelta(seconds=quiz.duration_seconds)
            if timezone.now() >= deadline:
                score_quiz_attempt(existing, {}, expired=True)
            elif not force_new:
                return Response(QuizAttemptDetailSerializer(existing).data, status=status.HTTP_200_OK)
            else:
                score_quiz_attempt(existing, {}, expired=True)

        attempt = QuizAttempt.objects.create(
            owner=request.user,
            quiz=quiz,
            total_marks=quiz.quiz_questions.count(),
            status=QuizAttempt.STATUS_IN_PROGRESS,
        )
        return Response(QuizAttemptDetailSerializer(attempt).data, status=status.HTTP_201_CREATED)


class QuizAttemptListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = QuizAttemptListSerializer

    def get_queryset(self):
        return QuizAttempt.objects.filter(owner=self.request.user).select_related(
            'quiz', 'quiz__material', 'quiz__course', 'quiz__module', 'quiz__lesson', 'quiz__lesson__module__course'
        )


class QuizAttemptDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    serializer_class = QuizAttemptDetailSerializer

    def get_object(self):
        obj = get_object_or_404(
            QuizAttempt.objects.select_related(
                'quiz', 'quiz__material', 'quiz__course', 'quiz__module', 'quiz__lesson', 'quiz__lesson__module__course'
            ),
            pk=self.kwargs['pk'],
        )
        self.check_object_permissions(self.request, obj)
        return obj


class SubmitQuizAttemptView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def post(self, request, pk):
        attempt = get_object_or_404(
            QuizAttempt.objects.select_related('quiz', 'quiz__material'),
            pk=pk,
        )
        self.check_object_permissions(request, attempt)

        if attempt.status != QuizAttempt.STATUS_IN_PROGRESS:
            return Response(
                {'detail': 'This quiz attempt has already been submitted.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = SubmitAttemptSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        answers = serializer.validated_data.get('answers', {})
        client_expired = serializer.validated_data.get('expired', False)
        deadline = attempt.started_at + timedelta(seconds=attempt.quiz.duration_seconds + 15)
        is_expired = bool(client_expired or timezone.now() > deadline)

        scored_attempt = score_quiz_attempt(attempt, answers, expired=is_expired)
        return Response(QuizAttemptDetailSerializer(scored_attempt).data, status=status.HTTP_200_OK)


class CertificateListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CertificateSerializer

    def get_queryset(self):
        return Certificate.objects.filter(owner=self.request.user).select_related('attempt')


class AttemptCertificateView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get(self, request, pk):
        attempt = get_object_or_404(
            QuizAttempt.objects.select_related('quiz', 'quiz__material', 'owner'),
            pk=pk,
        )
        self.check_object_permissions(request, attempt)

        if attempt.status == QuizAttempt.STATUS_IN_PROGRESS:
            return Response(
                {'detail': 'Complete and submit the quiz before generating a certificate.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cert = issue_certificate_for_attempt(attempt)
        pass_pct = get_pass_percentage()
        if not cert:
            return Response(
                {
                    'eligible': False,
                    'pass_percentage': pass_pct,
                    'percentage': attempt.accuracy,
                    'detail': f'A score of at least {pass_pct:.0f}% is required to earn a certificate.',
                    'certificate': None,
                },
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                'eligible': True,
                'pass_percentage': pass_pct,
                'percentage': attempt.accuracy,
                'certificate': CertificateSerializer(cert).data,
            },
            status=status.HTTP_200_OK,
        )


class AttemptCertificateDownloadView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get(self, request, pk):
        attempt = get_object_or_404(
            QuizAttempt.objects.select_related('quiz', 'quiz__material', 'owner'),
            pk=pk,
        )
        self.check_object_permissions(request, attempt)

        if attempt.status == QuizAttempt.STATUS_IN_PROGRESS:
            return Response(
                {'detail': 'Quiz attempt is still in progress.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cert = issue_certificate_for_attempt(attempt)
        if not cert:
            pass_pct = get_pass_percentage()
            return Response(
                {'detail': f'Certificate unavailable. Score at least {pass_pct:.0f}% to earn one.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        pdf_bytes = render_certificate_pdf(cert)
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="certificate-{cert.certificate_code}.pdf"'
        return response
