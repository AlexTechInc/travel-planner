import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from travel.models import ProjectPlace, TravelProject
from travel.services import ArtInstituteService


def build_artwork_payload(artwork_id: int) -> dict:
    return {
        "external_id": artwork_id,
        "title": f"Artwork {artwork_id}",
        "artist_display": "Claude Monet",
        "artwork_type_title": "Painting",
        "api_link": f"https://api.artic.edu/api/v1/artworks/{artwork_id}",
        "imported_payload": {"id": artwork_id, "title": f"Artwork {artwork_id}"},
    }


def create_place(project: TravelProject, external_id: int, is_visited: bool = False) -> ProjectPlace:
    return ProjectPlace.objects.create(
        project=project,
        external_id=external_id,
        title=f"Artwork {external_id}",
        artist_display="Claude Monet",
        artwork_type_title="Painting",
        api_link=f"https://api.artic.edu/api/v1/artworks/{external_id}",
        imported_payload={"id": external_id},
        is_visited=is_visited,
    )


@pytest.fixture
def api_client(db):
    user_model = get_user_model()
    user = user_model.objects.create_user(username="tester", password="secret12345")
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def mocked_artic(monkeypatch):
    def fake_get_artwork(self, artwork_id: int):
        return build_artwork_payload(artwork_id)

    monkeypatch.setattr(ArtInstituteService, "get_artwork", fake_get_artwork)


@pytest.mark.django_db
def test_create_project_with_places(api_client, mocked_artic):
    response = api_client.post(
        reverse("project-list"),
        {
            "name": "Chicago Weekend",
            "description": "Plan for the museum route",
            "start_date": "2026-05-01",
            "places": [
                {"external_id": 101, "notes": "Book tickets"},
                {"external_id": 202, "notes": "Visit first"},
            ],
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.data["name"] == "Chicago Weekend"
    assert response.data["places_count"] == 2
    assert len(response.data["places"]) == 2
    assert TravelProject.objects.get().places.count() == 2


@pytest.mark.django_db
def test_cannot_add_duplicate_place_to_project(api_client, mocked_artic):
    project = TravelProject.objects.create(name="Museum tour")
    create_place(project, external_id=77)

    response = api_client.post(
        reverse("project-place-list", kwargs={"project_pk": project.pk}),
        {"external_id": 77, "notes": "Duplicate attempt"},
        format="json",
    )

    assert response.status_code == 400
    assert "already exists" in str(response.data)


@pytest.mark.django_db
def test_cannot_add_more_than_ten_places(api_client, mocked_artic):
    project = TravelProject.objects.create(name="Big route")
    for external_id in range(1, 11):
        create_place(project, external_id=external_id)

    response = api_client.post(
        reverse("project-place-list", kwargs={"project_pk": project.pk}),
        {"external_id": 999},
        format="json",
    )

    assert response.status_code == 400
    assert "at most 10 places" in str(response.data)


@pytest.mark.django_db
def test_project_becomes_completed_when_all_places_are_visited(api_client):
    project = TravelProject.objects.create(name="Completion flow")
    first_place = create_place(project, external_id=1)
    second_place = create_place(project, external_id=2)

    first_response = api_client.patch(
        reverse("project-place-detail", kwargs={"project_pk": project.pk, "pk": first_place.pk}),
        {"is_visited": True},
        format="json",
    )
    project.refresh_from_db()

    assert first_response.status_code == 200
    assert project.is_completed is False

    second_response = api_client.patch(
        reverse("project-place-detail", kwargs={"project_pk": project.pk, "pk": second_place.pk}),
        {"is_visited": True},
        format="json",
    )
    project.refresh_from_db()

    assert second_response.status_code == 200
    assert project.is_completed is True


@pytest.mark.django_db
def test_cannot_delete_project_with_visited_places(api_client):
    project = TravelProject.objects.create(name="Protected delete")
    create_place(project, external_id=12, is_visited=True)

    response = api_client.delete(reverse("project-detail", kwargs={"pk": project.pk}))

    assert response.status_code == 400
    assert TravelProject.objects.filter(pk=project.pk).exists()
