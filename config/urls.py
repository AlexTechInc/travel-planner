from django.contrib import admin
from django.urls import include, path
from rest_framework.renderers import JSONOpenAPIRenderer
from rest_framework.schemas import get_schema_view


schema_view = get_schema_view(
    title="Travel Planner API",
    description="Interview-ready travel planning API built with Django REST Framework.",
    version="1.0.0",
    renderer_classes=[JSONOpenAPIRenderer],
)


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", schema_view, name="openapi-schema"),
    path("api/", include("travel.urls")),
    path("api-auth/", include("rest_framework.urls")),
]
