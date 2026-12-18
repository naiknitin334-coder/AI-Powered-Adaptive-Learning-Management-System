from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsOwner
from ai_engine.services import (
    AIConfigurationError,
    AIGenerationError,
    AIProviderUnavailableError,
    ask_lesson_assistant,
    generate_ai_course_outline,
    get_question_generator,
)
from courses.models import (
    Bookmark,
    Course,
    CourseBookmark,
    CourseCatalog,
    CourseEnrollment,
    Enrollment,
    Lesson,
    LessonProgress,
    Module,
)
from courses.permissions import IsEnrolledInCourse
from courses.serializers import (
    BookmarkListSerializer,
    CourseCatalogSerializer,
    CourseDetailSerializer,
    CourseEnrollCreateSerializer,
    CourseEnrollmentSerializer,
    CourseEnrollmentUpdateSerializer,
    CourseListSerializer,
    GenerateCourseSerializer,
    LessonAssistantRequestSerializer,
    LessonDetailSerializer,
    ModuleOutlineSerializer,
    get_course_thumbnail,
)
from courses.services import (
    calculate_course_progress,
    ensure_default_catalog_seeded,
    ensure_default_courses_seeded,
    get_courses_progress_map,
    get_ordered_course_lessons,
    get_overall_learning_progress,
    get_thumbnail_for_category,
    mark_lesson_completed,
)
from quizzes.serializers import GenerateQuizSerializer, QuizDetailSerializer
from quizzes.services import create_quiz_from_generated_questions


class CoursePagination(PageNumberPagination):
    page_size = 9
    page_size_query_param = 'page_size'
    max_page_size = 50


def _annotated_courses_queryset(include_unpublished=False):
    qs = Course.objects.all()
    if not include_unpublished:
        qs = qs.filter(is_published=True)
    return qs.annotate(
        module_count=Count('modules', distinct=True),
        lesson_count=Count('modules__lessons', distinct=True),
        enrollment_count=Count('enrollments', distinct=True),
    )


class CourseListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CourseListSerializer
    pagination_class = CoursePagination

    def get_queryset(self):
        ensure_default_courses_seeded()
        queryset = _annotated_courses_queryset(include_unpublished=False)

        search = (
            self.request.query_params.get('q')
            or self.request.query_params.get('search')
            or ''
        ).strip()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(description__icontains=search)
                | Q(category__icontains=search)
            )

        difficulty = (self.request.query_params.get('difficulty') or '').strip().lower()
        if difficulty and difficulty != 'all':
            queryset = queryset.filter(difficulty=difficulty)

        category = (self.request.query_params.get('category') or '').strip()
        if category and category.lower() != 'all':
            queryset = queryset.filter(category__iexact=category)

        sort = (self.request.query_params.get('sort') or 'recent').strip().lower()
        if sort == 'popular':
            queryset = queryset.order_by('-enrollment_count', '-created_at')
        elif sort == 'alphabetical':
            queryset = queryset.order_by('title')
        else:
            queryset = queryset.order_by('-created_at')

        return queryset

    def get_serializer_context(self):
        context = super().get_serializer_context()
        enrolled_ids = set(
            Enrollment.objects.filter(student=self.request.user).values_list('course_id', flat=True)
        )
        bookmarked_ids = set(
            CourseBookmark.objects.filter(student=self.request.user).values_list('course_id', flat=True)
        )
        context['enrolled_course_ids'] = enrolled_ids
        context['bookmarked_course_ids'] = bookmarked_ids
        context['course_progress_map'] = get_courses_progress_map(self.request.user, enrolled_ids)
        return context


class CourseDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        ensure_default_courses_seeded()
        is_admin = bool(request.user.is_staff or getattr(request.user, 'role', '') == 'admin')
        course = get_object_or_404(_annotated_courses_queryset(include_unpublished=is_admin), pk=pk)

        is_enrolled = Enrollment.objects.filter(student=request.user, course=course).exists()
        completed_ids = set()
        bookmarked_ids = set()
        progress = None

        if is_enrolled:
            lesson_ids = list(Lesson.objects.filter(module__course=course).values_list('id', flat=True))
            completed_ids = set(
                LessonProgress.objects.filter(
                    student=request.user,
                    lesson_id__in=lesson_ids,
                    is_completed=True,
                ).values_list('lesson_id', flat=True)
            )
            bookmarked_ids = set(
                Bookmark.objects.filter(
                    student=request.user,
                    lesson_id__in=lesson_ids,
                ).values_list('lesson_id', flat=True)
            )
            progress = calculate_course_progress(request.user, course)

        is_bookmarked_course = CourseBookmark.objects.filter(student=request.user, course=course).exists()
        serializer = CourseDetailSerializer(
            course,
            context={
                'request': request,
                'enrolled_course_ids': {course.id} if is_enrolled else set(),
                'bookmarked_course_ids': {course.id} if is_bookmarked_course else set(),
                'completed_lesson_ids': completed_ids,
                'bookmarked_lesson_ids': bookmarked_ids,
                'course_progress': progress,
            },
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class EnrollCourseView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        ensure_default_courses_seeded()
        course = get_object_or_404(Course, pk=pk, is_published=True)

        if Enrollment.objects.filter(student=request.user, course=course).exists():
            return Response(
                {'detail': 'You are already enrolled in this course.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        enrollment = Enrollment.objects.create(
            student=request.user,
            course=course,
            status=Enrollment.STATUS_ACTIVE,
        )
        progress = calculate_course_progress(request.user, course)
        return Response(
            {
                'id': enrollment.id,
                'course_id': course.id,
                'course_title': course.title,
                'enrolled_at': enrollment.enrolled_at,
                'status': enrollment.status,
                'progress': progress,
            },
            status=status.HTTP_201_CREATED,
        )


class MyCoursesView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        enrollments = (
            Enrollment.objects.filter(student=request.user, course__is_published=True)
            .select_related('course')
            .order_by('-enrolled_at')
        )

        status_filter = (request.query_params.get('status') or 'all').strip().lower()
        results = []
        for enrollment in enrollments:
            course = enrollment.course
            prog = calculate_course_progress(request.user, course)
            computed_status = prog['status']

            if status_filter == 'in_progress' and computed_status == Enrollment.STATUS_COMPLETED:
                continue
            if status_filter == 'completed' and computed_status != Enrollment.STATUS_COMPLETED:
                continue

            results.append({
                'enrollment_id': enrollment.id,
                'course_id': course.id,
                'title': course.title,
                'slug': course.slug,
                'category': course.category,
                'difficulty': course.difficulty,
                'estimated_duration': course.estimated_duration,
                'thumbnail_display': get_course_thumbnail(course, request),
                'enrolled_at': enrollment.enrolled_at,
                'status': computed_status,
                'completion_percentage': prog['completion_percentage'],
                'completed_lessons': prog['completed_lessons'],
                'total_lessons': prog['total_lessons'],
                'last_accessed_lesson': prog['last_accessed_lesson'],
                'resume_lesson_id': prog['resume_lesson_id'],
            })

        return Response(results, status=status.HTTP_200_OK)


class CourseCurriculumView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        is_admin = bool(request.user.is_staff or getattr(request.user, 'role', '') == 'admin')
        course = get_object_or_404(
            Course.objects.all() if is_admin else Course.objects.filter(is_published=True),
            pk=pk,
        )

        is_enrolled = Enrollment.objects.filter(student=request.user, course=course).exists()
        completed_ids = set()
        bookmarked_ids = set()
        progress = None

        if is_enrolled:
            lesson_ids = list(Lesson.objects.filter(module__course=course).values_list('id', flat=True))
            completed_ids = set(
                LessonProgress.objects.filter(
                    student=request.user,
                    lesson_id__in=lesson_ids,
                    is_completed=True,
                ).values_list('lesson_id', flat=True)
            )
            bookmarked_ids = set(
                Bookmark.objects.filter(
                    student=request.user,
                    lesson_id__in=lesson_ids,
                ).values_list('lesson_id', flat=True)
            )
            progress = calculate_course_progress(request.user, course)

        modules = course.modules.prefetch_related('lessons').order_by('order', 'id')
        return Response(
            {
                'course_id': course.id,
                'course_title': course.title,
                'is_enrolled': is_enrolled,
                'progress': progress,
                'modules': ModuleOutlineSerializer(
                    modules,
                    many=True,
                    context={
                        'completed_lesson_ids': completed_ids,
                        'bookmarked_lesson_ids': bookmarked_ids,
                    },
                ).data,
            },
            status=status.HTTP_200_OK,
        )


class LessonDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEnrolledInCourse]

    def get(self, request, pk):
        lesson = get_object_or_404(
            Lesson.objects.select_related('module', 'module__course'),
            pk=pk,
        )
        self.check_object_permissions(request, lesson)

        # Record access timestamp for Resume Learning
        progress_obj, _ = LessonProgress.objects.get_or_create(
            student=request.user,
            lesson=lesson,
        )
        progress_obj.save(update_fields=['last_accessed_at'])

        # Ensure enrollment moves to in_progress on first lesson visit
        calculate_course_progress(request.user, lesson.module.course)

        ordered_lessons = get_ordered_course_lessons(lesson.module.course)
        ordered_ids = [l.id for l in ordered_lessons]
        idx = ordered_ids.index(lesson.id) if lesson.id in ordered_ids else -1
        prev_lesson_id = ordered_ids[idx - 1] if idx > 0 else None
        next_lesson_id = ordered_ids[idx + 1] if 0 <= idx < len(ordered_ids) - 1 else None

        is_bookmarked = Bookmark.objects.filter(student=request.user, lesson=lesson).exists()

        serializer = LessonDetailSerializer(
            lesson,
            context={
                'progress_obj': progress_obj,
                'is_bookmarked': is_bookmarked,
                'prev_lesson_id': prev_lesson_id,
                'next_lesson_id': next_lesson_id,
            },
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class CompleteLessonView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEnrolledInCourse]

    def post(self, request, pk):
        lesson = get_object_or_404(
            Lesson.objects.select_related('module', 'module__course'),
            pk=pk,
        )
        self.check_object_permissions(request, lesson)

        completed = request.data.get('completed', True)
        if isinstance(completed, str):
            completed = completed.lower() in ('true', '1', 'yes')
        result = mark_lesson_completed(request.user, lesson, completed=bool(completed))
        return Response(result, status=status.HTTP_200_OK)


class BookmarkLessonView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEnrolledInCourse]

    def post(self, request, pk):
        lesson = get_object_or_404(
            Lesson.objects.select_related('module', 'module__course'),
            pk=pk,
        )
        self.check_object_permissions(request, lesson)

        existing = Bookmark.objects.filter(student=request.user, lesson=lesson).first()
        if existing:
            existing.delete()
            return Response({'lesson_id': lesson.id, 'bookmarked': False}, status=status.HTTP_200_OK)

        Bookmark.objects.create(student=request.user, lesson=lesson)
        return Response({'lesson_id': lesson.id, 'bookmarked': True}, status=status.HTTP_201_CREATED)


class BookmarkCourseView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        course = get_object_or_404(Course, pk=pk, is_published=True)
        existing = CourseBookmark.objects.filter(student=request.user, course=course).first()
        if existing:
            existing.delete()
            return Response({'course_id': course.id, 'bookmarked': False}, status=status.HTTP_200_OK)

        CourseBookmark.objects.create(student=request.user, course=course)
        return Response({'course_id': course.id, 'bookmarked': True}, status=status.HTTP_201_CREATED)


class MyCourseBookmarksView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        bookmarked_ids = list(
            CourseBookmark.objects.filter(student=request.user, course__is_published=True)
            .order_by('-created_at')
            .values_list('course_id', flat=True)
        )
        if not bookmarked_ids:
            return Response([], status=status.HTTP_200_OK)

        courses_by_id = {
            c.id: c
            for c in _annotated_courses_queryset(include_unpublished=False).filter(id__in=bookmarked_ids)
        }
        ordered_courses = [courses_by_id[cid] for cid in bookmarked_ids if cid in courses_by_id]
        enrolled_ids = set(
            Enrollment.objects.filter(student=request.user, course_id__in=bookmarked_ids).values_list(
                'course_id', flat=True
            )
        )
        progress_map = get_courses_progress_map(request.user, enrolled_ids)
        serializer = CourseListSerializer(
            ordered_courses,
            many=True,
            context={
                'request': request,
                'enrolled_course_ids': enrolled_ids,
                'bookmarked_course_ids': set(bookmarked_ids),
                'course_progress_map': progress_map,
            },
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class GenerateCourseView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = 'ai_generate'

    def post(self, request):
        serializer = GenerateCourseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        topic = serializer.validated_data['topic']
        category = serializer.validated_data['category']
        difficulty = serializer.validated_data['difficulty']
        enroll_immediately = serializer.validated_data['enroll_immediately']

        try:
            ai_res = generate_ai_course_outline(topic=topic, category=category, difficulty=difficulty)
        except (AIConfigurationError, AIProviderUnavailableError, AIGenerationError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        course_spec = ai_res['course']
        with transaction.atomic():
            course = Course.objects.create(
                title=course_spec['title'],
                description=course_spec['description'],
                category=course_spec['category'],
                difficulty=course_spec['difficulty'],
                estimated_duration=course_spec['estimated_duration'],
                thumbnail_url=get_thumbnail_for_category(course_spec['category']),
                learning_objectives=course_spec.get('learning_objectives') or [],
                prerequisites=course_spec.get('prerequisites') or [],
                is_published=True,
            )
            for m_idx, mod_spec in enumerate(course_spec['modules'], start=1):
                mod = Module.objects.create(
                    course=course,
                    title=mod_spec['title'],
                    description=mod_spec.get('description', ''),
                    order=m_idx,
                )
                for l_idx, les_spec in enumerate(mod_spec['lessons'], start=1):
                    Lesson.objects.create(
                        module=mod,
                        title=les_spec['title'],
                        description=les_spec.get('description', ''),
                        content=les_spec['content'],
                        duration=les_spec.get('duration', 15),
                        order=l_idx,
                    )

            enrolled_ids = set()
            if enroll_immediately:
                Enrollment.objects.create(
                    student=request.user,
                    course=course,
                    status=Enrollment.STATUS_ACTIVE,
                )
                enrolled_ids.add(course.id)

        annotated_course = _annotated_courses_queryset(include_unpublished=False).get(pk=course.id)
        progress_map = get_courses_progress_map(request.user, enrolled_ids)
        payload = CourseListSerializer(
            annotated_course,
            context={
                'request': request,
                'enrolled_course_ids': enrolled_ids,
                'bookmarked_course_ids': set(),
                'course_progress_map': progress_map,
            },
        ).data
        payload['used_fallback'] = ai_res['used_fallback']
        return Response(payload, status=status.HTTP_201_CREATED)


class MyBookmarksView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        enrolled_course_ids = list(
            Enrollment.objects.filter(student=request.user, course__is_published=True).values_list(
                'course_id', flat=True
            )
        )
        bookmarks = (
            Bookmark.objects.filter(
                student=request.user,
                lesson__module__course_id__in=enrolled_course_ids,
            )
            .select_related('lesson', 'lesson__module', 'lesson__module__course')
            .order_by('-created_at')
        )
        lesson_ids = [b.lesson_id for b in bookmarks]
        completed_ids = set(
            LessonProgress.objects.filter(
                student=request.user,
                lesson_id__in=lesson_ids,
                is_completed=True,
            ).values_list('lesson_id', flat=True)
        )
        serializer = BookmarkListSerializer(
            bookmarks,
            many=True,
            context={'completed_lesson_ids': completed_ids},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class CourseProgressView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEnrolledInCourse]

    def get(self, request, pk):
        course = get_object_or_404(Course, pk=pk, is_published=True)
        self.check_object_permissions(request, course)
        progress = calculate_course_progress(request.user, course)
        return Response(progress, status=status.HTTP_200_OK)


class MyLearningProgressView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = get_overall_learning_progress(request.user)
        return Response(data, status=status.HTTP_200_OK)


class LessonAIAssistantView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEnrolledInCourse]
    throttle_scope = 'ai_generate'

    def post(self, request, pk):
        lesson = get_object_or_404(
            Lesson.objects.select_related('module', 'module__course'),
            pk=pk,
        )
        self.check_object_permissions(request, lesson)

        serializer = LessonAssistantRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        action = serializer.validated_data['action']
        message = serializer.validated_data.get('message', '')
        study_text = f'{lesson.title}\n{lesson.description}\n\n{lesson.content}'

        try:
            ai_reply = ask_lesson_assistant(
                course_title=lesson.module.course.title,
                module_title=lesson.module.title,
                lesson_title=lesson.title,
                lesson_content=study_text,
                user_message=message,
                action=action,
            )
        except (AIConfigurationError, AIProviderUnavailableError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except AIGenerationError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(ai_reply, status=status.HTTP_200_OK)


def _generate_quiz_for_study_text(
    *,
    user,
    request_data,
    study_text: str,
    default_title: str,
    source_label: str,
    course=None,
    module=None,
    lesson=None,
):
    if not (study_text or '').strip():
        return Response(
            {'detail': 'Insufficient content available to generate a quiz.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = GenerateQuizSerializer(data=request_data)
    serializer.is_valid(raise_exception=True)

    question_count = serializer.validated_data['question_count']
    difficulty = serializer.validated_data['difficulty']
    custom_title = (serializer.validated_data.get('title') or '').strip()
    duration_minutes = serializer.validated_data.get('duration_minutes')
    if duration_minutes is None:
        duration_minutes = max(5, round(question_count * 1.5))

    quiz_title = custom_title or f'{default_title} ({difficulty.capitalize()})'

    generator = get_question_generator()
    try:
        ai_result = generator.generate_questions(
            study_text=study_text,
            question_count=question_count,
            difficulty=difficulty,
            material_title=source_label,
        )
    except (AIConfigurationError, AIProviderUnavailableError) as exc:
        return Response({'detail': str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
    except AIGenerationError as exc:
        return Response({'detail': str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

    quiz = create_quiz_from_generated_questions(
        owner=user,
        generated_questions=ai_result['questions'],
        title=quiz_title,
        difficulty=difficulty,
        duration_seconds=duration_minutes * 60,
        course=course,
        module=module,
        lesson=lesson,
    )

    response_data = QuizDetailSerializer(quiz).data
    response_data['used_fallback'] = ai_result.get('used_fallback', False)
    response_data['ai_notice'] = (
        'AI-generated questions may contain errors and should be reviewed against the lesson content.'
    )
    return Response(response_data, status=status.HTTP_201_CREATED)


class GenerateQuizFromLessonView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEnrolledInCourse]
    throttle_scope = 'ai_generate'

    def post(self, request, pk):
        lesson = get_object_or_404(
            Lesson.objects.select_related('module', 'module__course'),
            pk=pk,
        )
        self.check_object_permissions(request, lesson)
        study_text = f'Lesson: {lesson.title}\n{lesson.description}\n\n{lesson.content}'
        return _generate_quiz_for_study_text(
            user=request.user,
            request_data=request.data,
            study_text=study_text,
            default_title=f'{lesson.title} Quiz',
            source_label=f'{lesson.module.course.title} - {lesson.title}',
            course=lesson.module.course,
            module=lesson.module,
            lesson=lesson,
        )


class GenerateQuizFromModuleView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEnrolledInCourse]
    throttle_scope = 'ai_generate'

    def post(self, request, pk):
        module = get_object_or_404(
            Module.objects.select_related('course').prefetch_related('lessons'),
            pk=pk,
        )
        self.check_object_permissions(request, module)
        lessons = module.lessons.order_by('order', 'id')
        study_text = '\n\n'.join(
            f'Lesson: {l.title}\n{l.description}\n{l.content}' for l in lessons
        )
        return _generate_quiz_for_study_text(
            user=request.user,
            request_data=request.data,
            study_text=study_text,
            default_title=f'{module.title} Quiz',
            source_label=f'{module.course.title} - {module.title}',
            course=module.course,
            module=module,
        )


class GenerateQuizFromCourseView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEnrolledInCourse]
    throttle_scope = 'ai_generate'

    def post(self, request, pk):
        course = get_object_or_404(Course, pk=pk, is_published=True)
        self.check_object_permissions(request, course)
        lessons = get_ordered_course_lessons(course)
        study_text = '\n\n'.join(
            f'Module: {l.module.title} | Lesson: {l.title}\n{l.description}\n{l.content}'
            for l in lessons
        )
        return _generate_quiz_for_study_text(
            user=request.user,
            request_data=request.data,
            study_text=study_text,
            default_title=f'{course.title} Comprehensive Quiz',
            source_label=course.title,
            course=course,
        )


# Preserved external-platform enrollment views
class CourseCatalogListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        ensure_default_catalog_seeded()
        queryset = CourseCatalog.objects.filter(is_active=True)

        platform = (request.query_params.get('platform') or '').strip()
        if platform and platform.lower() != 'all':
            queryset = queryset.filter(platform__iexact=platform)

        search = (request.query_params.get('q') or '').strip()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(category__icontains=search)
                | Q(platform__icontains=search)
                | Q(instructor__icontains=search)
            )

        enrolled_catalog_ids = set(
            CourseEnrollment.objects.filter(
                owner=request.user,
                catalog_course__isnull=False,
            ).values_list('catalog_course_id', flat=True)
        )

        serializer = CourseCatalogSerializer(
            queryset,
            many=True,
            context={'enrolled_catalog_ids': enrolled_catalog_ids},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)


class CourseEnrollmentListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CourseEnrollment.objects.filter(owner=self.request.user)

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CourseEnrollCreateSerializer
        return CourseEnrollmentSerializer

    def create(self, request, *args, **kwargs):
        serializer = CourseEnrollCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        enrollment = serializer.save()
        return Response(
            CourseEnrollmentSerializer(enrollment).data,
            status=status.HTTP_201_CREATED,
        )


class CourseEnrollmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get_serializer_class(self):
        if self.request.method in ('PATCH', 'PUT'):
            return CourseEnrollmentUpdateSerializer
        return CourseEnrollmentSerializer

    def get_object(self):
        obj = get_object_or_404(CourseEnrollment, pk=self.kwargs['pk'])
        self.check_object_permissions(self.request, obj)
        return obj

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        return Response(CourseEnrollmentSerializer(updated).data, status=status.HTTP_200_OK)
