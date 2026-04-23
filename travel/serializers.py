from django.db import IntegrityError, transaction
from rest_framework import serializers
from rest_framework.exceptions import APIException

from travel.exceptions import ArtInstituteNotFoundError, ArtInstituteServiceError
from travel.models import ProjectPlace, TravelProject
from travel.services import ArtInstituteService


class ImportedPlaceInputSerializer(serializers.Serializer):
    external_id = serializers.IntegerField(min_value=1)
    notes = serializers.CharField(required=False, allow_blank=True)


class ProjectPlaceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectPlace
        fields = [
            "id",
            "project",
            "external_id",
            "title",
            "artist_display",
            "artwork_type_title",
            "api_link",
            "notes",
            "is_visited",
            "visited_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "project",
            "title",
            "artist_display",
            "artwork_type_title",
            "api_link",
            "visited_at",
            "created_at",
            "updated_at",
        ]


class ProjectPlaceCreateSerializer(serializers.Serializer):
    external_id = serializers.IntegerField(min_value=1)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        project = self.context["project"]
        if project.places.count() >= 10:
            raise serializers.ValidationError("A project can have at most 10 places.")
        if project.places.filter(external_id=attrs["external_id"]).exists():
            raise serializers.ValidationError("This place already exists in the project.")
        return attrs

    def create(self, validated_data):
        project = self.context["project"]
        service = ArtInstituteService()

        try:
            artwork = service.get_artwork(validated_data["external_id"])
        except ArtInstituteNotFoundError as exc:
            raise serializers.ValidationError({"external_id": str(exc)}) from exc
        except ArtInstituteServiceError as exc:
            raise APIException(str(exc)) from exc

        try:
            return ProjectPlace.objects.create(
                project=project,
                external_id=artwork["external_id"],
                title=artwork["title"],
                artist_display=artwork["artist_display"],
                artwork_type_title=artwork["artwork_type_title"],
                api_link=artwork["api_link"],
                imported_payload=artwork["imported_payload"],
                notes=validated_data.get("notes", ""),
            )
        except IntegrityError as exc:
            raise serializers.ValidationError("This place already exists in the project.") from exc


class ProjectPlaceUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectPlace
        fields = ["notes", "is_visited"]


class TravelProjectSerializer(serializers.ModelSerializer):
    places = ProjectPlaceSerializer(many=True, read_only=True)
    places_count = serializers.SerializerMethodField()

    class Meta:
        model = TravelProject
        fields = [
            "id",
            "name",
            "description",
            "start_date",
            "is_completed",
            "places_count",
            "places",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "is_completed", "places_count", "places", "created_at", "updated_at"]

    def get_places_count(self, obj):
        annotated_count = getattr(obj, "places_count", None)
        if annotated_count is not None:
            return annotated_count
        return obj.places.count()


class TravelProjectWriteSerializer(serializers.ModelSerializer):
    places = ImportedPlaceInputSerializer(many=True, required=False)

    class Meta:
        model = TravelProject
        fields = ["id", "name", "description", "start_date", "places"]
        read_only_fields = ["id"]

    def validate_places(self, value):
        if len(value) > 10:
            raise serializers.ValidationError("A project can have at most 10 places.")

        external_ids = [item["external_id"] for item in value]
        if len(external_ids) != len(set(external_ids)):
            raise serializers.ValidationError("Places must be unique within the request payload.")
        return value

    def validate(self, attrs):
        if self.instance and "places" in self.initial_data:
            raise serializers.ValidationError(
                {"places": "Use the project places endpoints to add or edit places."}
            )
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        places_data = validated_data.pop("places", [])
        project = TravelProject.objects.create(**validated_data)
        service = ArtInstituteService()

        for place_data in places_data:
            try:
                artwork = service.get_artwork(place_data["external_id"])
            except ArtInstituteNotFoundError as exc:
                raise serializers.ValidationError({"places": [str(exc)]}) from exc
            except ArtInstituteServiceError as exc:
                raise APIException(str(exc)) from exc

            ProjectPlace.objects.create(
                project=project,
                external_id=artwork["external_id"],
                title=artwork["title"],
                artist_display=artwork["artist_display"],
                artwork_type_title=artwork["artwork_type_title"],
                api_link=artwork["api_link"],
                imported_payload=artwork["imported_payload"],
                notes=place_data.get("notes", ""),
            )

        return project

    def update(self, instance, validated_data):
        validated_data.pop("places", None)
        return super().update(instance, validated_data)
