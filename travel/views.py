from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from travel.filters import ProjectPlaceFilter, TravelProjectFilter
from travel.models import ProjectPlace, TravelProject
from travel.serializers import (
    ProjectPlaceCreateSerializer,
    ProjectPlaceSerializer,
    ProjectPlaceUpdateSerializer,
    TravelProjectSerializer,
    TravelProjectWriteSerializer,
)


class TravelProjectViewSet(viewsets.ModelViewSet):
    filterset_class = TravelProjectFilter
    ordering_fields = ["created_at", "start_date", "name"]
    search_fields = ["name", "description"]

    def get_queryset(self):
        return (
            TravelProject.objects.all()
            .annotate(places_count=Count("places"))
            .prefetch_related("places")
        )

    def get_serializer_class(self):
        if self.action in {"create", "update", "partial_update"}:
            return TravelProjectWriteSerializer
        return TravelProjectSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        project = serializer.save()
        output = TravelProjectSerializer(project, context=self.get_serializer_context())
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        project = serializer.save()
        output = TravelProjectSerializer(project, context=self.get_serializer_context())
        return Response(output.data)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.places.filter(is_visited=True).exists():
            raise ValidationError({"detail": "Projects with visited places cannot be deleted."})
        try:
            self.perform_destroy(instance)
        except DjangoValidationError as exc:
            raise ValidationError({"detail": exc.message}) from exc
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjectPlaceViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    filterset_class = ProjectPlaceFilter
    ordering_fields = ["created_at", "title", "external_id"]
    search_fields = ["title", "notes", "artist_display"]

    def get_project(self):
        project_pk = self.kwargs.get("project_pk")
        if project_pk is None:
            return None
        return get_object_or_404(TravelProject, pk=project_pk)

    def get_queryset(self):
        queryset = ProjectPlace.objects.select_related("project")
        project_pk = self.kwargs.get("project_pk")
        if project_pk is None:
            return queryset.none()
        return queryset.filter(project_id=project_pk)

    def get_serializer_class(self):
        if self.action == "create":
            return ProjectPlaceCreateSerializer
        if self.action in {"update", "partial_update"}:
            return ProjectPlaceUpdateSerializer
        return ProjectPlaceSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        project = self.get_project()
        if project is not None:
            context["project"] = project
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        place = serializer.save()
        output = ProjectPlaceSerializer(place, context=self.get_serializer_context())
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        place = serializer.save()
        output = ProjectPlaceSerializer(place, context=self.get_serializer_context())
        return Response(output.data)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)
