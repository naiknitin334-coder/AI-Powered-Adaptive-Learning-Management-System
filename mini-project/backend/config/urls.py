from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from materials.views import MaterialChatView, MaterialExplainView
from quizzes.views import QuizGenerateView
from recommendations.views import StudyPlanExplainView, StudyPlanGenerateView

admin.site.site_header = 'LearnAI Administration'
admin.site.site_title = 'LearnAI Admin Portal'
admin.site.index_title = 'Platform Management'


def api_root(request):
    return JsonResponse({
        'status': 'ok',
        'service': 'LearnAI API',
        'version': 'v1',
        'endpoints': {
            'auth': '/api/v1/auth/',
            'materials': '/api/v1/materials/',
            'courses': '/api/v1/courses/',
            'my_courses': '/api/v1/my-courses/',
            'quizzes': '/api/v1/quizzes/',
            'attempts': '/api/v1/attempts/',
            'analytics': '/api/v1/analytics/',
            'recommendations': '/api/v1/recommendations/',
            'study_plan': '/api/v1/study-plan/',
            'admin': '/admin/',
        },
    })


urlpatterns = [
    path('', api_root, name='root-health'),
    path('api/v1/', api_root, name='api-v1-root'),
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('accounts.urls')),
    path('api/v1/materials/', include('materials.urls')),
    path('api/materials/explain', MaterialExplainView.as_view(), name='api-materials-explain-noslash'),
    path('api/materials/explain/', MaterialExplainView.as_view(), name='api-materials-explain'),
    path('api/materials/chat', MaterialChatView.as_view(), name='api-materials-chat-noslash'),
    path('api/materials/chat/', MaterialChatView.as_view(), name='api-materials-chat'),
    path('api/study-plan/generate', StudyPlanGenerateView.as_view(), name='api-study-plan-generate-noslash'),
    path('api/study-plan/generate/', StudyPlanGenerateView.as_view(), name='api-study-plan-generate'),
    path('api/study-plan/explain', StudyPlanExplainView.as_view(), name='api-study-plan-explain-noslash'),
    path('api/study-plan/explain/', StudyPlanExplainView.as_view(), name='api-study-plan-explain'),
    path('api/quizzes/generate', QuizGenerateView.as_view(), name='api-quizzes-generate-noslash'),
    path('api/quizzes/generate/', QuizGenerateView.as_view(), name='api-quizzes-generate'),
    path('api/v1/', include('quizzes.urls')),
    path('api/v1/analytics/', include('analytics.urls')),
    path('api/v1/', include('recommendations.urls')),
    path('api/v1/', include('courses.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
