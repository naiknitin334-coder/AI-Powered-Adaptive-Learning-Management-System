import os
import uuid
from django.conf import settings
from django.db import models


def material_upload_path(instance, filename):
    """Generate a safe, non-guessable storage path for uploaded PDFs."""
    ext = os.path.splitext(filename)[1].lower()
    if ext != '.pdf':
        ext = '.pdf'
    safe_name = f'{uuid.uuid4().hex}{ext}'
    return f'materials/{instance.owner_id}/{safe_name}'


class Material(models.Model):
    STATUS_UPLOADED = 'uploaded'
    STATUS_PROCESSING = 'processing'
    STATUS_PROCESSED = 'processed'
    STATUS_FAILED = 'failed'

    STATUS_CHOICES = [
        (STATUS_UPLOADED, 'Uploaded'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_PROCESSED, 'Processed'),
        (STATUS_FAILED, 'Failed'),
    ]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='materials',
        db_index=True,
    )
    title = models.CharField(max_length=255)
    original_filename = models.CharField(max_length=255)
    file = models.FileField(upload_to=material_upload_path)
    file_size = models.PositiveBigIntegerField(default=0)
    page_count = models.PositiveIntegerField(default=0)
    extracted_text = models.TextField(blank=True, default='')
    ai_study_notes = models.TextField(blank=True, default='')
    processing_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_UPLOADED,
        db_index=True,
    )
    error_message = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['owner', 'processing_status']),
            models.Index(fields=['owner', '-created_at']),
        ]

    def __str__(self):
        return f'{self.title} ({self.processing_status})'
