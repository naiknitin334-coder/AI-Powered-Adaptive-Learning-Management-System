from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import get_dashboard_overview, get_topic_performance


class AnalyticsOverviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = get_dashboard_overview(request.user)
        return Response(data, status=status.HTTP_200_OK)


class TopicAnalyticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        data = get_topic_performance(request.user)
        return Response(data, status=status.HTTP_200_OK)
