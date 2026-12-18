from django.urls import path
from .views import (
    RecommendationsView,
    StartTopicPracticeView,
    StudyPlanDetailUpdateView,
    StudyPlanExplainView,
    StudyPlanGenerateView,
    StudyPlanListView,
    StudyPlanSyncView,
)

urlpatterns = [
    path('recommendations/', RecommendationsView.as_view(), name='recommendations-list'),
    path('study-plan/', StudyPlanListView.as_view(), name='study-plan-list'),
    path('study-plan/sync/', StudyPlanSyncView.as_view(), name='study-plan-sync'),
    path('study-plan/generate/', StudyPlanGenerateView.as_view(), name='study-plan-generate'),
    path('study-plan/explain/', StudyPlanExplainView.as_view(), name='study-plan-explain'),
    path('study-plan/practice-topic/', StartTopicPracticeView.as_view(), name='study-plan-practice-topic'),
    path('study-plan/<int:pk>/', StudyPlanDetailUpdateView.as_view(), name='study-plan-detail'),
]
