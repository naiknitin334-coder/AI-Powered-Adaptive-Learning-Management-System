from rest_framework import serializers
from .certificates import get_pass_percentage, issue_certificate_for_attempt
from .models import AttemptAnswer, Certificate, Question, Quiz, QuizAttempt, QuizQuestion
from .services import get_attempt_remaining_seconds


class CertificateSerializer(serializers.ModelSerializer):
    attempt_id = serializers.IntegerField(source='attempt.id', read_only=True)

    class Meta:
        model = Certificate
        fields = (
            'id',
            'attempt_id',
            'certificate_code',
            'recipient_name',
            'quiz_title',
            'material_title',
            'score',
            'total_marks',
            'percentage',
            'grade_label',
            'issued_at',
        )
        read_only_fields = fields


class GenerateQuizSerializer(serializers.Serializer):
    question_count = serializers.IntegerField(min_value=5, max_value=20, default=10)
    difficulty = serializers.ChoiceField(
        choices=['easy', 'medium', 'hard', 'mixed'],
        default='mixed',
    )
    title = serializers.CharField(required=False, allow_blank=True, max_length=255)
    duration_minutes = serializers.IntegerField(required=False, min_value=1, max_value=180)


class TopicQuizGenerateSerializer(serializers.Serializer):
    topic = serializers.CharField(required=False, allow_blank=True, default='', max_length=255)
    materialId = serializers.IntegerField(required=False, allow_null=True)
    material_id = serializers.IntegerField(required=False, allow_null=True)
    courseId = serializers.IntegerField(required=False, allow_null=True)
    course_id = serializers.IntegerField(required=False, allow_null=True)
    numQuestions = serializers.IntegerField(required=False, min_value=5, max_value=20)
    question_count = serializers.IntegerField(required=False, min_value=5, max_value=20)
    difficulty = serializers.CharField(required=False, default='medium')

    def validate_difficulty(self, value):
        norm = (value or 'medium').strip().lower()
        if norm not in ('easy', 'medium', 'hard', 'mixed'):
            return 'medium'
        return norm

    def validate(self, attrs):
        topic = (attrs.get('topic') or '').strip()
        mat_id = attrs.get('materialId') or attrs.get('material_id')
        course_id = attrs.get('courseId') or attrs.get('course_id')
        if not topic and not mat_id and not course_id:
            raise serializers.ValidationError('Please provide a topic, materialId, or courseId to generate a quiz.')
        attrs['resolved_topic'] = topic
        attrs['resolved_material_id'] = mat_id
        attrs['resolved_course_id'] = course_id
        attrs['resolved_count'] = attrs.get('numQuestions') or attrs.get('question_count') or 5
        return attrs


class QuestionPublicSerializer(serializers.ModelSerializer):
    """Question representation BEFORE quiz submission (never exposes correct_option or explanation)."""
    options = serializers.SerializerMethodField()

    class Meta:
        model = Question
        fields = ('id', 'question_text', 'options', 'topic', 'difficulty')

    def get_options(self, obj):
        return {
            'A': obj.option_a,
            'B': obj.option_b,
            'C': obj.option_c,
            'D': obj.option_d,
        }


class QuizListSerializer(serializers.ModelSerializer):
    material_title = serializers.SerializerMethodField()
    source_title = serializers.CharField(read_only=True)
    attempt_count = serializers.SerializerMethodField()
    latest_attempt = serializers.SerializerMethodField()

    class Meta:
        model = Quiz
        fields = (
            'id',
            'material',
            'material_title',
            'course',
            'module',
            'lesson',
            'source_title',
            'title',
            'difficulty',
            'question_count',
            'duration_seconds',
            'attempt_count',
            'latest_attempt',
            'created_at',
        )

    def get_material_title(self, obj):
        return obj.source_title

    def get_attempt_count(self, obj):
        return obj.attempts.filter(
            status__in=[QuizAttempt.STATUS_SUBMITTED, QuizAttempt.STATUS_EXPIRED]
        ).count()

    def get_latest_attempt(self, obj):
        latest = obj.attempts.filter(
            status__in=[QuizAttempt.STATUS_SUBMITTED, QuizAttempt.STATUS_EXPIRED]
        ).order_by('-submitted_at').first()
        if not latest:
            return None
        return {
            'id': latest.id,
            'score': latest.score,
            'total_marks': latest.total_marks,
            'accuracy': latest.accuracy,
            'submitted_at': latest.submitted_at,
        }


class QuizDetailSerializer(QuizListSerializer):
    questions = serializers.SerializerMethodField()

    class Meta(QuizListSerializer.Meta):
        fields = QuizListSerializer.Meta.fields + ('questions',)

    def get_questions(self, obj):
        links = obj.quiz_questions.select_related('question').order_by('position')
        return [
            {
                'position': link.position,
                **QuestionPublicSerializer(link.question).data,
            }
            for link in links
        ]


class QuizAttemptListSerializer(serializers.ModelSerializer):
    quiz_title = serializers.CharField(source='quiz.title', read_only=True)
    material_id = serializers.IntegerField(source='quiz.material_id', read_only=True)
    material_title = serializers.SerializerMethodField()
    course_id = serializers.IntegerField(source='quiz.course_id', read_only=True)
    lesson_id = serializers.IntegerField(source='quiz.lesson_id', read_only=True)
    duration_seconds = serializers.IntegerField(source='quiz.duration_seconds', read_only=True)
    remaining_seconds = serializers.SerializerMethodField()
    has_certificate = serializers.SerializerMethodField()

    class Meta:
        model = QuizAttempt
        fields = (
            'id',
            'quiz',
            'quiz_title',
            'material_id',
            'material_title',
            'course_id',
            'lesson_id',
            'started_at',
            'submitted_at',
            'status',
            'score',
            'total_marks',
            'correct_count',
            'incorrect_count',
            'unanswered_count',
            'accuracy',
            'duration_seconds',
            'remaining_seconds',
            'has_certificate',
        )

    def get_material_title(self, obj):
        return obj.quiz.source_title

    def get_remaining_seconds(self, obj):
        return get_attempt_remaining_seconds(obj)

    def get_has_certificate(self, obj):
        if obj.status == QuizAttempt.STATUS_IN_PROGRESS or obj.score <= 0:
            return False
        return obj.accuracy >= get_pass_percentage()


class QuizAttemptDetailSerializer(QuizAttemptListSerializer):
    questions = serializers.SerializerMethodField()
    review = serializers.SerializerMethodField()
    certificate = serializers.SerializerMethodField()
    certificate_pass_percentage = serializers.SerializerMethodField()

    class Meta(QuizAttemptListSerializer.Meta):
        fields = QuizAttemptListSerializer.Meta.fields + (
            'questions',
            'review',
            'certificate',
            'certificate_pass_percentage',
        )

    def get_certificate_pass_percentage(self, obj):
        return get_pass_percentage()

    def get_certificate(self, obj):
        if obj.status == QuizAttempt.STATUS_IN_PROGRESS:
            return None
        cert = issue_certificate_for_attempt(obj)
        if not cert:
            return None
        return CertificateSerializer(cert).data

    def get_questions(self, obj):
        # Always provide public questions without answers for in_progress attempts
        links = obj.quiz.quiz_questions.select_related('question').order_by('position')
        return [
            {
                'position': link.position,
                **QuestionPublicSerializer(link.question).data,
            }
            for link in links
        ]

    def get_review(self, obj):
        # SECURITY: Only expose correct answers & explanations after submission/expiry
        if obj.status == QuizAttempt.STATUS_IN_PROGRESS:
            return None

        answers_by_qid = {
            ans.question_id: ans
            for ans in obj.answers.select_related('question').all()
        }
        links = obj.quiz.quiz_questions.select_related('question').order_by('position')
        review_items = []
        for link in links:
            q = link.question
            ans = answers_by_qid.get(q.id)
            review_items.append({
                'position': link.position,
                'question_id': q.id,
                'question_text': q.question_text,
                'options': {
                    'A': q.option_a,
                    'B': q.option_b,
                    'C': q.option_c,
                    'D': q.option_d,
                },
                'selected_option': ans.selected_option if ans else None,
                'correct_option': q.correct_option,
                'is_correct': ans.is_correct if ans else False,
                'explanation': q.explanation,
                'topic': q.topic,
                'difficulty': q.difficulty,
            })
        return review_items


class SubmitAttemptSerializer(serializers.Serializer):
    answers = serializers.JSONField(required=False, default=dict)
    expired = serializers.BooleanField(required=False, default=False)
