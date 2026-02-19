from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .models import AssertionResult, RunRecord, RunSummary


def build_report_payload(
    run_record: RunRecord,
    summary: RunSummary,
    assertion_results: list[AssertionResult],
) -> dict[str, Any]:
    return {
        "run_id": run_record.status.run_id,
        "scenario_id": run_record.status.scenario_id,
        "model_pack_id": run_record.status.model_pack_id,
        "seed": run_record.status.seed,
        "realtime_mode": run_record.status.realtime_mode,
        "pass_fail": run_record.status.pass_fail,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": summary.model_dump(mode="json"),
        "assertions": [a.model_dump(mode="json") for a in assertion_results],
    }


def write_pdf_report(pdf_path: Path, payload: dict[str, Any]) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    width, height = A4

    y = height - 40
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, y, "Kasernen EMS Digital Twin Report")

    c.setFont("Helvetica", 10)
    y -= 24
    c.drawString(40, y, f"Run ID: {payload['run_id']}")
    y -= 14
    c.drawString(40, y, f"Scenario: {payload['scenario_id']} | Model Pack: {payload['model_pack_id']}")
    y -= 14
    c.drawString(40, y, f"Seed: {payload['seed']} | Mode: {payload['realtime_mode']}")
    y -= 14
    c.drawString(40, y, f"Pass/Fail: {'PASS' if payload['pass_fail'] else 'FAIL'}")
    y -= 20

    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, y, "Summary")
    y -= 16
    c.setFont("Helvetica", 10)
    for key, value in payload["summary"].items():
        c.drawString(50, y, f"{key}: {value}")
        y -= 13
        if y < 80:
            c.showPage()
            y = height - 40

    y -= 8
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, y, "Assertions")
    y -= 16
    c.setFont("Helvetica", 10)

    for assertion in payload["assertions"]:
        line = (
            f"[{ 'PASS' if assertion['passed'] else 'FAIL' }] "
            f"{assertion['name']} | {assertion['metric']} {assertion['op']} {assertion['threshold']} "
            f"(observed={assertion['observed']})"
        )
        c.drawString(50, y, line)
        y -= 13
        if y < 60:
            c.showPage()
            y = height - 40

    c.save()
