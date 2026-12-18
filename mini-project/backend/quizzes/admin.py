from django.contrib import admin
from .models import AttemptAnswer, Certificate, Question, Quiz, QuizAttempt, QuizQuestion


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'topic', 'difficulty', 'correct_option', 'owner', 'material', 'created_at')
    list_filter = ('difficulty', 'topic', 'created_at')
    search_fields = ('question_text', 'topic', 'owner__email')


class QuizQuestionInline(admin.TabularInline):
    model = QuizQuestion
    extra = 0


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'material', 'question_count', 'difficulty', 'duration_seconds', 'created_at')
    list_filter = ('difficulty', 'created_at')
    search_fields = ('title', 'owner__email', 'material__title')
    inlines = [QuizQuestionInline]


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('id', 'quiz', 'owner', 'status', 'score', 'total_marks', 'accuracy', 'started_at', 'submitted_at')
    list_filter = ('status', 'started_at')
    search_fields = ('owner__email', 'quiz__title')


@admin.register(AttemptAnswer)
class AttemptAnswerAdmin(admin.ModelAdmin):
    list_display = ('attempt', 'question', 'selected_option', 'is_correct')
    list_filter = ('is_correct',)


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ('certificate_code', 'recipient_name', 'quiz_title', 'percentage', 'grade_label', 'issued_at')
    list_filter = ('grade_label', 'issued_at')
    search_fields = ('certificate_code', 'recipient_name', 'quiz_title', 'owner__email')
