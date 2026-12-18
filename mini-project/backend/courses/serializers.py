from urllib.parse import urlparse
from rest_framework import serializers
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


def validate_http_url(value: str) -> str:
    parsed = urlparse((value or '').strip())
    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        raise serializers.ValidationError('Please provide a valid URL starting with http:// or https://.')
    return value.strip()


def get_course_thumbnail(course: Course, request=None) -> str:
    if course.thumbnail:
        url = course.thumbnail.url
        return request.build_absolute_uri(url) if request else url
    return course.thumbnail_url or ''


class LessonOutlineSerializer(serializers.ModelSerializer):
    """Public lesson preview inside course details / outline (never exposes lesson content)."""
    is_completed = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = ('id', 'title', 'description', 'duration', 'order', 'is_completed', 'is_bookmarked')

    def get_is_completed(self, obj):
        completed_ids = self.context.get('completed_lesson_ids', set())
        return obj.id in completed_ids

    def get_is_bookmarked(self, obj):
        bookmarked_ids = self.context.get('bookmarked_lesson_ids', set())
        return obj.id in bookmarked_ids


class ModuleOutlineSerializer(serializers.ModelSerializer):
    lessons = serializers.SerializerMethodField()
    lesson_count = serializers.SerializerMethodField()

    class Meta:
        model = Module
        fields = ('id', 'title', 'description', 'order', 'lesson_count', 'lessons')

    def get_lessons(self, obj):
        ordered = obj.lessons.all().order_by('order', 'id')
        return LessonOutlineSerializer(ordered, many=True, context=self.context).data

    def get_lesson_count(self, obj):
        return obj.lessons.count()


class CourseListSerializer(serializers.ModelSerializer):
    thumbnail_display = serializers.SerializerMethodField()
    module_count = serializers.IntegerField(read_only=True)
    lesson_count = serializers.IntegerField(read_only=True)
    enrollment_count = serializers.IntegerField(read_only=True)
    is_enrolled = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()
    completion_percentage = serializers.SerializerMethodField()
    completed_lessons = serializers.SerializerMethodField()
    resume_lesson_id = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = (
            'id',
            'title',
            'slug',
            'description',
            'thumbnail_display',
            'category',
            'difficulty',
            'estimated_duration',
            'module_count',
            'lesson_count',
            'enrollment_count',
            'is_enrolled',
            'is_bookmarked',
            'completion_percentage',
            'completed_lessons',
            'resume_lesson_id',
            'is_published',
            'created_at',
        )

    def get_thumbnail_display(self, obj):
        return get_course_thumbnail(obj, self.context.get('request'))

    def get_is_enrolled(self, obj):
        enrolled_ids = self.context.get('enrolled_course_ids', set())
        return obj.id in enrolled_ids

    def get_is_bookmarked(self, obj):
        bookmarked_ids = self.context.get('bookmarked_course_ids', set())
        return obj.id in bookmarked_ids

    def get_completion_percentage(self, obj):
        if not self.get_is_enrolled(obj):
            return 0.0
        prog_map = self.context.get('course_progress_map', {})
        return prog_map.get(obj.id, {}).get('completion_percentage', 0.0)

    def get_completed_lessons(self, obj):
        if not self.get_is_enrolled(obj):
            return 0
        prog_map = self.context.get('course_progress_map', {})
        return prog_map.get(obj.id, {}).get('completed_lessons', 0)

    def get_resume_lesson_id(self, obj):
        if not self.get_is_enrolled(obj):
            return None
        prog_map = self.context.get('course_progress_map', {})
        return prog_map.get(obj.id, {}).get('resume_lesson_id')


class CourseDetailSerializer(CourseListSerializer):
    curriculum = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()

    class Meta(CourseListSerializer.Meta):
        fields = CourseListSerializer.Meta.fields + (
            'learning_objectives',
            'prerequisites',
            'curriculum',
            'progress',
            'updated_at',
        )

    def get_curriculum(self, obj):
        modules = obj.modules.prefetch_related('lessons').order_by('order', 'id')
        return ModuleOutlineSerializer(modules, many=True, context=self.context).data

    def get_progress(self, obj):
        return self.context.get('course_progress')


class LessonDetailSerializer(serializers.ModelSerializer):
    course_id = serializers.IntegerField(source='module.course.id', read_only=True)
    course_title = serializers.CharField(source='module.course.title', read_only=True)
    module_id = serializers.IntegerField(source='module.id', read_only=True)
    module_title = serializers.CharField(source='module.title', read_only=True)
    is_completed = serializers.SerializerMethodField()
    completed_at = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()
    prev_lesson_id = serializers.SerializerMethodField()
    next_lesson_id = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = (
            'id',
            'course_id',
            'course_title',
            'module_id',
            'module_title',
            'title',
            'description',
            'content',
            'video_url',
            'duration',
            'order',
            'downloadable_resources',
            'is_completed',
            'completed_at',
            'is_bookmarked',
            'prev_lesson_id',
            'next_lesson_id',
        )

    def get_is_completed(self, obj):
        progress = self.context.get('progress_obj')
        return bool(progress and progress.is_completed)

    def get_completed_at(self, obj):
        progress = self.context.get('progress_obj')
        return progress.completed_at if progress else None

    def get_is_bookmarked(self, obj):
        return bool(self.context.get('is_bookmarked', False))

    def get_prev_lesson_id(self, obj):
        return self.context.get('prev_lesson_id')

    def get_next_lesson_id(self, obj):
        return self.context.get('next_lesson_id')


class BookmarkListSerializer(serializers.ModelSerializer):
    lesson_id = serializers.IntegerField(source='lesson.id', read_only=True)
    lesson_title = serializers.CharField(source='lesson.title', read_only=True)
    lesson_description = serializers.CharField(source='lesson.description', read_only=True)
    duration = serializers.IntegerField(source='lesson.duration', read_only=True)
    module_id = serializers.IntegerField(source='lesson.module.id', read_only=True)
    module_title = serializers.CharField(source='lesson.module.title', read_only=True)
    course_id = serializers.IntegerField(source='lesson.module.course.id', read_only=True)
    course_title = serializers.CharField(source='lesson.module.course.title', read_only=True)
    is_completed = serializers.SerializerMethodField()

    class Meta:
        model = Bookmark
        fields = (
            'id',
            'lesson_id',
            'lesson_title',
            'lesson_description',
            'duration',
            'module_id',
            'module_title',
            'course_id',
            'course_title',
            'is_completed',
            'created_at',
        )

    def get_is_completed(self, obj):
        completed_ids = self.context.get('completed_lesson_ids', set())
        return obj.lesson_id in completed_ids


class LessonAssistantRequestSerializer(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=[
            'custom',
            'explain_simple',
            'real_world_example',
            'summarize',
            'step_by_step',
            'important_concepts',
        ],
        default='custom',
    )
    message = serializers.CharField(required=False, allow_blank=True, max_length=1000)


class GenerateCourseSerializer(serializers.Serializer):
    topic = serializers.CharField(max_length=600)
    category = serializers.ChoiceField(
        choices=[
            'Programming',
            'Artificial Intelligence',
            'Data Science',
            'Web Development',
            'Database Management',
        ],
        default='Programming',
    )
    difficulty = serializers.ChoiceField(
        choices=['beginner', 'intermediate', 'advanced'],
        default='beginner',
    )
    enroll_immediately = serializers.BooleanField(default=True)

    def validate_topic(self, value):
        cleaned = (value or '').strip()
        if len(cleaned) < 3:
            raise serializers.ValidationError('Please enter a course topic or syllabus (at least 3 characters).')
        return cleaned


# Preserved external-platform serializers
class CourseCatalogSerializer(serializers.ModelSerializer):
    is_enrolled = serializers.SerializerMethodField()

    class Meta:
        model = CourseCatalog
        fields = (
            'id',
            'title',
            'platform',
            'instructor',
            'category',
            'level',
            'course_url',
            'description',
            'is_enrolled',
        )

    def get_is_enrolled(self, obj):
        enrolled_ids = self.context.get('enrolled_catalog_ids', set())
        return obj.id in enrolled_ids


class CourseEnrollmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseEnrollment
        fields = (
            'id',
            'catalog_course',
            'title',
            'platform',
            'instructor',
            'category',
            'course_url',
            'status',
            'progress_percent',
            'notes',
            'enrolled_at',
            'updated_at',
        )
        read_only_fields = ('id', 'catalog_course', 'enrolled_at', 'updated_at')


class CourseEnrollCreateSerializer(serializers.Serializer):
    catalog_course_id = serializers.IntegerField(required=False, allow_null=True)
    title = serializers.CharField(required=False, allow_blank=True, max_length=255)
    platform = serializers.CharField(required=False, allow_blank=True, max_length=100)
    instructor = serializers.CharField(required=False, allow_blank=True, max_length=150)
    category = serializers.CharField(required=False, allow_blank=True, max_length=100)
    course_url = serializers.CharField(required=False, allow_blank=True, max_length=500)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_course_url(self, value):
        if not value:
            return value
        return validate_http_url(value)

    def validate(self, attrs):
        user = self.context['request'].user
        catalog_id = attrs.get('catalog_course_id')

        if catalog_id:
            course = CourseCatalog.objects.filter(id=catalog_id, is_active=True).first()
            if not course:
                raise serializers.ValidationError({'catalog_course_id': 'Selected catalog course was not found.'})
            if CourseEnrollment.objects.filter(owner=user, catalog_course=course).exists():
                raise serializers.ValidationError({'detail': 'You are already enrolled in this course.'})
            attrs['catalog_course'] = course
            return attrs

        title = (attrs.get('title') or '').strip()
        platform = (attrs.get('platform') or '').strip()
        course_url = (attrs.get('course_url') or '').strip()

        if not title:
            raise serializers.ValidationError({'title': 'Course title is required.'})
        if not platform:
            raise serializers.ValidationError({'platform': 'Platform name is required.'})
        if not course_url:
            raise serializers.ValidationError({'course_url': 'Course URL is required.'})

        validate_http_url(course_url)
        attrs['title'] = title
        attrs['platform'] = platform
        attrs['course_url'] = course_url
        attrs['instructor'] = (attrs.get('instructor') or '').strip()
        attrs['category'] = (attrs.get('category') or '').strip()
        return attrs

    def create(self, validated_data):
        user = self.context['request'].user
        catalog_course = validated_data.get('catalog_course')
        notes = (validated_data.get('notes') or '').strip()

        if catalog_course:
            return CourseEnrollment.objects.create(
                owner=user,
                catalog_course=catalog_course,
                title=catalog_course.title,
                platform=catalog_course.platform,
                instructor=catalog_course.instructor,
                category=catalog_course.category,
                course_url=catalog_course.course_url,
                notes=notes,
            )

        return CourseEnrollment.objects.create(
            owner=user,
            title=validated_data['title'],
            platform=validated_data['platform'],
            instructor=validated_data.get('instructor', ''),
            category=validated_data.get('category', ''),
            course_url=validated_data['course_url'],
            notes=notes,
        )


class CourseEnrollmentUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseEnrollment
        fields = ('status', 'progress_percent', 'notes')

    def update(self, instance, validated_data):
        progress = validated_data.get('progress_percent', instance.progress_percent)
        status_val = validated_data.get('status')

        if 'progress_percent' in validated_data and status_val is None:
            if progress >= 100:
                status_val = CourseEnrollment.STATUS_COMPLETED
            elif progress > 0:
                status_val = CourseEnrollment.STATUS_IN_PROGRESS
            else:
                status_val = CourseEnrollment.STATUS_ENROLLED

        if status_val == CourseEnrollment.STATUS_COMPLETED and 'progress_percent' not in validated_data:
            progress = 100

        instance.progress_percent = progress
        if status_val is not None:
            instance.status = status_val
        if 'notes' in validated_data:
            instance.notes = validated_data['notes']
        instance.save(update_fields=['status', 'progress_percent', 'notes', 'updated_at'])
        return instance
