# Telematics Safety Engine

A backend system that ingests vehicle telemetry data, detects unsafe or
suspicious driving behavior in real time, and produces per-driver /
per-vehicle risk scores. Built as a portfolio piece for the CMU Africa MSIT
application, focused on the kind of fleet-safety problem common to logistics
and transit operators in East Africa.

## Problem

Fleet operators (logistics companies, transit services) often have GPS/OBD
telemetry devices generating raw data, but no automated way to turn that data
into actionable safety signals. This project is a minimal but complete
pipeline: raw telemetry in, anomaly detection, violation records, and
aggregated risk scores out.

## Architecture

    Telemetry device / client
            |
            v
    POST /api/telemetry/  (TelemetryIngestView)
            |
            v
    run_all_checks() ---> engine/anomalies.py
            |               - check_speed_violation()
            |               - check_fuel_siphoning()
            v
    Violation record saved (if anomaly detected)
            |
            +-----------------------+-----------------------+
            |                                                |
    GET /api/violations/                     GET /api/drivers/<id>/risk-score/
    (filterable list)                        GET /api/vehicles/<id>/risk-score/
                                              (engine/scoring.py: weighted score,
                                               LOW / MEDIUM / HIGH bucket)

**Models:** `Vehicle`, `Driver`, `TripLog`, `TelemetryReading`, `Violation`
(see `engine/models.py`). Admin site includes inline read-only views of
readings and violations on each trip's detail page.

## Tech Stack

- Python 3, Django + Django REST Framework
- SQLite (dev) -- swappable for Postgres in production
- Runs in WSL2 (Ubuntu 22.04), designed with low-bandwidth / offline-first
  environments in mind

## Setup

    git clone https://github.com/lonyoriconsulting-maker/telematics-safety-engine.git
    cd telematics-safety-engine
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

## API Reference

### POST /api/telemetry/
Ingest a telemetry reading. Runs anomaly detection automatically on save.

    curl -X POST http://localhost:8000/api/telemetry/ \
      -H "Content-Type: application/json" \
      -d '{"trip": 2, "timestamp": "2026-07-11T10:00:00Z", "speed_kmh": 95, "fuel_level_liters": 40}'

### GET /api/telemetry/
List all telemetry readings.

### GET /api/violations/
List detected violations. Supports filters:
- `?trip=<id>`
- `?vehicle=<id>`
- `?type=SPEEDING` or `?type=FUEL_ANOMALY`

### GET /api/drivers/<id>/risk-score/
Aggregated risk score for a driver, based on their violation history.

    {
      "score": 25,
      "risk_level": "LOW",
      "total_violations": 2,
      "violation_breakdown": {"SPEEDING": 1, "FUEL_ANOMALY": 1},
      "driver_id": 1,
      "driver_name": "Gaude Laizer"
    }

### GET /api/vehicles/<id>/risk-score/
Same as above, aggregated by vehicle instead of driver.

**Scoring logic** (`engine/scoring.py`): SPEEDING = 10 points, FUEL_ANOMALY =
15 points, capped at 100. `LOW` under 30, `MEDIUM` 30-69, `HIGH` 70 and above.

## Roadmap

- [x] Module 1 -- Core models, admin registration, migrations
- [x] Module 2 -- Telemetry ingest endpoint (DRF)
- [x] Module 3 -- Anomaly detection engine (speeding, fuel anomaly)
- [x] Module 4 -- Violations list API + admin inlines
- [x] Module 5 -- Driver / vehicle risk-score endpoints
- [ ] Module 6 -- Automated test suite (pytest-django)
- [ ] Module 7 -- TBD (auth, pagination, or deployment config)

## Author

Lonyori Emmanuel Raphael Ole-Meiludie -- built as part of ongoing cloud/backend
upskilling and a CMU Africa MSIT portfolio.
