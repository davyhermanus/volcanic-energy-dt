# v0.7.0 — Integrated human-supervised evidence association

Release candidate snapshot for IEEE Access resubmission. Runtime integration version remains `0.7.0-rc1` to preserve exact tested bytes. Proposed Git tag: `v0.7.0`. Previous archived DOI: https://doi.org/10.5281/zenodo.25167469 (v0.6.0, not this release).

## Contents and verification
The `software/` snapshot preserves the uploaded Windows source byte-for-byte except an identical duplicate test filename. Four hash-verified F3 evidence files are restored from the v0.6.0 checkpoint. `evaluation/` records observed Windows results and the actual Linux rerun. Run `python phase3_v070/verify_checkpoint.py --live D:/VolcanicEnergy-DT/software` from the Git repository before committing. The live comparison includes the four research files; if any mismatch occurs, stop and investigate.

## Tests without models or private database
From `phase3_v070/software`, install compatible test dependencies in an isolated environment (see `evaluation/source_audit.json` for versions used in Linux), then run:

```cmd
python -m unittest test_f6c_integrated test_f6c_prepare test_f6c_review test_f6a_regression_v0364 test_f6a_v0361 test_f6a_v0362 test_f6a_v0363 test_f6a_v0364 -v
```

The selected suite uses temporary fixtures and mocked paths; 100 executions include repeated cases. Older tests are retained for history, not all are claimed compatible with the latest release.

## Full runtime prerequisites
This is a source-and-evidence snapshot, not a standalone install. Use the existing project layout and validated environment, including the original F4 SQLite file and report under `results/F4_01_digital_twin/`, the model checkpoints at paths in `ai_engine.py`, the DINOv2 source, and LM Studio with the configured local model. F4 generation notebook is in the preceding `phase3_v060/notebooks/` folder; regeneration must be checked against its report, and byte identity is not guaranteed across environments. No weights, private evidence database, media, TLS private keys or real tokens included. The original F4 report is included as reference only. The four F3 files must be located under active `software/research/`. The old software README and launcher are retained as historical source, not current release instructions.

## Windows startup
From project root with `.venv_gpu` active, use the SAME CMD for both services. Set distinct `ENERGY_TOKEN` and `ENERGY_REVIEW_TOKEN` privately; do not commit or log them. Set `ENERGY_DEVICE=cpu`. Start Uvicorn with `--app-dir software --host 127.0.0.1 --port 8000` and Streamlit with `--server.address 127.0.0.1 --server.port 8501`. Use Caddy HTTPS for private LAN access only, trusted certificate and proxy configuration. Do not expose the service publicly. Without token the original backend permits local-only ordinary API access and disables review operations. Check token presence before starting. Rotate previously exposed credentials; verify 401/401/200 and review access control.

## Scope
The overlay is independent of immutable simulation replay. Manual refresh synchronizes desktop and web. Responsive web was evaluated in a PC browser, not physical mobile hardware. Human review is synthetic demonstration only. No flight authorization or physical verification. See validation summary for limitations and pre-release gates.

## Publication
Retain repository's existing AGPL-3.0-only code license and applicable third-party notices; confirm rights for all existing repository contents before archiving. New DOI must be minted by Zenodo and recorded only after publication.
