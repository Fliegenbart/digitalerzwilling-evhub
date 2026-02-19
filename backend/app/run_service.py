from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

from .adapters import build_adapters
from .deterministic import run_simulation
from .models import ModelPack, RunRecord, RunRequest, RunState, RunStatus, ScenarioDefinition
from .reporting import build_report_payload, write_pdf_report
from .storage import FileStorage, StorageError

logger = logging.getLogger("twin_core.run_service")


def _log_event(event: str, **fields: str | int | float | bool | None) -> None:
    logger.info(json.dumps({"event": event, **fields}, sort_keys=True))


class RunService:
    def __init__(self, storage: FileStorage) -> None:
        self.storage = storage
        self._lock = Lock()

    def create_scenario(self, scenario: ScenarioDefinition) -> ScenarioDefinition:
        self.storage.save_scenario(scenario)
        return scenario

    def get_scenario(self, scenario_id: str) -> ScenarioDefinition:
        return self.storage.get_scenario(scenario_id)

    def list_scenarios(self) -> list[ScenarioDefinition]:
        return self.storage.list_scenarios()

    def create_model_pack(self, model_pack: ModelPack) -> ModelPack:
        self.storage.save_model_pack(model_pack)
        return model_pack

    def get_model_pack(self, model_pack_id: str) -> ModelPack:
        return self.storage.get_model_pack(model_pack_id)

    def list_model_packs(self) -> list[ModelPack]:
        return self.storage.list_model_packs()

    def queue_run(self, request: RunRequest) -> RunStatus:
        # Validate references before creating the run.
        self.storage.get_scenario(request.scenario_id)
        self.storage.get_model_pack(request.model_pack_id)

        run_id = uuid4().hex
        status = RunStatus(
            run_id=run_id,
            state=RunState.queued,
            progress=0,
            scenario_id=request.scenario_id,
            model_pack_id=request.model_pack_id,
            seed=request.seed,
            realtime_mode=request.realtime_mode,
        )
        record = RunRecord(status=status, request=request)
        self.storage.save_run_record(record)
        _log_event(
            "run_queued",
            run_id=run_id,
            scenario_id=request.scenario_id,
            model_pack_id=request.model_pack_id,
            seed=request.seed,
            realtime_mode=request.realtime_mode,
        )
        return status

    def execute_run(self, run_id: str) -> None:
        with self._lock:
            record = self.storage.get_run_record(run_id)
            record.status.state = RunState.running
            record.status.progress = 5
            record.status.start_ts = datetime.now(timezone.utc)
            self.storage.save_run_record(record)
            _log_event(
                "run_started",
                run_id=run_id,
                scenario_id=record.status.scenario_id,
                model_pack_id=record.status.model_pack_id,
                state=record.status.state.value,
            )

        try:
            scenario = self.storage.get_scenario(record.request.scenario_id)
            model_pack = self.storage.get_model_pack(record.request.model_pack_id)
            adapters = build_adapters(record.request.adapters)

            result = run_simulation(
                run_id=run_id,
                scenario=scenario,
                model_pack=model_pack,
                seed=record.request.seed,
                realtime_mode=record.request.realtime_mode,
                adapters=adapters,
                run_assertions=record.request.assertions,
            )

            telemetry_path = self.storage.save_telemetry(run_id, result.telemetry)

            with self._lock:
                record = self.storage.get_run_record(run_id)
                record.status.progress = 85
                self.storage.save_run_record(record)

            with self._lock:
                record = self.storage.get_run_record(run_id)
                record.status.pass_fail = result.pass_fail
                record.summary = result.summary
                record.assertion_results = result.assertion_results

                payload = build_report_payload(record, result.summary, result.assertion_results)
                report_json_path = self.storage.save_run_report(run_id, payload)
                pdf_path = self.storage.run_dir(run_id) / "report.pdf"
                write_pdf_report(pdf_path, payload)

                record.status.artifacts = [
                    str(telemetry_path),
                    str(report_json_path),
                    str(pdf_path),
                ]
                record.status.state = RunState.completed
                record.status.progress = 100
                record.status.end_ts = datetime.now(timezone.utc)
                self.storage.save_run_record(record)
                _log_event(
                    "run_completed",
                    run_id=run_id,
                    state=record.status.state.value,
                    pass_fail=record.status.pass_fail,
                    progress=record.status.progress,
                )

        except Exception as exc:
            with self._lock:
                failed = self.storage.get_run_record(run_id)
                failed.status.state = RunState.failed
                failed.status.progress = 100
                failed.status.error = str(exc)
                failed.status.end_ts = datetime.now(timezone.utc)
                self.storage.save_run_record(failed)
                _log_event(
                    "run_failed",
                    run_id=run_id,
                    state=failed.status.state.value,
                    error=failed.status.error,
                    progress=failed.status.progress,
                )
            raise

    def get_run_status(self, run_id: str) -> RunStatus:
        return self.storage.get_run_record(run_id).status

    def get_run_record(self, run_id: str) -> RunRecord:
        return self.storage.get_run_record(run_id)

    def list_runs(self) -> list[RunStatus]:
        return [record.status for record in self.storage.list_runs()]

    def get_run_telemetry_path(self, run_id: str) -> Path:
        path = self.storage.telemetry_path(run_id)
        if not path.exists():
            raise StorageError(f"Telemetry for run '{run_id}' not found")
        return path
