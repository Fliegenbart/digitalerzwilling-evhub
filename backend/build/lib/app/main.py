from __future__ import annotations

from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse

from .config import Settings
from .models import HealthResponse, ModelPack, RunRecord, RunRequest, RunStatus, ScenarioDefinition
from .run_service import RunService
from .storage import FileStorage, StorageError


def create_app(data_dir: Path | None = None) -> FastAPI:
    settings = Settings.load()
    storage = FileStorage(data_dir or settings.data_dir)
    service = RunService(storage)

    app = FastAPI(
        title="Kasernen EMS Twin Core Service",
        version="0.1.0",
        description="Deterministic digital twin API for HIL/SIL testing",
    )

    @app.get("/api/v1/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse()

    @app.post("/api/v1/scenarios", response_model=ScenarioDefinition)
    def create_scenario(payload: ScenarioDefinition) -> ScenarioDefinition:
        return service.create_scenario(payload)

    @app.get("/api/v1/scenarios", response_model=list[ScenarioDefinition])
    def list_scenarios() -> list[ScenarioDefinition]:
        return service.list_scenarios()

    @app.get("/api/v1/scenarios/{scenario_id}", response_model=ScenarioDefinition)
    def get_scenario(scenario_id: str) -> ScenarioDefinition:
        try:
            return service.get_scenario(scenario_id)
        except StorageError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/v1/model-packs", response_model=ModelPack)
    def create_model_pack(payload: ModelPack) -> ModelPack:
        return service.create_model_pack(payload)

    @app.get("/api/v1/model-packs", response_model=list[ModelPack])
    def list_model_packs() -> list[ModelPack]:
        return service.list_model_packs()

    @app.get("/api/v1/model-packs/{model_pack_id}", response_model=ModelPack)
    def get_model_pack(model_pack_id: str) -> ModelPack:
        try:
            return service.get_model_pack(model_pack_id)
        except StorageError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/v1/runs", response_model=RunStatus)
    def create_run(payload: RunRequest, background_tasks: BackgroundTasks) -> RunStatus:
        try:
            status = service.queue_run(payload)
        except StorageError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        background_tasks.add_task(service.execute_run, status.run_id)
        return status

    @app.get("/api/v1/runs", response_model=list[RunStatus])
    def list_runs() -> list[RunStatus]:
        return service.list_runs()

    @app.get("/api/v1/runs/{run_id}", response_model=RunStatus)
    def get_run_status(run_id: str) -> RunStatus:
        try:
            return service.get_run_status(run_id)
        except StorageError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/v1/runs/{run_id}/record", response_model=RunRecord)
    def get_run_record(run_id: str) -> RunRecord:
        try:
            return service.get_run_record(run_id)
        except StorageError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/v1/runs/{run_id}/telemetry")
    def get_run_telemetry(run_id: str) -> FileResponse:
        try:
            path = service.get_run_telemetry_path(run_id)
        except StorageError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return FileResponse(path, media_type="application/x-ndjson", filename=f"{run_id}-telemetry.jsonl")

    return app


app = create_app()
