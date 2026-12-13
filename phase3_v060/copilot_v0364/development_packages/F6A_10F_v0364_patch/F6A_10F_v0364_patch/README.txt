F6A.10F v0.3.6.4 — limited answer completeness and safety closure.
Baseline: v0.3.6.3. Stop FastAPI and Streamlit before installation. Keep LM Studio available for evaluation. Installer checks changed-file baseline SHA256 and backs up before replacing. No database changes.
From project root: python F6A_10F_v0364_patch\install_patch.py .
From software: python -m unittest test_f6a_regression_v0364 test_f6a_v0361 test_f6a_v0362 test_f6a_v0363 test_f6a_v0364 -v
Local: 81 executions (60 unique; 8 repeated TestHybrid and 13 repeated imported Fixture tests). Synthetic fixtures and mocked planner, no live LM Studio. Actual Windows acceptance pending.
Copy F6A_10F_E5_retest and F6A_10F_regression to project root. E5 retest is development only. Regression runner supports historical --snapshot and updated default condition. Preserve original E5 31/40. No new-question validation supplied. Do not publish private_runtime.
