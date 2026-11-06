"""Healthtech listing aggregation with a patient-safe notification decision."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        for attempt in range(3):
            request = Request(
                self.base_url + path,
                data=json.dumps(body).encode("utf-8"),
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    raw = response.read().decode("utf-8")
                    retry_after = None
            except HTTPError as error:
                status = error.code
                raw = error.read().decode("utf-8")
                retry_after = error.headers.get("Retry-After")
            except URLError as error:
                if attempt == 2:
                    raise RuntimeError(f"transport error: {error.reason}") from error
                time.sleep(2**attempt)
                continue

            envelope = json.loads(raw)
            if status == 429 and attempt < 2:
                time.sleep(float(retry_after or 2**attempt))
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status >= 500:
                raise RuntimeError(f"Infrai server response: {status}")
            return envelope
        raise RuntimeError("request retry budget exhausted")

    def scrape_listing(self, url: str) -> dict[str, Any]:
        return self._post("/v1/web/scrape", {"url": url, "format": "markdown"})

    def publish_notification(self, queue: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self._post("/v1/queue/publish", {"queue": queue, "payload": payload})


@dataclass(frozen=True)
class Listing:
    source_url: str
    provider: str
    appointment_url: str
    accepts_new_patients: bool


def choose_notifications(listings: list[Listing]) -> list[dict[str, str]]:
    """Only notify for listings that can actually accept a new appointment."""
    return [
        {
            "provider": listing.provider,
            "appointment_url": listing.appointment_url,
            "message": "A new appointment source is available.",
        }
        for listing in listings
        if listing.accepts_new_patients and listing.appointment_url
    ]


def aggregate_sources(client: InfraiClient, source_urls: list[str], queue: str) -> list[dict[str, str]]:
    listings: list[Listing] = []
    for source_url in source_urls:
        data = client.scrape_listing(source_url)
        for item in data.get("data", {}).get("listings", []):
            listings.append(Listing(source_url=source_url, **item))
    notifications = choose_notifications(listings)
    for notification in notifications:
        event = {"event_id": str(uuid.uuid4()), "notification": notification}
        client.publish_notification(queue, event)
    return notifications


def from_environment() -> InfraiClient:
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        raise RuntimeError("INFRAI_API_KEY is required")
    return InfraiClient(api_key)
