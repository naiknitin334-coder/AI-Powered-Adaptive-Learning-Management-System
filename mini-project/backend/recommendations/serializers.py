from django.utils import timezone
from rest_framework import serializers
from .models import StudyPlanItem


class StudyPlanItemSerializer(serializers.ModelSerializer):
    material_title = serializers.CharField(source='material.title', read_only=True, default=None)
    course_title = serializers.CharField(source='course.title', read_only=True, default=None)

    class Meta:
        model = StudyPlanItem
        fields = (
            'id',
            'title',
            'topic',
            'tags',
            'priority',
            'task_type',
            'estimated_minutes',
            'classification',
            'recommendation',
            'reason',
            'material',
            'material_title',
            'course',
            'course_title',
            'suggested_date',
            'status',
            'completed_at',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'material',
            'material_title',
            'course',
            'course_title',
            'suggested_date',
            'completed_at',
            'created_at',
            'updated_at',
        )


class StudyPlanCustomCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    topic = serializers.CharField(max_length=150, required=False, allow_blank=True, default='')
    tags = serializers.ListField(
        child=serializers.CharField(max_length=60),
        required=False,
        default=list,
    )
    priority = serializers.ChoiceField(
        choices=[StudyPlanItem.PRIORITY_HIGH, StudyPlanItem.PRIORITY_MEDIUM, StudyPlanItem.PRIORITY_LOW],
        default=StudyPlanItem.PRIORITY_MEDIUM,
    )
    estimated_minutes = serializers.IntegerField(min_value=5, max_value=180, default=15)

    def validate_title(self, value):
        cleaned = (value or '').strip()
        if len(cleaned) < 3:
            raise serializers.ValidationError('Task title must be at least 3 characters.')
        return cleaned

    def validate_tags(self, value):
        cleaned = []
        for item in value or []:
            tag = str(item).strip()[:60]
            if tag and tag not in cleaned:
                cleaned.append(tag)
        return cleaned[:5]


class StudyPlanStatusUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudyPlanItem
        fields = ('status',)

    def update(self, instance, validated_data):
        new_status = validated_data.get('status', instance.status)
        instance.status = new_status
        instance.completed_at = timezone.now() if new_status == StudyPlanItem.STATUS_COMPLETED else None
        instance.save(update_fields=['status', 'completed_at', 'updated_at'])
        return instance


class PracticeTopicRequestSerializer(serializers.Serializer):
    topic = serializers.CharField(max_length=150)
    material_id = serializers.IntegerField(required=False, allow_null=True)
    course_id = serializers.IntegerField(required=False, allow_null=True)
    question_count = serializers.IntegerField(min_value=5, max_value=15, default=5)
    difficulty = serializers.ChoiceField(choices=['easy', 'medium', 'hard', 'mixed'], default='mixed')


class StudyPlanExplainRequestSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255)
    tags = serializers.ListField(
        child=serializers.CharField(max_length=60),
        required=False,
        default=list,
    )

    def validate_title(self, value):
        cleaned = (value or '').strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError('Please provide a topic title.')
        return cleaned

    def validate_tags(self, value):
        return [str(t).strip()[:60] for t in (value or []) if str(t).strip()][:8]
