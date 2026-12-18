from django.conf import settings
from django.db import models
from materials.models import Material


class Question(models.Model):
    DIFFICULTY_EASY = 'easy'
    DIFFICULTY_MEDIUM = 'medium'
    DIFFICULTY_HARD = 'hard'
    DIFFICULTY_CHOICES = [
        (DIFFICULTY_EASY, 'Easy'),
        (DIFFICULTY_MEDIUM, 'Medium'),
        (DIFFICULTY_HARD, 'Hard'),
    ]

    OPTION_CHOICES = [
        ('A', 'A'),
        ('B', 'B'),
        ('C', 'C'),
        ('D', 'D'),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='questions',
        db_index=True,
    )
    material = models.ForeignKey(
        Material,
        on_delete=models.CASCADE,
        related_name='questions',
        null=True,
        blank=True,
        db_index=True,
    )
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='questions',
        null=True,
        blank=True,
        db_index=True,
    )
    module = models.ForeignKey(
        'courses.Module',
        on_delete=models.CASCADE,
        related_name='questions',
        null=True,
        blank=True,
        db_index=True,
    )
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.CASCADE,
        related_name='questions',
        null=True,
        blank=True,
        db_index=True,
    )
    question_text = models.TextField()
    option_a = models.CharField(max_length=500)
    option_b = models.CharField(max_length=500)
    option_c = models.CharField(max_length=500)
    option_d = models.CharField(max_length=500)
    correct_option = models.CharField(max_length=1, choices=OPTION_CHOICES)
    explanation = models.TextField()
    topic = models.CharField(max_length=150, db_index=True)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default=DIFFICULTY_MEDIUM)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['owner', 'topic']),
            models.Index(fields=['material', 'difficulty']),
        ]

    def __str__(self):
        return f'[{self.topic} / {self.difficulty}] {self.question_text[:60]}'


class Quiz(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quizzes',
        db_index=True,
    )
    material = models.ForeignKey(
        Material,
        on_delete=models.CASCADE,
        related_name='quizzes',
        null=True,
        blank=True,
        db_index=True,
    )
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='quizzes',
        null=True,
        blank=True,
        db_index=True,
    )
    module = models.ForeignKey(
        'courses.Module',
        on_delete=models.CASCADE,
        related_name='quizzes',
        null=True,
        blank=True,
        db_index=True,
    )
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.CASCADE,
        related_name='quizzes',
        null=True,
        blank=True,
        db_index=True,
    )
    title = models.CharField(max_length=255)
    difficulty = models.CharField(max_length=10, default='mixed')
    question_count = models.PositiveIntegerField(default=10)
    duration_seconds = models.PositiveIntegerField(default=900)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name_plural = 'quizzes'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['owner', '-created_at']),
        ]

    @property
    def source_title(self):
        if self.material_id:
            return self.material.title
        if self.lesson_id:
            return f'{self.lesson.module.course.title} · {self.lesson.title}'
        if self.module_id:
            return f'{self.module.course.title} · {self.module.title}'
        if self.course_id:
            return self.course.title
        return 'Practice Quiz'

    def __str__(self):
        return f'{self.title} ({self.question_count} Qs)'


class QuizQuestion(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='quiz_questions')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='quiz_links')
    position = models.PositiveIntegerField()

    class Meta:
        ordering = ['position']
        unique_together = ('quiz', 'position')

    def __str__(self):
        return f'{self.quiz_id} - Q{self.position}'


class QuizAttempt(models.Model):
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_SUBMITTED = 'submitted'
    STATUS_EXPIRED = 'expired'
    STATUS_CHOICES = [
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_SUBMITTED, 'Submitted'),
        (STATUS_EXPIRED, 'Expired'),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='quiz_attempts',
        db_index=True,
    )
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name='attempts',
        db_index=True,
    )
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_IN_PROGRESS, db_index=True)
    score = models.PositiveIntegerField(default=0)
    total_marks = models.PositiveIntegerField(default=0)
    correct_count = models.PositiveIntegerField(default=0)
    incorrect_count = models.PositiveIntegerField(default=0)
    unanswered_count = models.PositiveIntegerField(default=0)
    accuracy = models.FloatField(default=0.0)

    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['owner', 'status']),
            models.Index(fields=['owner', '-started_at']),
        ]

    def __str__(self):
        return f'Attempt {self.id} by {self.owner_id} on Quiz {self.quiz_id} ({self.status})'


class AttemptAnswer(models.Model):
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='attempt_answers')
    selected_option = models.CharField(max_length=1, null=True, blank=True)
    is_correct = models.BooleanField(default=False)

    class Meta:
        unique_together = ('attempt', 'question')

    def __str__(self):
        return f'Attempt {self.attempt_id} - Q{self.question_id}: {self.selected_option}'


class Certificate(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='certificates',
        db_index=True,
    )
    attempt = models.OneToOneField(
        QuizAttempt,
        on_delete=models.CASCADE,
        related_name='certificate',
    )
    certificate_code = models.CharField(max_length=32, unique=True, db_index=True)
    recipient_name = models.CharField(max_length=255)
    quiz_title = models.CharField(max_length=255)
    material_title = models.CharField(max_length=255)
    score = models.PositiveIntegerField()
    total_marks = models.PositiveIntegerField()
    percentage = models.FloatField()
    grade_label = models.CharField(max_length=100)
    issued_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-issued_at']
        indexes = [
            models.Index(fields=['owner', '-issued_at']),
        ]

    def __str__(self):
        return f'{self.certificate_code} - {self.recipient_name} ({self.percentage}%)'
