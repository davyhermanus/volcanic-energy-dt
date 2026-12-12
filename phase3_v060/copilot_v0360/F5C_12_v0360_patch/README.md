# F5C_12 — Copilot v0.3.6.0 candidate patch
Baseline: GitHub e81a3910d4933387db850dbeac55d6934d849765; Copilot v0.3.5.0.

Stop Streamlit and FastAPI. Leave LM Studio loaded. Extract ZIP into D:\VolcanicEnergy-DT, then run from that root with .venv_gpu active:

    python F5C_12_v0360_patch\install_patch.py
    cd software
    python -m unittest test_f5c_v0360 -v

Installer verifies four baseline files and package hashes, backs up four files, replaces only server.py and command_centre.py and adds three files. It does not edit databases, models, replay inputs or historical evaluation logs. If a checksum differs, stop; do not bypass verification. Start the existing application as usual after tests pass. Verify /health reports copilot_version 0.3.6.0. Evidence mode Auto. New log: software_runtime/copilot_evaluation_v0360.jsonl.

The LLM proposes one to four allowlisted read-only operations. The backend retrieves the union of evidence categories in one snapshot call, computes values, and builds operation-specific deterministic text before displaying evidence tables. No arbitrary code or model-supplied facts are executed. Scope guard and fallback are rule based; valid plan syntax does not ensure semantic correctness. Explicit evidence modes remain available. Output always requires human review and never authorizes flights.

Limitations: operations have fixed, bounded metric groups rather than arbitrary SQL, arbitrary numerical reasoning, or unrestricted question-specific generation. Priority calculations describe actual supplied pending rows; hypothetical inputs beyond those rows are not supported. Analytics defaults to the reference 8-UAV/60-minute experiment when no numeric configuration is specified; actual displayed experiment configuration is labelled. Natural language numeric parameter interpretation is limited. No physical UAV control, field validation, or mobile changes. Tests use mocked model responses and a synthetic test fixture from the preceding baseline. Live LM Studio and the local SQLite database must be verified separately; no claim of improved task success is made yet.

Rollback: stop services. Restore server.py and command_centre.py from the exact backup directory printed by the installer. Remove only the three added files (query_planner.py, response_builder.py, test_f5c_v0360.py). Preserve all evaluation logs and evidence. Historical GitHub and Zenodo remain unchanged.
