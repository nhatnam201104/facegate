"""Headless smoke check cho FaceGate (khong can webcam vat ly, tu co lap data_dir + video MP4 gia).

    .venv/bin/python server/scripts/smoke_headless.py
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))


def _write_synthetic_mp4(dst: Path, frames: int = 30, fps: float = 15.0, size: tuple[int, int] = (320, 240)) -> None:
    w, h = size
    writer = cv2.VideoWriter(str(dst), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    if not writer.isOpened():
        raise RuntimeError(f"Khong tao duoc video test tai {dst}")
    try:
        for i in range(frames):
            frame = np.full((h, w, 3), 128, dtype=np.uint8)
            x = (i * 8) % (w - 60)
            cv2.rectangle(frame, (x, 60), (x + 60, 180), (60, 180, 90), -1)
            writer.write(frame)
    finally:
        writer.release()


def _wait_for_health(client: TestClient, timeout_sec: float = 8.0) -> tuple[int, dict]:
    deadline = time.monotonic() + timeout_sec
    last_code, last_body = 0, {}
    while time.monotonic() < deadline:
        resp = client.get("/api/health")
        last_code = resp.status_code
        last_body = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
        if last_code == 200 and last_body.get("camera_stream1") and last_body.get("perception_worker_alive"):
            return last_code, last_body
        time.sleep(0.2)
    return last_code, last_body


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="facegate-smoke-") as tmp:
        tmp_path = Path(tmp)
        video_path = tmp_path / "synthetic.mp4"
        data_dir = tmp_path / "data"
        _write_synthetic_mp4(video_path)

        os.environ["FACEGATE_DATA_DIR"] = str(data_dir)
        os.environ["FACEGATE_DATABASE_URL"] = ""
        os.environ["FACEGATE_CAMERA_SOURCE"] = str(video_path)
        os.environ["FACEGATE_ISOLATED_WORKER"] = "0"

        import server.main as main_mod

        failures: list[str] = []
        checks: list[tuple[str, bool, str]] = []

        def record(name: str, ok: bool, detail: str) -> None:
            checks.append((name, ok, detail))
            if not ok:
                failures.append(f"{name}: {detail}")

        with TestClient(main_mod.app) as client:
            h_code, h_body = _wait_for_health(client)
            h_ok = (
                h_code == 200
                and bool(h_body.get("camera_stream1"))
                and bool(h_body.get("perception_worker_alive"))
                and bool(h_body.get("ffmpeg_ingest_alive"))
                and (bool(h_body.get("ok")) or bool(h_body.get("disk_low")))
            )
            record("GET /api/health", h_ok, f"status={h_code} body={h_body}")

            r_home = client.get("/")
            record(
                "GET /",
                r_home.status_code == 200 and "<html" in r_home.text.lower() and "app.js" in r_home.text,
                f"status={r_home.status_code} bytes={len(r_home.content)}",
            )

            r_js = client.get("/static/app.js")
            record(
                "GET /static/app.js",
                r_js.status_code == 200 and len(r_js.content) > 100,
                f"status={r_js.status_code} bytes={len(r_js.content)}",
            )

            r_st = client.get("/api/status")
            st = r_st.json() if r_st.status_code == 200 else {}
            record(
                "GET /api/status",
                r_st.status_code == 200 and st.get("license_ok") is True and st.get("backend") == "opencv",
                f"status={r_st.status_code} backend={st.get('backend')} license_ok={st.get('license_ok')}",
            )

            for path in ("/api/mode", "/api/employees", "/api/zones", "/api/sku/summary", "/api/metrics"):
                resp = client.get(path)
                record(f"GET {path}", resp.status_code == 200, f"status={resp.status_code}")

        for name, ok, detail in checks:
            tag = "PASS" if ok else "FAIL"
            print(f"[{tag}] {name:<22} {detail}")

        if failures:
            print(f"\nHEADLESS SMOKE: FAIL ({len(failures)}/{len(checks)})")
            return 1
        print(f"\nHEADLESS SMOKE: PASS ({len(checks)}/{len(checks)})")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
