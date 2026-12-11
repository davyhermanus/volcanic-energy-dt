# Phase III development checkpoint — Copilot v0.3.4.8

Unreleased research snapshot; not a new Zenodo version or a standalone deployable package. Published Phase II remains v0.5.0, DOI 10.5281/zenodo.24988658. The application UI and API may show older version labels; the Copilot response and audit log identify v0.3.4.8.

## Contents
- `software/`: audited source snapshot, including mobile web prototype, tests and bundled synthetic/aggregate F3 evidence. Original legacy READMEs are historical, not installation instructions for this archive.
- `notebooks/`: F4 notebook; `results/`: F4 report only.
- `baselines/`: v0.3.4.7 server and hybrid files recovered from the distributed patch, matching the expected pre-update checksums; not a full runnable historical environment.
- `evaluation/`: sanitized log, exact question register, manual grades and computed metrics.
- `documentation/`: audit notes and unit test output.

## Reproduction
Use the existing research project root with the F2/F3 inputs, generated F4 replay database, model checkpoints and Python environment. The notebook expects `VE_ROOT`/`VE_RESULTS` or its original Windows path; see its five input checks. The server expects the `results/F4_01_digital_twin` directory and checks the exact replay DB hash on startup. Rebuilding SQLite on another environment may yield different bytes; do not bypass integrity checks. The software folder can be inspected and its fixture tests run from the checkpoint directly (`cd software`, `python -m unittest test_f5c_v0348 test_f5c_routing.TestRouting -v` with requests installed). For full reproduction, prepare the original project layout, run F4 with the matching source data, verify model checkpoint hashes and use local LM Studio. Existing `START_ENERGY_SA.cmd` targets the original Windows project layout, not this incomplete archive.

## Limitations
No live telemetry, flight authorization, measured field loss, or verified causal link between uploads and assets. F4 report describes a synthetic replay. Mobile code is present but PWA icons are missing from this audit upload; install/offline caching may fail. No real device acceptance test or live inference rerun was conducted during this audit. Raw runtime SQLite/media, model weights, credentials, original screenshots and large/private data are excluded. The two bundled F3 CSV hashes were checked against their reports. Review third-party licenses and derived-data rights before public push.
