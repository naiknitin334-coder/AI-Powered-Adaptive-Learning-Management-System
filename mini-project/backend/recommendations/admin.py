from django.contrib import admin
from .models import StudyPlanItem


@admin.register(StudyPlanItem)
class StudyPlanItemAdmin(admin.ModelAdmin):
    list_display = ('topic', 'owner', 'classification', 'status', 'suggested_date', 'created_at')
    list_filter = ('status', 'classification', 'suggested_date')
    search_fields = ('topic', 'recommendation', 'owner__email')
