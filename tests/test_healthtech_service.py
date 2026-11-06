import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from healthtech_service import Listing, choose_notifications


def test_only_actionable_appointments_become_notifications():
    listings = [
        Listing("source-a", "North Clinic", "https://north.example/book", True),
        Listing("source-b", "South Clinic", "https://south.example/book", False),
        Listing("source-c", "West Clinic", "", True),
    ]

    assert choose_notifications(listings) == [
        {
            "provider": "North Clinic",
            "appointment_url": "https://north.example/book",
            "message": "A new appointment source is available.",
        }
    ]
