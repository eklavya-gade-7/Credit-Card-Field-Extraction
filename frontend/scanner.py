"""Backend client for CardVision (image-upload mode).

The frontend uploads one card image; these helpers talk to the FastAPI backend:
  * check_health   -> is the backend up?
  * extract_image  -> POST an uploaded image to /extract, return detected fields
"""
from __future__ import annotations

import requests

REQUIRED_FIELDS = ("card_number", "card_holder", "expiry")


def check_health(backend_url: str, timeout: float = 2.0) -> bool:
    try:
        return requests.get(f"{backend_url.rstrip('/')}/health", timeout=timeout).ok
    except requests.RequestException:
        return False


def extract_image(backend_url: str, image_bytes: bytes,
                  filename: str = "card.jpg", content_type: str = "image/jpeg",
                  timeout: float = 60.0) -> dict:
    """POST an uploaded image to /extract; return its detected fields ({} on error)."""
    try:
        resp = requests.post(
            f"{backend_url.rstrip('/')}/extract",
            files={"image": (filename, image_bytes, content_type)},
            timeout=timeout,
        )
        resp.raise_for_status()
        return resp.json().get("fields", {})
    except (requests.RequestException, ValueError):
        return {}
