# VolcanicEnergy-DT

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24919108.svg)](https://doi.org/10.5281/zenodo.24919108)

**Version 0.3.0 — Energy Asset Detection and Volcanic Environmental Evidence**

## Research Objective

Digital Twin and Local LLM Copilot for Critical Energy Situational Awareness Under Volcanic Disruption with Risk-Prioritized UAV Verification.

Energy infrastructure continuity is the primary research objective, while volcanic disruption is considered an environmental stressor.

## Research Progress

| Module | Description | Status |
|---|---|---|
| F0 | Hardware and software validation | Completed |
| F1A | InsPLAD energy asset detection | Experiments completed |
| F1B | DeepSolarEye solar power loss estimation | Planned |
| F1C | Volcanic segmentation and environmental evidence | Experiments completed |
| F1D | Meteorological evidence | Planned |
| F2 | Risk-aware Digital Twin | Planned |
| F3 | Local LLM Copilot | Planned |
| F4 | Integrated system evaluation | Planned |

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
| Environmental observation records | 108 |

## Reproducibility Package

The experimental package is located in:

[05_experiments/v0.3.0](05_experiments/v0.3.0)

It contains selected experimental scripts, notebooks, configurations, aggregate numerical results, scientific documentation, and editable architecture diagrams. Detailed VIGIA reports and third-party data and weights are withheld. Static checks have passed; independent installation and end-to-end reproduction remain unverified. Publication clearance is pending.

## Scientific Limitations

The volcanic segmentation implementation is a reconstructed architecture using pretrained weights. Equivalence to the original forward implementation has not been verified.

Visual evidence does not directly measure physical ash concentration, electrical damage, or infrastructure risk. Prediction confidence is not calibrated.

The integrated Digital Twin and LLM Copilot have not yet been experimentally validated.

## Research Archive

Initial research archive (v0.1.0):
https://doi.org/10.5281/zenodo.24847598

The version-specific DOI for v0.3.0 is https://doi.org/10.5281/zenodo.24919108 (published December 7, 2026).

## Licensing

The selected licensing policy is AGPL-3.0 for authorized project source code and CC BY 4.0 for authorized project documentation, diagrams, and experimental results.

Third-party datasets and pretrained models remain subject to their original licenses.

## Citation

See CITATION.cff for citation information.
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24847597.svg)](https://doi.org/10.5281/zenodo.24847597)
