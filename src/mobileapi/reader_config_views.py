from django.db.models import Q
from django.http import HttpResponse
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .models import AssistantReaderConfig
from .reader_config import CONTRACT, MAX_VERSION, envelope, validate_reader_config


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def assistant_reader_config(request):
    raw = request.query_params.get("client_version", "")
    if not raw.isascii() or not raw.isdecimal() or len(raw) > 10:
        return Response({"error": "invalid_client_version"}, status=400)
    version = int(raw)
    if not CONTRACT["min_client_version"] <= version <= MAX_VERSION:
        return Response({"error": "unsupported_client_version"}, status=400)
    release = AssistantReaderConfig.objects.filter(published_at__isnull=False,
        min_client_version__lte=version).filter(Q(max_client_version__isnull=True) | Q(max_client_version__gte=version)) \
        .order_by("-published_at", "-pk").first()
    if release:
        try:
            validate_reader_config(release.config)
        except Exception:
            # Retain the client's last validated settings if the stored data is corrupt.
            return Response({"error": "reader_config_unavailable"}, status=503)
    body, etag = envelope(release)
    response = HttpResponse(status=304) if request.headers.get("If-None-Match") == etag else \
        HttpResponse(body, content_type="application/json")
    response["ETag"] = etag
    response["Cache-Control"] = "public, max-age=300, must-revalidate"
    response["Vary"] = "Accept-Encoding"
    return response
