# Telematics Safety Engine

A Django REST API for ingesting vehicle telemetry, detecting driver safety violations, and scoring driver/vehicle risk — built for fleet and logistics operators in low-connectivity East African environments.

[![Tests](https://github.com/lonyoriconsulting-maker/telematics-safety-engine/actions/workflows/tests.yml/badge.svg)](https://github.com/lonyoriconsulting-maker/telematics-safety-engine/actions/workflows/tests.yml)
![License](https://img.shields.io/badge/license-MIT-blue)

## Overview

Fleets generate raw GPS/speed/fuel telemetry constantly, but raw data alone doesn't tell you which drivers are unsafe or which vehicles need attention. This engine ingests telemetry readings, runs them through rule-based anomaly detection (speeding, fuel siphoning), and produces a weighted risk score per driver and per vehicle — the kind of signal a fleet manager can act on without reading a spreadsheet.

## Core features

- **Telemetry ingestion** - POST /api/telemetry/ accepts structured readings tied to a trip/vehicle/driver
- **Anomaly detection** - rule-based checks for speed violations and fuel-siphoning patterns, run against incoming telemetry
- **Violation querying** - GET /api/violations/ with filtering by trip, vehicle, or violation type
- **Risk scoring** - weighted, capped-at-100 risk score per driver or vehicle, bucketed into HIGH / MEDIUM / LOW
- **Admin panel** - inline violation/telemetry review per trip via Django admin
- **Test coverage** - 27 tests (pytest-django) across models, anomaly detection, API endpoints, and scoring logic

## Architecture

```text
config/          Project settings, URL routing
engine/
  models.py      Vehicle, Driver, TripLog, TelemetryReading, Violation
  serializers.py DRF serializers for telemetry ingestion
  anomalies.py   Speed violation + fuel-siphoning detection logic
  scoring.py     calculate_risk_score - weighted, capped, leveled
  views.py       API endpoints
  admin.py       Admin panel config (TabularInline for violations)
tests/
  conftest.py       Shared fixtures (api_client, vehicle, driver, trip)
  test_models.py
  test_anomalies.py
  test_api.py
  test_scoring.py
```

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | /api/telemetry/ | Ingest a telemetry reading |
| GET | /api/violations/ | List violations, filterable by trip, vehicle, type |
| GET | /api/drivers/<id>/risk-score/ | Weighted risk score for a driver |
| GET | /api/vehicles/<id>/risk-score/ | Weighted risk score for a vehicle |

## Setup

```bash
git clone https://github.com/lonyoriconsulting-maker/telematics-safety-engine.git
cd telematics-safety-engine
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## Running tests

```bash
pytest -v
```

## Tech stack

Django, Django REST Framework, SQLite (dev), pytest-django

## License

MIT
