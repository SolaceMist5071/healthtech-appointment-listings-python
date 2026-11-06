from healthtech_service import aggregate_sources, from_environment


if __name__ == "__main__":
    client = from_environment()
    notifications = aggregate_sources(
        client,
        ["https://example.org/clinics/a", "https://example.org/clinics/b"],
        "healthtech-appointment-notifications",
    )
    print(f"queued {len(notifications)} patient-safe notifications")
