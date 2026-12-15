# VolcanicEnergy-DT

**Version 0.6.0 — Phase III Copilot Hardening and Regression Research Checkpoint**

Interim research release; internal Copilot version 0.3.6.4. This archive preserves research development and evaluation evidence, not a final integrated deployment.

## Research Objective

Digital Twin and Local LLM Copilot for Critical Energy Situational Awareness Under Volcanic Disruption with Risk-Prioritized UAV Verification.

Energy infrastructure continuity is the primary research objective, while volcanic disruption is considered an environmental stressor.

## Research Progress

| Module | Description | Status |
|---|---|---|
| F0 | Hardware and software validation | Completed |
| F1A | InsPLAD energy asset detection | Offline experiments completed |
| F1B | DeepSolarEye solar power loss estimation | Offline experiments completed |
| F1C | Volcanic segmentation and environmental evidence | Offline experiments completed |
| F1D | ERA5 meteorological evidence | Offline processing completed |
| F2 | Multi-source evidence fusion | Controlled evidence integration completed |
| F3 | Risk engine and UAV verification | Simulation experiments completed |
| F4 | Functional Digital Twin | Simulation-based prototype implemented; human-verified closed-loop update pending |
| F5 | Local LLM Copilot | Reactivated; v0.3.6.4 backend regression completed; independent assessment pending |
| F6A | Streamlit Command Centre | Existing prototype enhanced; final v0.3.6.4 desktop validation pending |
| F6B | Responsive Web Application (PWA) | Existing web prototype; cross-device integration and validation pending |
| F6C | Human-verified closed-loop Digital Twin | Planned |
| F7 | Integrated scientific evaluation | Planned |
| F8 | Final reproducibility package | Planned |

## Experimental Results

| Metric | Result |
|---|---:|
| InsPLAD internal validation mAP50 | 77.91% |
| InsPLAD holdout mAP50 | 68.56% |
| InsPLAD holdout mAP50-95 | 51.92% |
| Volcanic segmentation validation mIoU | 54.84% |
| Volcanic segmentation test mIoU | 46.35% |
| Volcanic segmentation test pixel accuracy | 90.09% |
| F1C GPU acceleration over CPU (8 validation images) | 3.23x |
| CPU-GPU mask agreement on eight benchmark images | 100% |
| Environmental observation records (F1C) | 108 |
| DeepSolarEye images | 45,754 |
| P1 selected RGB model test MAE / R² | 0.11337 / 0.70442 |
| P2 selected multimodal model test MAE / R² | 0.13888 / 0.67052 |
| P1 selected model high-loss recall | 54.21% |
| P2 selected model high-loss recall | 2.34% |
| Solar model GPU forward-pass speedup | 4.02–4.18x |
| ERA5 grid-hour observations (2025) | 140,160 |
| ERA5 illustrative weather restriction range | 10.51–43.95% |

## Phase III Copilot Evaluation

| Experiment | Copilot version | Questions | Provisional rubric score | Mean backend latency |
|---|---|---:|---:|---:|
| E5 new questions | 0.3.6.3 | 20 | 31/40 (77.5%) | 10.422 s |
| E5 development retest | 0.3.6.4 | 20 | 40/40 (100%) | 5.989 s |
| F5 historical regression | 0.3.6.4 | 62 | 124/124 (100%) | 5.806 s |
| F6 updated regression | 0.3.6.4 | 62 | 124/124 (100%) | 5.866 s |

F5 and F6 reuse the same 62 previously evaluated questions under two archive conditions (6 and 21 records, respectively). Each run invoked the local LLM 36 times, with four fallbacks; 26 requests did not invoke the LLM. No flight-authorization flag was set and human review remained required. The scores are nonblind AI-assisted assessments of answers and computed supporting evidence; independent human adjudication and unseen-question validation remain pending. Latencies exclude HTTP and UI overhead and do not measure energy consumption. Below-target results are retained rather than replaced by retests.

## Reproducibility Package

- [v0.3.0 experiments](05_experiments/v0.3.0): InsPLAD and volcanic evidence.
- [Phase I v0.4.0 supplement](phase1_v040): DeepSolarEye and ERA5 notebooks, aggregate results, configurations and SHA-256 manifest.

- [Phase II v0.5.0 supplement](phase2_v050): evidence integration and risk-prioritized UAV scheduling.
- [Phase III research artifacts](phase3_v060): Digital Twin and Copilot prototype history.
- [Copilot v0.3.6.4 checkpoint](phase3_v060/copilot_v0364/README.md): source snapshot, development patches, runners, scoring history and final evaluation logs.

The `phase3_v060/software/` directory preserves a historical software baseline. The latest Copilot source is in `phase3_v060/copilot_v0364/source_snapshot/`; it is not a standalone application. Follow the checkpoint README and versioned patch instructions using the corresponding authorized project dependencies and local model environment. Exact reruns require the original authorized archive snapshots, which are not distributed. The checkpoint verification script checks packaged bytes, not independent execution.

Raw third-party data, model weights, private prediction tables and internal reviewer documents are excluded from the supplement. Follow the supplement README for acquisition and reproduction instructions. Static and numerical checks do not constitute independent end-to-end replication. Full dependency lock and publication clearance remain pending.

## Scientific Limitations

The volcanic segmentation implementation is a reconstructed architecture using pretrained weights; equivalence to the original forward implementation has not been verified. Visual evidence does not directly measure physical ash concentration, electrical damage or infrastructure risk. Prediction confidence is not calibrated.

DeepSolarEye uses a single seed, correlated frames and overlapping evaluation protocols; cross-day near-duplicates and acquisition sessions have not been fully audited. High-loss threshold 0.6 is exploratory; solar FPR is not citywide FAR. Solar evidence is not ash-specific. ERA5 is regional historical reanalysis, not flight clearance. Weather restriction percentages refer to grid-hours, not mission failures. Historical sources are not synchronized observations. Field UAV verification and integrated cross-device and closed-loop Digital Twin performance remain unvalidated. Backend Copilot regression does not establish independent generalization. Four fallbacks and 26 legacy over-retrieval requests remain in each final regression run. The ordinal verification priority is not a calibrated failure probability. Archived visual records do not establish actual electrical loss or verified physical asset associations. Final Windows unit-test confirmation and desktop validation remain pending.

## Research Archive

- v0.1.0: https://doi.org/10.5281/zenodo.24847598
- v0.3.0 (published December 7, 2026): https://doi.org/10.5281/zenodo.24919108
- v0.4.0: https://doi.org/10.5281/zenodo.24981110
- v0.5.0: https://doi.org/10.5281/zenodo.24988658
- v0.6.0: https://doi.org/10.5281/zenodo.25167469 (reserved for this release; resolves after publication)
- All versions: https://doi.org/10.5281/zenodo.24847597

## Licensing and Attribution

AGPL-3.0-only applies to authorized project source code; CC BY 4.0 applies to authorized project documentation, diagrams and experimental results. Third-party datasets and pretrained models retain their original terms. See LICENSE and LICENSES. Review permission to redistribute aggregate derivatives before publication; no third-party rights are granted by this repository.

ERA5 hourly data on single levels: Copernicus Climate Change Service (C3S), ECMWF, https://doi.org/10.24381/cds.adbb2d47. Contains modified Copernicus Climate Change Service information (2025). DeepSolarEye: obtain the original dataset from its authorized source and cite the original dataset publication; redistribution clearance remains pending. Existing InsPLAD and VIGIA attributions and restrictions remain applicable.

## Citation

See CITATION.cff for the version-specific citation. The DOI reserved for v0.6.0 is 10.5281/zenodo.25167469; use it once the release is published.
[![All versions DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24847597.svg)](https://doi.org/10.5281/zenodo.24847597)


## Phase I Published Archive (v0.4.0)

https://doi.org/10.5281/zenodo.24981110


## Phase II - Evidence Fusion and UAV Scheduling

See [Phase II reproducibility supplement](phase2_v050/README.md).

## Phase III — Functional Digital Twin and Local LLM Copilot

See [Copilot hardening checkpoint](phase3_v060/copilot_v0364/README.md). The next milestones are final desktop validation, F6B cross-device validation, F6C human-verified closed-loop updates and F7 integrated evaluation.


## Physical smartphone validation (v0.7.1)

Supplementary controlled testing on 15 December 2026 is documented in [mobile_validation_v071](mobile_validation_v071/README.md). The v0.7.0 software remains unchanged; the additional evidence covers smartphone HTTPS access, server-side AI workflows, Copilot, synthetic human review and smartphone-to-desktop readback. The 19-check read-only integrity audit passed. No new model-accuracy or field deployment claim is made.
