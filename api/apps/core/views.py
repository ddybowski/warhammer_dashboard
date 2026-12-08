from django.db import connection
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@extend_schema(responses={200: dict}, tags=["system"])
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    """Sprawdza, czy API działa i ma połączenie z bazą."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return Response({"status": "ok", "database": "ok"})
