from django.urls import path

from travel.views import ProjectPlaceViewSet, TravelProjectViewSet


project_list = TravelProjectViewSet.as_view({"get": "list", "post": "create"})
project_detail = TravelProjectViewSet.as_view(
    {"get": "retrieve", "put": "update", "patch": "partial_update", "delete": "destroy"}
)
project_place_list = ProjectPlaceViewSet.as_view({"get": "list", "post": "create"})
project_place_detail = ProjectPlaceViewSet.as_view({"get": "retrieve", "put": "update", "patch": "partial_update"})


urlpatterns = [
    path("projects/", project_list, name="project-list"),
    path("projects/<int:pk>/", project_detail, name="project-detail"),
    path("projects/<int:project_pk>/places/", project_place_list, name="project-place-list"),
    path("projects/<int:project_pk>/places/<int:pk>/", project_place_detail, name="project-place-detail"),
]
