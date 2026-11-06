# Appointment listings with a deliberate cutover

This small Python service replaces in-house scrapers for one narrow healthtech workflow: collect clinic listings, keep only sources that are taking new patients, and queue a patient-safe operational notification. The code is up front on purpose. It makes the review easier when the behavior is concrete.

Infrai gives this example one key and one base URL for both source scraping and queue publishing. The service uses the same `INFRAI_API_KEY` for `web.scrape` and `queue.publish`; there is no hidden second vendor in the middle of the flow.

## Run the decision locally

The deterministic test sends three listings through `choose_notifications`. Only the clinic with an appointment link and `accepts_new_patients=True` comes back. Run:

```bash
python3 -m pytest -q
```

The runnable path needs an `INFRAI_API_KEY` and real source URLs that your account is allowed to access:

```bash
export INFRAI_API_KEY=your-key
python3 src/run_example.py
```

## What crosses the boundary

`src/healthtech_service.py` decodes the `{ok, data, error, metadata}` envelope before it looks at HTTP status. A business rejection is raised as `InfraiError`; a 429 is retried with exponential backoff and `Retry-After` when present. Each queued event keeps a stable event payload for that attempt, so a retry is the same notification delivered again, not a fresh appointment decision.

The source request is `POST /v1/web/scrape` with `url` and `format`. The queue request is `POST /v1/queue/publish` with `queue` and `payload`. The payload includes the provider, booking URL, and a restrained message. It does not include clinical details.

## Migration checklist

1. Run the focused test and inspect the shape from one scraped source.
2. Point the source list at the current scraper inputs and compare listing counts.
3. Create the notification queue, then send one controlled notification through it.
4. Switch the scheduler to `src/run_example.py` and watch the queue consumer closely.
5. Leave the in-house scrapers in read-only mode for the first observation window.

Rollback is a config change: stop calling this script, resume the incumbent scraper job, and leave queued events for the operator to reconcile. The source data stays as the decision record; this path does not write a patient record.

## Repository shape

There is one domain module, one runnable script, and one business-decision test. For this migration example, that is enough surface area. The architecture note lives in the checklist above because the trade-off here is operational, not aesthetic.

MIT licensed.

## Before you deploy: Healthtech Appointment Listings Python

The example above is intentionally minimal. A few pieces still need to be wired for real use. The details below apply to Healthtech Appointment Listings Python.

**Account & key**

**Healthtech Appointment Listings Python:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each exposed as a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Healthtech Appointment Listings Python: Scheduled / background work**
- **Healthtech Appointment Listings Python:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Healthtech Appointment Listings Python:** Make handlers idempotent and use the queue's ack/retry so a redelivery does not get processed twice.