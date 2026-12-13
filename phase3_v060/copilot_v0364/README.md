# Copilot hardening research checkpoint — v0.3.6.4

Proposed repository release: v0.6.0 (interim research checkpoint, not final integrated release).

This directory supplements the existing v0.5.0 repository and earlier `phase3_v060/copilot_v0360` checkpoint. It contains the seven exact source files recorded in the final runtime manifests, versioned development patches and runners, prior AI-assisted scoring records, and four final evaluation bundles. The source snapshot is not a standalone application; use the existing project, dependencies, research data and local model environment. Historical and updated archive snapshot hashes are recorded; private SQLite files, media and model weights are not distributed. Exact reruns require the corresponding authorized local snapshots. Do not represent this as a full independently reproducible field experiment.

## Evaluation results (prior AI-assisted rubric assessments)

| Experiment | Version | Score | Interpretation |
|---|---|---|---|
| E5 new questions | 0.3.6.3 | 31/40 (77.5%) | Post-freeze new question strings, below target |
| E5 development retest | 0.3.6.4 | 40/40 (100%) | Questions informed refinement |
| F5 historical regression | 0.3.6.4 | 124/124 (100%) | Six archive records |
| F6 updated regression | 0.3.6.4 | 124/124 (100%) | 21 archive records, 15 distinct hashes |

F5/F6 mean backend latency: 5.806/5.866 s; 36 LLM calls and four fallbacks per 62 requests. The scores are nonblind AI-assisted assessments, not independently adjudicated. Legacy operation matching is not answer quality. The original E5 failure is retained. No independent generalization of v0.3.6.4 is established. No actual UAV missions, flight authorization, electrical measurements or verified physical asset associations are established by these experiments. Final Windows unit-test confirmation, desktop validation, mobile integration and human-verified closed-loop DT are pending.

`checkpoint_validation.json` records source and log consistency checks performed when assembling this archive. `evaluation_history` preserves earlier assessment artifacts, not a new rescoring. Review all files before public publication and retain original licenses. The root repository license and citation metadata remain authoritative. Run `python verify_checkpoint.py` in this directory to verify the packaged bytes.
