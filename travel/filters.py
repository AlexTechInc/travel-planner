import django_filters

from travel.models import ProjectPlace, TravelProject


class TravelProjectFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(field_name="name", lookup_expr="icontains")
    is_completed = django_filters.BooleanFilter(field_name="is_completed")
    start_date = django_filters.DateFromToRangeFilter(field_name="start_date")

    class Meta:
        model = TravelProject
        fields = ["is_completed", "start_date", "name"]


class ProjectPlaceFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(field_name="title", lookup_expr="icontains")
    is_visited = django_filters.BooleanFilter(field_name="is_visited")
    external_id = django_filters.NumberFilter(field_name="external_id")

    class Meta:
        model = ProjectPlace
        fields = ["title", "is_visited", "external_id"]
