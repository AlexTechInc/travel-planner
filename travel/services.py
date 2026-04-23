from typing import Any

import requests
from django.conf import settings
from django.core.cache import cache

from travel.exceptions import ArtInstituteNotFoundError, ArtInstituteServiceError


class ArtInstituteService:
    cache_prefix = "artic:artwork"

    def get_artwork(self, artwork_id: int) -> dict[str, Any]:
        cache_key = f"{self.cache_prefix}:{artwork_id}"
        cached = cache.get(cache_key)
        if cached:
            return cached

        url = f"{settings.ARTIC_API_BASE_URL}/artworks/{artwork_id}"
        try:
            response = requests.get(
                url,
                headers={"AIC-User-Agent": "travel-planner-assessment (admin@example.com)"},
                params={"fields": "id,title,artist_display,artwork_type_title,api_link"},
                timeout=settings.ARTIC_API_TIMEOUT,
            )
        except requests.RequestException as exc:
            raise ArtInstituteServiceError("Failed to reach Art Institute API.") from exc

        if response.status_code == 404:
            raise ArtInstituteNotFoundError("Artwork was not found in Art Institute API.")
        if response.status_code != 200:
            raise ArtInstituteServiceError("Art Institute API returned an unexpected response.")

        payload = response.json()
        data = payload.get("data")
        if not data:
            raise ArtInstituteNotFoundError("Artwork was not found in Art Institute API.")

        normalized = {
            "external_id": data["id"],
            "title": data.get("title", ""),
            "artist_display": data.get("artist_display") or "",
            "artwork_type_title": data.get("artwork_type_title") or "",
            "api_link": data.get("api_link") or "",
            "imported_payload": data,
        }
        cache.set(cache_key, normalized, timeout=settings.ARTIC_CACHE_TIMEOUT)
        return normalized
