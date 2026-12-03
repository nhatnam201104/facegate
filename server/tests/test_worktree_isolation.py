from __future__ import annotations

from pathlib import Path

from server.config import load_config
from server.store.db import DB


def test_env_overrides_isolate_port_host_data_dir_and_camera(monkeypatch, tmp_path: Path):
    isolated_dir = tmp_path / "wt-alpha-data"
    monkeypatch.setenv("FACEGATE_HOST", "127.0.0.2")
    monkeypatch.setenv("FACEGATE_PORT", "18091")
    monkeypatch.setenv("FACEGATE_DATA_DIR", str(isolated_dir))
    monkeypatch.setenv("FACEGATE_DATABASE_URL", "")
    monkeypatch.setenv("FACEGATE_CAMERA_SOURCE", str(tmp_path / "sample.mp4"))

    cfg = load_config()

    assert cfg["server"]["host"] == "127.0.0.2"
    assert cfg["server"]["port"] == 18091
    assert cfg["_paths"]["data"] == isolated_dir
    assert cfg["_paths"]["db"] == isolated_dir / "facegate.db"
    assert cfg["camera"]["source"] == str(tmp_path / "sample.mp4")
    assert (isolated_dir / "snapshots").is_dir()


def test_env_camera_source_parses_numeric_device_index(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("FACEGATE_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("FACEGATE_CAMERA_SOURCE", "2")

    cfg = load_config()
    assert cfg["camera"]["source"] == 2


def test_invalid_port_env_falls_back_to_config_port(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("FACEGATE_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("FACEGATE_PORT", "not-a-port")

    cfg = load_config()
    assert cfg["server"]["port"] == 8090

    monkeypatch.setenv("FACEGATE_PORT", "99999")
    cfg_high = load_config()
    assert cfg_high["server"]["port"] == 8090


def test_two_worktrees_use_independent_sqlite_databases(monkeypatch, tmp_path: Path):
    dir_a = tmp_path / "wt-a"
    dir_b = tmp_path / "wt-b"

    monkeypatch.setenv("FACEGATE_DATA_DIR", str(dir_a))
    cfg_a = load_config()
    db_a = DB(cfg_a["_paths"]["db"])
    db_a.create_employee("NV001", "Alice")

    monkeypatch.setenv("FACEGATE_DATA_DIR", str(dir_b))
    cfg_b = load_config()
    db_b = DB(cfg_b["_paths"]["db"])

    assert len(db_a.list_employees("sface2021dec")) == 1
    assert len(db_b.list_employees("sface2021dec")) == 0
