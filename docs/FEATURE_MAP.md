# Feature Map — facegate

Bản đồ tra cứu nhanh để agent (`Cơm Gà`, `Cơm Sườn`, worker) biết **tính năng nằm ở đâu**, **route API / UI** và **lệnh kiểm chứng thật** tương ứng.

## 1. Lệnh kiểm chứng chuẩn

| Tầng | Lệnh chạy | Ghi chú |
| :--- | :--- | :--- |
| Static lint (Python) | `.venv/bin/ruff check server/` | Cổng lỗi nghiêm trọng trong `pyproject.toml` |
| Static syntax (`webapp/`) | `for f in webapp/*.js; do node --check "$f"; done` | Chặn lỗi cú pháp JS thuần trên dashboard |
| Kiểm tra giấy phép & SHA-256 model | `.venv/bin/python server/scripts/download_models.py --verify-only && .venv/bin/python server/scripts/license_gate.py` | Xác minh SHA-256, `manifest.json` và chặn file phi thương mại |
| Unit & integration tests | `.venv/bin/pytest -q` | 25 file test trong `server/tests/` |
| Headless smoke (không cần webcam) | `.venv/bin/python server/scripts/smoke_headless.py` | Tạo video MP4 giả + `FACEGATE_DATA_DIR` tạm → gọi API/dashboard → tự dọn |

## 2. Bản đồ tính năng theo phân hệ

| Tính năng | Route API (`server/main.py`, `server/api/*.py`) | Frontend (`webapp/`) | Test hiện có (`server/tests/`) |
| :--- | :--- | :--- | :--- |
| Dashboard, Health & Stream | `GET /`, `/files/{path}`, `/video.mjpg`, `/video_raw.mjpg`, `WS /ws`, `GET /api/health`, `/api/status`, `/api/metrics` | `index.html`, `app.js`, `whep_canvas.js`, `style.css` | `test_api_v4_integration.py`, `smoke_headless.py` |
| Auth & Camera Source / Motion Zone | `POST /api/auth/login`, `GET/POST /api/source`, `GET/POST/DELETE /api/motion-zone`, `POST /api/camera/chime` | `app.js`, `zone.js` | `test_camera.py`, `test_audio_prompt.py` |
| Face Detection, Pose, Liveness & Tracking | *(pipeline nền trong `server/vision/`)* | Overlay trên `app.js` | `test_accuracy_v4_1.py`, `test_detection_consistency.py`, `test_face_detection_*.py`, `test_pose_pnp.py`, `test_crossing_quarantine.py`, `test_decision_llr.py`, `test_ipc_fault_isolation.py` |
| License Gate & Model Manifest | `license_preflight()` khi khởi động | — | `test_license_gate.py` |
| Enrollment & Employees | `POST /api/enroll`, `/api/enroll/guided/{start,status,cancel}`, `GET/POST/DELETE /api/employees*` | `app.js`, `guided_wasm.js` | `test_guided.py`, `test_migrate_gallery.py` |
| Attendance Ledger, Appearances & Audit | `GET /api/attendance*`, `POST /api/attendance/{revoke,manual,audit-resolve/*}`, `/api/people`, `/api/appearances*`, `/api/events*` | `attendance.js`, `history.js` | `test_ledger_and_hold.py`, `test_foundation_v4.py`, `test_code_review_fixes.py`, `test_media_plane_clips.py` |
| Phase 2A — SKU Scanner & ERPNext Sync | `GET/POST /api/mode`, `/api/sku/items*`, `/api/sku/scan-code`, `/api/sku/events*`, `/api/sku/summary`, `/api/sku/config`, `/api/sku/erp/*` | `sku.js` | `test_sku_scanner.py`, `test_phase2_sku_erp_zones.py` |
| Phase 2A — Zone Presence Monitoring | `GET/POST/DELETE /api/zones*`, `/api/zones/{sessions,summary,sessions.csv}` | `zones.js` | `test_phase2_sku_erp_zones.py` |

## 3. Cô lập môi trường cho từng worktree

Khi nhiều worker chạy song song trên cùng máy:

```bash
export FACEGATE_HOST=127.0.0.1
export FACEGATE_PORT=18091                 # mỗi worktree 1 port khác 8090
export FACEGATE_DATA_DIR=/tmp/fg-wt-1      # thư mục data & SQLite riêng
export FACEGATE_CAMERA_SOURCE=/path/to.mp4 # nguồn video test thay vì /dev/video0
export NO_BROWSER=1
./run.sh
```
