# VolcanicEnergy-DT

**Version 0.5.0 — Phase II Evidence Fusion and Risk-Prioritized UAV Scheduling**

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
| F4 | Functional Digital Twin | Planned |
| F5 | Local LLM Copilot | Previously tested locally; reactivation and evaluation pending |
| F6A | Streamlit Command Centre | Existing prototype; enhancement pending |
| F6B | Responsive Web Application (PWA) | Implementation pending |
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

## Reproducibility Package

- [v0.3.0 experiments](05_experiments/v0.3.0): InsPLAD and volcanic evidence.
- [Phase I v0.4.0 supplement](phase1_v040): DeepSolarEye and ERA5 notebooks, aggregate results, configurations and SHA-256 manifest.

Raw third-party data, model weights, private prediction tables and internal reviewer documents are excluded from the supplement. Follow the supplement README for acquisition and reproduction instructions. Static and numerical checks do not constitute independent end-to-end replication. Full dependency lock and publication clearance remain pending.

## Scientific Limitations

The volcanic segmentation implementation is a reconstructed architecture using pretrained weights; equivalence to the original forward implementation has not been verified. Visual evidence does not directly measure physical ash concentration, electrical damage or infrastructure risk. Prediction confidence is not calibrated.

DeepSolarEye uses a single seed, correlated frames and overlapping evaluation protocols; cross-day near-duplicates and acquisition sessions have not been fully audited. High-loss threshold 0.6 is exploratory; solar FPR is not citywide FAR. Solar evidence is not ash-specific. ERA5 is regional historical reanalysis, not flight clearance. Weather restriction percentages refer to grid-hours, not mission failures. Historical sources are not synchronized observations. Field UAV verification and integrated Digital Twin, LLM and responsive web application performance remain unvalidated.

## Research Archive

- v0.1.0: https://doi.org/10.5281/zenodo.24847598
- v0.3.0 (published December 7, 2026): https://doi.org/10.5281/zenodo.24919108
- v0.5.0: https://doi.org/10.5281/zenodo.24988658
- All versions: https://doi.org/10.5281/zenodo.24847597
- v0.4.0: https://doi.org/10.5281/zenodo.24981110

## Licensing and Attribution

AGPL-3.0-only applies to authorized project source code; CC BY 4.0 applies to authorized project documentation, diagrams and experimental results. Third-party datasets and pretrained models retain their original terms. See LICENSE and LICENSES. Review permission to redistribute aggregate derivatives before publication; no third-party rights are granted by this repository.

ERA5 hourly data on single levels: Copernicus Climate Change Service (C3S), ECMWF, https://doi.org/10.24381/cds.adbb2d47. Contains modified Copernicus Climate Change Service information (2025). DeepSolarEye: obtain the original dataset from its authorized source and cite the original dataset publication; redistribution clearance remains pending. Existing InsPLAD and VIGIA attributions and restrictions remain applicable.

## Citation

See CITATION.cff. Version 0.4.0 was published on December 8, 2026, with DOI 10.5281/zenodo.24981110.
[![All versions DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24847597.svg)](https://doi.org/10.5281/zenodo.24847597)


## Phase I Published Archive (v0.4.0)

https://doi.org/10.5281/zenodo.24981110


## Phase II - Evidence Fusion and UAV Scheduling

See [Phase II reproducibility supplement](phase2_v050/README.md).
