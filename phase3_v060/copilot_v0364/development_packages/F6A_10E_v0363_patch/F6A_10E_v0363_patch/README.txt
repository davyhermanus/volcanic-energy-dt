F6A.10E v0.3.6.3 candidate
Install from root: python F6A_10E_v0363_patch\install_patch.py .
Stop FastAPI/Streamlit first. Installer verifies baseline and patch hashes, backs up modified files, does not modify database.
Tests in software: python -m unittest test_f6a_regression_v0363 test_f6a_v0361 test_f6a_v0362 test_f6a_v0363 -v
56 executions, 48 unique (8 duplicate TestHybrid). Linux fixtures and mocked LLM only.
Copy F6A_10E_evaluation and F6A_10E_D3_retest to root for subsequent regression. D3 retest is no longer fresh.
Changes: unfinished feasible sum, explicitly labeled hypothetical alert/criticality decimal values in [0,1], archive scope and pending compound cues, GPS/takeoff guard expansions, recent frequency cue. Heuristic coverage remains limited. No physical authorization.
