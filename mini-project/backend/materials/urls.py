from django.urls import path
from .views import (
    GenerateQuizFromMaterialView,
    MaterialChatView,
    MaterialDetailDeleteView,
    MaterialExplainView,
    MaterialListCreateView,
)

urlpatterns = [
    path('', MaterialListCreateView.as_view(), name='material-list-create'),
    path('explain/', MaterialExplainView.as_view(), name='material-explain-body'),
    path('chat/', MaterialChatView.as_view(), name='material-chat-body'),
    path('<int:pk>/', MaterialDetailDeleteView.as_view(), name='material-detail'),
    path('<int:pk>/explain/', MaterialExplainView.as_view(), name='material-explain'),
    path('<int:pk>/chat/', MaterialChatView.as_view(), name='material-chat'),
    path('<int:pk>/generate-quiz/', GenerateQuizFromMaterialView.as_view(), name='material-generate-quiz'),
]
