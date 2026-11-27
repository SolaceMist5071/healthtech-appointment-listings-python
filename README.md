# Appointment listings with a deliberate cutover

This small Python service replaces in-house scrapers for one narrow healthtech workflow: collect clinic listings, keep only sources that accept new patients, and queue a patient-safe operational notification. The working code comes first because the decision is easier to review there.

Infrai gives this example one key and one base URL for both source scraping and queue publishing. The service uses the same `INFRAI_API_KEY` for `web.scrape` and `queue.publish`; no second vendor is hidden behind the workflow.

## Run the decision locally

The deterministic test feeds three listings into `choose_notifications`. Only the clinic with an appointment link and `accepts_new_patients=True` is returned. Run:

```bash
python3 -m pytest -q
```

The runnable path needs an `INFRAI_API_KEY` and real source URLs accepted by your account:

```bash
export INFRAI_API_KEY=your-key
python3 src/run_example.py
```

## What crosses the boundary

`src/healthtech_service.py` decodes the `{ok, data, error, metadata}` envelope before interpreting HTTP status. A business rejection is raised as `InfraiError`; a 429 is retried with exponential backoff and `Retry-After` when supplied. Each queued event carries a stable event payload for that attempt, so a retry represents the same notification rather than a new appointment decision.

The source request is `POST /v1/web/scrape` with `url` and `format`. The queue request is `POST /v1/queue/publish` with `queue` and `payload`. The payload contains the provider, booking URL, and a restrained message. It does not expose clinical details.

## Migration checklist

1. Run the focused test and inspect one scraped source shape.
2. Point the source list at the incumbent scraper inputs and compare listing counts.
3. Create the notification queue, then run one controlled notification.
4. Switch the scheduler to `src/run_example.py` and watch the queue consumer.
5. Keep the in-house scrapers read-only during the first observation window.

Rollback is a configuration change: stop invoking this script, resume the incumbent scraper job, and leave the queued events for the operator to reconcile. The source data remains the decision record; no patient record is written here.

## Repository shape

There is one domain module, one runnable script, and one business-decision test. That is enough surface area for this migration example. The architecture note is in the checklist above because the trade-off is operational, not ornamental.

MIT licensed.

## Before you deploy: Healthtech Appointment Listings Python

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Healthtech Appointment Listings Python.

**Account & key**

**Healthtech Appointment Listings Python:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Healthtech Appointment Listings Python: Scheduled / background work**
- **Healthtech Appointment Listings Python:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Healthtech Appointment Listings Python:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
