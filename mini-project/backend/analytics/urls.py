from django.urls import path
from .views import AnalyticsOverviewView, TopicAnalyticsView

urlpatterns = [
    path('overview/', AnalyticsOverviewView.as_view(), name='analytics-overview'),
    path('topics/', TopicAnalyticsView.as_view(), name='analytics-topics'),
]
