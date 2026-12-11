Energy SA Copilot v0.3.4.6 — constrained hybrid candidate
Stop FastAPI and Streamlit; back up server.py and command_centre.py.
Extract all Python files to D:\VolcanicEnergy-DT\software.
Keep knowledge.py, ai_engine.py, mobile_web, databases and runtime intact.
Optional unit test: python -m unittest -v test_hybrid (from software directory).
Start existing launcher or use python -m uvicorn server:app --host 127.0.0.1 --port 8000 from software; start Streamlit from root.
Model unchanged; temperature 0.1; max_tokens reduced to 128. Timeout unchanged.
Python produces numeric tables, notes and risk formula checks. LLM chooses ordering of approved statements only; invalid choices fall back to canonical ordering. This is constrained template interpretation, not unrestricted generative reasoning. Raw model output and selection acceptance are recorded separately. Upstream connection/timeout errors still use existing HTTP error behavior. Numeric tables are based on simulation evidence, not field validation. No authorization.
Local tests: syntax, eight unit tests using fixture, archived F3_04 replay. Live database, FastAPI/Streamlit and LM Studio not tested here. Existing mobile client not modified.
