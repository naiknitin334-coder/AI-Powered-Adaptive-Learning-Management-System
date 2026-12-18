import os
from django.conf import settings
from rest_framework import serializers
from .models import Material
from .services import validate_pdf_header


class MaterialListSerializer(serializers.ModelSerializer):
    text_length = serializers.SerializerMethodField()

    class Meta:
        model = Material
        fields = (
            'id',
            'title',
            'original_filename',
            'file_size',
            'page_count',
            'processing_status',
            'error_message',
            'text_length',
            'created_at',
            'updated_at',
        )
        read_only_fields = fields

    def get_text_length(self, obj):
        return len(obj.extracted_text or '')


class MaterialDetailSerializer(MaterialListSerializer):
    text_preview = serializers.SerializerMethodField()

    class Meta(MaterialListSerializer.Meta):
        fields = MaterialListSerializer.Meta.fields + ('text_preview', 'ai_study_notes')
        read_only_fields = fields

    def get_text_preview(self, obj):
        text = obj.extracted_text or ''
        if len(text) <= 600:
            return text
        return text[:600].rstrip() + '...'


class MaterialChatSerializer(serializers.Serializer):
    material_id = serializers.IntegerField(required=False)
    message = serializers.CharField(required=True, max_length=1500)
    history = serializers.ListField(
        child=serializers.DictField(),
        required=False,
        default=list,
    )


class MaterialUploadSerializer(serializers.Serializer):
    file = serializers.FileField(required=True)
    title = serializers.CharField(required=False, allow_blank=True, max_length=255)

    def validate_file(self, uploaded_file):
        filename = os.path.basename(uploaded_file.name or '')
        if not filename.lower().endswith('.pdf'):
            raise serializers.ValidationError('Only PDF files (.pdf) are allowed.')

        if uploaded_file.size == 0:
            raise serializers.ValidationError('The uploaded file is empty.')

        if uploaded_file.size > settings.MAX_UPLOAD_SIZE_BYTES:
            limit_label = (
                f'{settings.MAX_UPLOAD_SIZE_MB // 1024} GB'
                if settings.MAX_UPLOAD_SIZE_MB >= 1024 and settings.MAX_UPLOAD_SIZE_MB % 1024 == 0
                else f'{settings.MAX_UPLOAD_SIZE_MB} MB'
            )
            raise serializers.ValidationError(
                f'File size exceeds the maximum allowed limit of {limit_label}.'
            )

        content_type = getattr(uploaded_file, 'content_type', '') or ''
        allowed_types = ('application/pdf', 'application/x-pdf', 'application/octet-stream', '')
        if content_type and content_type.lower() not in allowed_types:
            raise serializers.ValidationError('Unsupported file MIME type. Please upload a valid PDF.')

        try:
            validate_pdf_header(uploaded_file)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc))

        return uploaded_file
