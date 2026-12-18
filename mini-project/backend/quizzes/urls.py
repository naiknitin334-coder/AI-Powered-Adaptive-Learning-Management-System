from django.urls import path
from .views import (
    AttemptCertificateDownloadView,
    AttemptCertificateView,
    CertificateListView,
    QuizAttemptDetailView,
    QuizAttemptListView,
    QuizDetailView,
    QuizGenerateView,
    QuizListView,
    StartQuizAttemptView,
    SubmitQuizAttemptView,
)

urlpatterns = [
    path('quizzes/', QuizListView.as_view(), name='quiz-list'),
    path('quizzes/generate/', QuizGenerateView.as_view(), name='quiz-generate'),
    path('quizzes/<int:pk>/', QuizDetailView.as_view(), name='quiz-detail'),
    path('quizzes/<int:pk>/start/', StartQuizAttemptView.as_view(), name='quiz-start'),
    path('attempts/', QuizAttemptListView.as_view(), name='attempt-list'),
    path('attempts/<int:pk>/', QuizAttemptDetailView.as_view(), name='attempt-detail'),
    path('attempts/<int:pk>/submit/', SubmitQuizAttemptView.as_view(), name='attempt-submit'),
    path('attempts/<int:pk>/certificate/', AttemptCertificateView.as_view(), name='attempt-certificate'),
    path('attempts/<int:pk>/certificate/download/', AttemptCertificateDownloadView.as_view(), name='attempt-certificate-download'),
    path('certificates/', CertificateListView.as_view(), name='certificate-list'),
]
