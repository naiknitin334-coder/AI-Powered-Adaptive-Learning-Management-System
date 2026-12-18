from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsOwner
from ai_engine.services import (
    AIConfigurationError,
    AIGenerationError,
    AIProviderUnavailableError,
    chat_with_material_notes,
    generate_material_study_notes,
    get_question_generator,
)
from quizzes.serializers import GenerateQuizSerializer, QuizDetailSerializer
from quizzes.services import create_quiz_from_generated_questions
from .models import Material
from .serializers import (
    MaterialChatSerializer,
    MaterialDetailSerializer,
    MaterialListSerializer,
    MaterialUploadSerializer,
)
from .services import extract_pdf_text


class MaterialListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return Material.objects.filter(owner=self.request.user)

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return MaterialUploadSerializer
        return MaterialListSerializer

    def create(self, request, *args, **kwargs):
        serializer = MaterialUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uploaded_file = serializer.validated_data['file']
        original_name = uploaded_file.name.rsplit('/', 1)[-1].rsplit('\\', 1)[-1][:255]
        raw_title = (serializer.validated_data.get('title') or '').strip()
        default_title = original_name.rsplit('.', 1)[0] if '.' in original_name else original_name
        title = raw_title or default_title or 'Study Material'

        material = Material.objects.create(
            owner=request.user,
            title=title[:255],
            original_filename=original_name,
            file=uploaded_file,
            file_size=uploaded_file.size,
            processing_status=Material.STATUS_UPLOADED,
        )

        extract_pdf_text(material)
        output_serializer = MaterialDetailSerializer(material)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED)


class MaterialDetailDeleteView(generics.RetrieveDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    serializer_class = MaterialDetailSerializer

    def get_queryset(self):
        return Material.objects.filter(owner=self.request.user)

    def get_object(self):
        obj = get_object_or_404(Material, pk=self.kwargs['pk'])
        self.check_object_permissions(self.request, obj)
        return obj

    def perform_destroy(self, instance):
        if instance.file:
            instance.file.delete(save=False)
        instance.delete()


class GenerateQuizFromMaterialView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    throttle_scope = 'ai_generate'

    def post(self, request, pk):
        material = get_object_or_404(Material, pk=pk)
        self.check_object_permissions(request, material)

        if material.processing_status != Material.STATUS_PROCESSED or not (material.extracted_text or '').strip():
            return Response(
                {'detail': 'Quiz generation is only available for successfully processed materials with text.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = GenerateQuizSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        question_count = serializer.validated_data['question_count']
        difficulty = serializer.validated_data['difficulty']
        custom_title = (serializer.validated_data.get('title') or '').strip()
        duration_minutes = serializer.validated_data.get('duration_minutes')
        if duration_minutes is None:
            duration_minutes = max(5, round(question_count * 1.5))

        quiz_title = custom_title or f'{material.title} Quiz ({difficulty.capitalize()})'

        generator = get_question_generator()
        try:
            ai_result = generator.generate_questions(
                study_text=material.extracted_text,
                question_count=question_count,
                difficulty=difficulty,
                material_title=material.title,
            )
        except (AIConfigurationError, AIProviderUnavailableError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIGenerationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        quiz = create_quiz_from_generated_questions(
            owner=request.user,
            material=material,
            generated_questions=ai_result['questions'],
            title=quiz_title,
            difficulty=difficulty,
            duration_seconds=duration_minutes * 60,
        )

        response_data = QuizDetailSerializer(quiz).data
        response_data['used_fallback'] = ai_result.get('used_fallback', False)
        response_data['ai_notice'] = (
            'AI-generated questions may contain errors and should be reviewed against your study material.'
        )
        return Response(response_data, status=status.HTTP_201_CREATED)


class MaterialExplainView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    throttle_scope = 'ai_generate'

    def post(self, request, pk=None):
        material_id = pk or request.data.get('material_id')
        if not material_id:
            return Response({'detail': 'material_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        material = get_object_or_404(Material, pk=material_id)
        self.check_object_permissions(request, material)

        if material.processing_status != Material.STATUS_PROCESSED or not (material.extracted_text or '').strip():
            return Response(
                {'detail': 'Study notes can only be generated for processed PDFs with extractable text.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        force_refresh = bool(request.data.get('refresh', False))
        if material.ai_study_notes and not force_refresh:
            return Response(
                {
                    'material_id': material.id,
                    'explanation': material.ai_study_notes,
                    'cached': True,
                    'used_fallback': False,
                },
                status=status.HTTP_200_OK,
            )

        try:
            ai_res = generate_material_study_notes(
                material_title=material.title,
                study_text=material.extracted_text,
            )
        except (AIConfigurationError, AIProviderUnavailableError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIGenerationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        material.ai_study_notes = ai_res['explanation']
        material.save(update_fields=['ai_study_notes', 'updated_at'])

        return Response(
            {
                'material_id': material.id,
                'explanation': material.ai_study_notes,
                'cached': False,
                'used_fallback': ai_res.get('used_fallback', False),
                'provider': ai_res.get('provider'),
            },
            status=status.HTTP_200_OK,
        )


class MaterialChatView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    throttle_scope = 'ai_generate'

    def post(self, request, pk=None):
        serializer = MaterialChatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        material_id = pk or serializer.validated_data.get('material_id')
        if not material_id:
            return Response({'detail': 'material_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        material = get_object_or_404(Material, pk=material_id)
        self.check_object_permissions(request, material)

        if material.processing_status != Material.STATUS_PROCESSED or not (material.extracted_text or '').strip():
            return Response(
                {'detail': 'Chat is only available for processed PDFs with extractable text.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            ai_res = chat_with_material_notes(
                material_title=material.title,
                study_text=material.extracted_text,
                study_notes=material.ai_study_notes,
                message=serializer.validated_data['message'],
                history=serializer.validated_data.get('history', []),
            )
        except (AIConfigurationError, AIProviderUnavailableError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIGenerationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                'material_id': material.id,
                'reply': ai_res['reply'],
                'used_fallback': ai_res.get('used_fallback', False),
                'provider': ai_res.get('provider'),
            },
            status=status.HTTP_200_OK,
        )
