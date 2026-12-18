from django.contrib import admin
from courses.models import (
    Bookmark,
    Course,
    CourseCatalog,
    CourseEnrollment,
    Enrollment,
    Lesson,
    LessonProgress,
    Module,
)


class ModuleInline(admin.TabularInline):
    model = Module
    extra = 1
    fields = ('order', 'title', 'description')
    ordering = ('order',)


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 1
    fields = ('order', 'title', 'duration', 'video_url')
    ordering = ('order',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'difficulty', 'estimated_duration', 'is_published', 'created_at')
    list_filter = ('is_published', 'difficulty', 'category', 'created_at')
    search_fields = ('title', 'description', 'category')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [ModuleInline]
    actions = ['publish_courses', 'unpublish_courses']

    @admin.action(description='Publish selected courses')
    def publish_courses(self, request, queryset):
        queryset.update(is_published=True)

    @admin.action(description='Unpublish selected courses')
    def unpublish_courses(self, request, queryset):
        queryset.update(is_published=False)


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('title', 'course', 'order')
    list_filter = ('course',)
    search_fields = ('title', 'course__title')
    ordering = ('course', 'order')
    inlines = [LessonInline]


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ('title', 'module', 'order', 'duration')
    list_filter = ('module__course',)
    search_fields = ('title', 'description', 'content', 'module__title')
    ordering = ('module', 'order')


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'status', 'enrolled_at')
    list_filter = ('status', 'enrolled_at', 'course')
    search_fields = ('student__email', 'course__title')


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ('student', 'lesson', 'is_completed', 'completed_at', 'last_accessed_at')
    list_filter = ('is_completed', 'lesson__module__course')
    search_fields = ('student__email', 'lesson__title')


@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ('student', 'lesson', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('student__email', 'lesson__title')


@admin.register(CourseCatalog)
class CourseCatalogAdmin(admin.ModelAdmin):
    list_display = ('title', 'platform', 'category', 'level', 'is_active', 'created_at')
    list_filter = ('platform', 'level', 'is_active')
    search_fields = ('title', 'platform', 'category', 'instructor')


@admin.register(CourseEnrollment)
class CourseEnrollmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'platform', 'owner', 'status', 'progress_percent', 'enrolled_at')
    list_filter = ('status', 'platform', 'enrolled_at')
    search_fields = ('title', 'platform', 'owner__email')
