# Phase 1 EV-Hub Migration (Vertical Slice)

## Goal
Build an additive EV charging hub simulation slice on top of the existing twin core, while keeping all barracks workflows and APIs backward compatible.

## Scope in this phase
- EV session events in scenarios (`session_arrival`, `session_departure`)
- Control policy selection per run (`fair_share`, `deadline`, `peak_shave`)
- EV load allocation in deterministic loop
- EV KPI summary in run results
- EV telemetry points for observability

## File-by-file implementation tickets

### `backend/app/models.py`
- Add `EVSessionEvent` model.
- Extend `ScenarioDefinition` with `ev_session_events`.
- Extend `RunRequest` with `control_policy`.
- Extend `RunSummary` with EV KPIs:
  - `sessions_total`
  - `sessions_completed`
  - `avg_wait_s`
  - `energy_delivered_kwh`
  - `ev_peak_power_kw`
  - `sla_met_pct`

### `backend/app/deterministic.py`
- Add runtime EV session state machine.
- Ingest `scenario.ev_session_events` during tick loop.
- Implement control policy based power allocation:
  - `fair_share`
  - `deadline`
  - `peak_shave`
- Add EV demand to total demand.
- Emit EV telemetry metrics:
  - `ev_total_power_kw`
  - `ev_active_sessions`
  - `ev_sessions_completed`
- Populate EV KPIs in `RunSummary`.
- Extend assertion metric map for EV KPI assertions.

### `backend/app/run_service.py`
- Pass `request.control_policy` into `run_simulation(...)`.

### `backend/tests/test_api.py`
- Add EV scenario/model-pack fixtures.
- Add integration test that validates EV KPI population in completed runs.

## Out of scope (next phases)
- OCPP live adapter implementation
- Session billing logic/tariffs
- Charger firmware-specific behavior
- Multi-site optimization and market dispatch

## Acceptance criteria
- Existing test suite remains green.
- New EV test passes and verifies KPI presence.
- Existing non-EV scenarios execute without behavior regressions.
- No breaking REST/API changes.
