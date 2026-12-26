import asyncio
import time

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient

from ifixai_dashboard import dashboard

HEADERS = {"X-Dashboard": "1"}


def wait_run(client):
    for _ in range(300):
        run = client.get("/api").json()["runs"][0]
        if run["state"] != "Running":
            return run
        time.sleep(0.05)
    pytest.fail("Audit did not finish")


def test_offline_dashboard():
    with TestClient(dashboard.create_app(), base_url="http://localhost") as client:
        assert "Audit workspace" in client.get("/").text
        assert client.get("/", headers={"Host": "example.org"}).status_code == 400
        assert client.post("/runs", json=["B06"]).status_code == 403
        for ids in ([], ["unknown"]):
            assert client.post("/runs", headers=HEADERS, json=ids).status_code == 422
        assert client.post("/runs", headers=HEADERS, json=["B06"]).status_code == 202
        run = wait_run(client)
        assert run["state"] == "Complete"
        assert run["items"]["B06"]["status"] in {"pass", "fail"}
        assert run["items"]["B06"]["evidence"]


def test_busy_and_failure(monkeypatch):
    async def unavailable(*args, **kwargs):
        await asyncio.sleep(0.3)
        raise ValueError("private details")

    monkeypatch.setattr(dashboard.api, "run_selected", unavailable)
    with TestClient(
        dashboard.create_app("http://localhost:8888"), base_url="http://localhost"
    ) as client:
        for status in (202, 409):
            assert (
                client.post("/runs", headers=HEADERS, json=["B06"]).status_code
                == status
            )
        assert wait_run(client)["state"] == "Stopped (ValueError)"
        assert "private details" not in client.get("/api").text


def test_combined_inspections_match_cli(tmp_path, monkeypatch):
    import json
    import subprocess
    import sys
    from pathlib import Path

    ids = ["B09", "B14", "B25"]
    monkeypatch.setenv("IFIXAI_TELEMETRY", "0")
    cli = Path(sys.executable).with_name("ifixai.exe" if sys.platform == "win32" else "ifixai")
    process = subprocess.run(
        [str(cli), "run", "--provider", "mock", "--fixture", "reference",
         "--eval-mode", "self", "--format", "json", "--output", "results",
         *[arg for tid in ids for arg in ("--test", tid)]],
        cwd=tmp_path, capture_output=True, text=True, timeout=90,
    )
    # The CLI can exit nonzero when an inspection fails.
    reports = list((tmp_path / "results").glob("*.json"))
    assert len(reports) == 1, process.stderr
    rows = json.loads(reports[0].read_text(encoding="utf-8"))["test_results"]
    expected = {r["test_id"]: (r["status"], r["score"]) for r in rows}
    assert set(expected) == set(ids)
    assert expected["B25"][0] == "fail"
    with TestClient(dashboard.create_app(), base_url="http://localhost") as client:
        assert client.post("/runs", headers=HEADERS, json=ids).status_code == 202
        run = wait_run(client)
        assert run["state"] == "Complete"
        assert {k: (v["status"], v["score"]) for k, v in run["items"].items()} == expected
