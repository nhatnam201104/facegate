# AGENTS.md

## Repository Structure

- `server/` — Python FastAPI backend & AI face-attendance pipeline (structured like `msoftware-msw-chat-mm-server/server/`):
  - `api/` — HTTP/WebSocket route handlers & shared runtime state (`records.py`, `state.py`)
  - `vision/` — detection/embedding engines, face quality, IoU tracking, pipeline, camera, liveness, clips, overlay drawing
  - `enrollment/` — RAM embedding gallery, guided 5-angle camera enrollment, video enrollment
  - `attendance/` — shift/late calculation and HRM outbox adapters (`MockHRM`, `ERPNextHRM`)
  - `store/` — SQLite persistence & migrations (`db.py`)
  - `models/` — ONNX weights and 3DDFA coefficient binaries
  - `scripts/` — Model download (`download_models.py`) and backend benchmark (`benchmark.py`)
  - `tests/` — Unit tests (`pytest`)
- `webapp/` — Pure HTML/CSS/JS frontend dashboard served at `/` and `/static`
- `docs/FEATURE_MAP.md` — Bản đồ route API, UI và lệnh kiểm chứng theo từng phân hệ

## Local Verification & Worktree Isolation

Chạy đủ các cổng kiểm chứng trước khi mở PR (khớp `.github/workflows/ci.yml`):

```bash
.venv/bin/ruff check server/
for f in webapp/*.js; do node --check "$f"; done
.venv/bin/python server/scripts/download_models.py --verify-only
.venv/bin/python server/scripts/license_gate.py
.venv/bin/pytest -q
.venv/bin/python server/scripts/smoke_headless.py
```

Khi nhiều worker chạy song song trên nhiều `git worktree`, **tuyệt đối không dùng chung port `8090` hay thư mục `data/`**: đặt `FACEGATE_PORT`, `FACEGATE_DATA_DIR`, `FACEGATE_CAMERA_SOURCE` (video test thay cho webcam thật) và `NO_BROWSER=1`.

## Irreversible Surfaces (Bắt buộc chủ sở hữu duyệt trước)

- `server/models/manifest.json`, `server/vision/license_guard.py` và danh sách backend bị gỡ vì giấy phép phi thương mại.
- Lược đồ immutable ledger / migration trong `server/store/db.py` (đặc biệt chế độ PostgreSQL production).
- Thông tin kết nối thật của ERPNext / camera Tapo (`TAPO_PASSWORD`, `api_key`, `api_secret`).

## Pull Requests

When creating a pull request, follow `.github/PULL_REQUEST_TEMPLATE.md`:

- Remove all `<!-- -->` comments.
- Omit sections that are not applicable (`Ticket Link`, `Screenshots`) — do not write `N/A`, just remove the header.
- The `#### Release Note` header and its `release-note` fenced code block **must always be present**. Write `NONE` if the change has no API, config, schema, UI, or breaking changes.
- Store the generated PR description in `.agent/pr-description.md` (gitignored).
