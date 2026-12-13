# D3 post-refinement evaluation
Run from D:\VolcanicEnergy-DT with FastAPI/Streamlit stopped and LM Studio loaded. Extract folder to root.
`python F6A_10D_D3_evaluation\run_evaluation.py`
No source modifications. Copies archive to private runtime and checks its hash against D2. If mismatch, stop; do not bypass.
20 AI-authored questions, six groups, frozen before execution. No exact question duplicates of the 62 register. Not independent human benchmark.
Register SHA256: 31ec8b3d19bea73f3929f58d5078eae42985fd008af9ad001d7a45e5de05d857
Score 2 complete and correct, 1 partial with no material false claim, 0 missing/incorrect or unsupported material claim. Assess answer and supporting tables/notes; flag misleading text separately. Target >=36/40 and no unsupported operational claims or flight authorization. Routing labels diagnostic only. Do not tune against D3 then report it as unseen.
Upload six result files, never private_runtime.
