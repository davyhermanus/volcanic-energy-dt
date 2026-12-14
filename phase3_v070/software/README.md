# ENERGY SA v0.3.4 — Integrated Situational Intelligence
Local integration candidate, not a deployed or safety-certified system.

## Windows installation
1. Stop both server windows with Ctrl+C. Keep LM Studio running.
2. From D:\VolcanicEnergy-DT, back up `software` using `xcopy software software_backup_v033 /E /I /H /Y` (use a fresh backup directory if that name exists).
3. Extract this ZIP into the project root, replace software files only. Do not delete software_runtime, results, runs, models or browser site data. No model weights or original database are included.
4. Activate `.venv_gpu`, install only the additional encoder with `python -m pip install imageio-ffmpeg`, then `python -m pip check`. Existing models and thresholds are unchanged. `altair` is expected as a Streamlit dependency.
5. `python software\verify.py`, then `software\START_ENERGY_SA.cmd`. Open http://127.0.0.1:8000 and http://127.0.0.1:8501; Ctrl+F5. If old version persists close/reopen tab; do not clear site data.

## New functionality
Desktop: eight sidebar workspaces (overview, twin map and provenance, visual inspection, risk, UAV timeline, performance analytics, Copilot, evidence archive). Shared server archive can reopen Mobile Web results. Simulation replay is always labeled synthetic. Risk rank is ordinal, ties sorted by ID. Monte Carlo metrics are conditional on fixed scenarios, random queue/ties only. F3_01 and F3_04 tables are bundled for local research use and checked against original reports. Do not publish private research records without reviewing redistribution permission.
Mobile: automatic result scrolling, class-coloured segment bars, neutral loss reference axis (raw values retained, no calibrated risk categories), user confirmation of input domain (NOT automatic OOD detection), saved-result reopening, original and annotated video controls, plain-text-safe structured Copilot display and downloadable context. Mobile Copilot uses fixed F4 60-minute replay regardless of offline comparison controls. Desktop Copilot uses sidebar clock, F3_04 comparison fixed at 8 UAV / 60 min. Context includes top five overall and feasible, research statistics and eight newest completed uploads. No operator notes or GPS sent to LLM. Model citations are requested, not independently verified; no hallucination guarantee. Uploaded images may be synthetic. No live telemetry or measured ash concentration. No flight authorization.
Tracking: first 120 consecutive frames only, session-local IDs, representative frame with most IDs plus last frame. Automatic H.264 via PATH ffmpeg or imageio-ffmpeg; if unavailable or conversion fails, mp4v fallback with download. Existing videos are not migrated. No continuous live inference or validated tracking accuracy.

## Research and data integrity
F4 database hash verified and opened read-only. Runtime evidence stored separately in software_runtime/field_evidence.sqlite and media/. No automatic risk update or verified association. Keep one backend worker. CPU default to avoid GTX 1050 VRAM contention. Local loopback only by default. Remote access requires explicit secure configuration, not yet acceptance-tested. Do not expose LM Studio or Streamlit to untrusted networks. No changes to browser IndexedDB name or schema; PWA static cache bumped to 034.

## Acceptance
- Verify 16 original checks PASS, and encoder available. Run `python software\test_api.py` and `python software\test_v034.py` if httpx installed (isolated temporary database, deliberately mocked inference failure and mock LLM response).
- Desktop overview: at 60 min 180 assets, 89 feasible, 91 deferred, 55 pending, 5 active, 29 completed. Open all eight workspaces, filter assets, check provenance, compare policies, inspect prior Mobile evidence.
- Repeat four visual AI tests with synthetic media, download JSON. New tracking output should be H.264 and play inline; check representative frame and IDs. Verify mobile at real smartphone dimensions. Test five Copilot questions and download report, compare with supplied evidence. Actual inference, Streamlit runtime, browser/PWA, LAN, camera, offline recovery, and scientific validation remain PC/device tests.
