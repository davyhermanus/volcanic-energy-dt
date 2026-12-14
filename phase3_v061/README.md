# v0.6.1 — Human Review API checkpoint

2026-12-14. Incremental source snapshot on top of v0.6.0 (Zenodo DOI 10.5281/zenodo.25167469). Not a standalone runnable distribution or a new Zenodo publication.

## Contents and verification
The five Python files are byte-identical copies from the F6C.02 and F6C.03 packages used on Windows. The evaluation JSON is a manually transcribed summary of reported CMD output, not raw logs. No private runtime DB, media, model weights, TLS files or credentials are included. Run `python phase3_v061/verify_checkpoint.py` from the repository root. To compare against the running Windows installation, append `--live D:/VolcanicEnergy-DT/software`.

For isolated migration and review unit tests (Python with FastAPI, Pydantic and httpx installed): `cd phase3_v061/software` then `python -m unittest test_f6c_prepare test_f6c_review -v`. The full backend additionally requires the existing v0.6.0 project, AI dependencies and verified replay inputs. Do not replace the running installation from this checkpoint.

## Findings
Windows: six review tests and 81 regression executions passed, including repeats. Twelve actual-runtime checks passed on one evidence record; original 26 evidence rows and replay file hashes were unchanged. Three review events persisted after process restart. Container recheck: seven isolated tests passed, with unclosed SQLite connection ResourceWarnings observed.

## Boundaries
Review is a synthetic demonstration only. Append-only application ledger is not tamper-proof against privileged DB administrators. Separate shared reviewer token does not establish individual identity. General API token must be configured for network operation. Revoke before changing an accepted association; supply latest event ID on subsequent decisions. Physical verification and flight authority remain false. UI ID mapping, desktop and responsive review interface, overlay, Copilot awareness, post-restart HTTPS checks, credential rotation and end-to-end validation remain pending. No independent field validation or physical smartphone test is claimed.

## Publication
Retain existing v0.6.0 tag and Zenodo DOI. This checkpoint is additive; leave root citation metadata unchanged until the integrated archival release. Existing repository licensing applies to original project source; no new third-party media are distributed.
