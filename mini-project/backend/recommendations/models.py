from django.conf import settings
from django.db import models
from courses.models import Course
from materials.models import Material


class StudyPlanItem(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_COMPLETED = 'completed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    PRIORITY_HIGH = 'high'
    PRIORITY_MEDIUM = 'medium'
    PRIORITY_LOW = 'low'
    PRIORITY_CHOICES = [
        (PRIORITY_HIGH, 'High Priority'),
        (PRIORITY_MEDIUM, 'Medium Priority'),
        (PRIORITY_LOW, 'Low Priority'),
    ]

    TYPE_REVISION = 'revision'
    TYPE_PERSONAL = 'personal'
    TASK_TYPE_CHOICES = [
        (TYPE_REVISION, 'Revision'),
        (TYPE_PERSONAL, 'Personal'),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='study_plan_items',
        db_index=True,
    )
    material = models.ForeignKey(
        Material,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='study_plan_items',
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='study_plan_items',
    )
    title = models.CharField(max_length=255, blank=True, default='')
    topic = models.CharField(max_length=150)
    tags = models.JSONField(default=list, blank=True)
    priority = models.CharField(
        max_length=20,
        choices=PRIORITY_CHOICES,
        default=PRIORITY_MEDIUM,
    )
    task_type = models.CharField(
        max_length=30,
        choices=TASK_TYPE_CHOICES,
        default=TYPE_REVISION,
    )
    estimated_minutes = models.PositiveIntegerField(default=15)
    classification = models.CharField(max_length=30, default='needs_practice')
    recommendation = models.TextField()
    reason = models.TextField()
    suggested_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        db_index=True,
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['status', 'suggested_date', '-created_at']
        indexes = [
            models.Index(fields=['owner', 'status']),
            models.Index(fields=['owner', '-created_at']),
        ]

    def __str__(self):
        return f'{self.title or self.topic} ({self.status})'
