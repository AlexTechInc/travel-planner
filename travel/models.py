from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import post_delete, post_save, pre_delete
from django.dispatch import receiver
from django.utils import timezone


class TravelProject(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    start_date = models.DateField(blank=True, null=True)
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name

    def refresh_completion_state(self, save: bool = True) -> None:
        has_places = self.places.exists()
        is_completed = has_places and not self.places.filter(is_visited=False).exists()
        if self.is_completed != is_completed:
            self.is_completed = is_completed
            if save:
                self.save(update_fields=["is_completed", "updated_at"])


class ProjectPlace(models.Model):
    project = models.ForeignKey(TravelProject, on_delete=models.CASCADE, related_name="places")
    external_id = models.PositiveIntegerField()
    title = models.CharField(max_length=255)
    artist_display = models.TextField(blank=True)
    artwork_type_title = models.CharField(max_length=255, blank=True)
    api_link = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    is_visited = models.BooleanField(default=False)
    visited_at = models.DateTimeField(blank=True, null=True)
    imported_payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(fields=["project", "external_id"], name="unique_project_place"),
        ]

    def __str__(self) -> str:
        return f"{self.project.name}: {self.title}"

    def clean(self) -> None:
        if self._state.adding and self.project_id and self.project.places.count() >= 10:
            raise ValidationError("A project can have at most 10 places.")

    def save(self, *args, **kwargs):
        if self.is_visited and not self.visited_at:
            self.visited_at = timezone.now()
        if not self.is_visited:
            self.visited_at = None
        super().save(*args, **kwargs)


@receiver(post_save, sender=ProjectPlace)
@receiver(post_delete, sender=ProjectPlace)
def sync_project_completion(sender, instance, **kwargs):
    instance.project.refresh_completion_state()


@receiver(pre_delete, sender=TravelProject)
def block_project_delete_when_places_visited(sender, instance, **kwargs):
    if instance.places.filter(is_visited=True).exists():
        raise ValidationError("Projects with visited places cannot be deleted.")
