F5C_09 Semantic Hybrid Copilot v0.3.5.0 — development checkpoint
Base: Phase III checkpoint 8290572, v0.3.4.8 source files. Stop both services before installing.
Extract into D:\VolcanicEnergy-DT, run from project root: python F5C_v0350_patch\install_patch.py
Then cd software and run python -m unittest test_f5c_v0350.TestSemantic test_hybrid.TestHybrid -v
Older v0348 endpoint tests target the retired interface; keep them for baseline reproduction, not current endpoint validation.
Restart backend and Streamlit. Verify http://127.0.0.1:8000/health shows copilot_version 0.3.5.0.
Scope guards take precedence over explicit modes; explicit selections otherwise bypass LLM. Auto uses one LLM request for an allowlisted label, except guarded requests. No evidence is sent to classifier. Facts and answer are deterministic. Invalid output or unavailable LLM uses conservative rule fallback, unknown if ambiguous. This is not a general semantic safety guarantee.
Log: software_runtime/copilot_evaluation_v0350.jsonl. Preserve v0348 log. Route origin distinguishes semantic_llm, scope_guard, explicit_mode and deterministic_fallback. Acceptance denominator is attempted semantic requests, not all requests. Total latency includes evidence retrieval; route_ms includes classifier/guard. No raw questions persisted in log. Download response report to retain complete answers. Unit tests use fixtures/mock LLM, no actual live inference evaluated here.
Rollback: stop services, copy server.py, hybrid.py, command_centre.py from installer backup back to software; remove semantic_router.py and test_f5c_v0350.py only. Old logs and database are untouched. Existing software/SHA256SUMS.txt may refer to older files; do not interpret it as a new release manifest. Patch has its own manifest.
