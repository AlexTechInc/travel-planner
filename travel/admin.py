from django.contrib import admin

from travel.models import ProjectPlace, TravelProject


class ProjectPlaceInline(admin.TabularInline):
    model = ProjectPlace
    extra = 0
    fields = ("external_id", "title", "notes", "is_visited", "visited_at")
    readonly_fields = ("title", "visited_at")


@admin.register(TravelProject)
class TravelProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "is_completed", "created_at")
    list_filter = ("is_completed", "start_date")
    search_fields = ("name", "description")
    inlines = [ProjectPlaceInline]


@admin.register(ProjectPlace)
class ProjectPlaceAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "external_id", "is_visited", "visited_at")
    list_filter = ("is_visited", "artwork_type_title")
    search_fields = ("title", "notes", "artist_display")
