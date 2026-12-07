# Reproduction guide — milestone, not clean-room verification

This release contains selected scripts, notebooks and aggregate results, not a self-contained executable reproduction. The original source code is preserved. Use a disposable workspace, never the only copy of frozen experiments. Some scripts and notebooks hardcode D:\VolcanicEnergy-DT; inspect and adapt those paths in the disposable copy before execution. Other scripts resolve paths relative to their own location. Do not execute notebooks indiscriminately or write into the published results folder.

## Environment

See ../ENVIRONMENT.md and ../requirements.txt. The recorded snapshots under ../results/ describe observed environments; neither is an independently tested portable lockfile. The original dependency bounds have been updated to match the observed environment. Install CUDA 11.8 PyTorch separately as described in ENVIRONMENT.md.

## F1A: InsPLAD

Acquire the dataset and initialization weights separately; see DATASET_ACQUISITION.md. Run F0, F1A_01, F1A_02, F1A_03A v2 (not v1), and F1A_03B. The historical experiment quarantined two additional empty-label training images and their matching labels. The individual filenames, original cleaning decisions, conversion manifest and training report are retained privately; exact regeneration is not verified by this public package. Run F1A_05 pilot then F1A_06B full training. F1A_07 requires the conversion manifest, E1 training report, frozen checkpoint and holdout files; it refuses to run if its output folder already exists. Use a fresh workspace and preserve the archived metrics. A retrained checkpoint is a new run unless equivalence is demonstrated.

## F1C: VIGIA

Acquire the source archives and checkpoint separately. Run F1C_02, optionally F1C_03A v2, F1C_03D and F1C_03E. F1C_04A --pilot precedes full validation. The recorded F1C_04C configuration is frozen; do not select on test. The original full validation report is retained privately and its hash recorded in the configuration; elapsed times may change rerun hashes. F1C_04D creates a test report and masks needed by F1C_05; F1C_04E benchmarks the frozen configuration. Review arguments and output locations before running. Do not redistribute generated images or masks without authorization. Original forward equivalence and channel mapping remain unverified.

## Verification scope

Public aggregate InsPLAD CSVs and evaluation protocol are under results/F1A_07_frozen_evaluation. VIGIA aggregate metrics and timing summaries are in EXPERIMENTAL_RESULTS.md and HARDWARE_BENCHMARK.md. The detailed VIGIA JSON reports, per-image observations, raw images, weights and masks are not included. Static syntax checks were completed; independent end-to-end reproduction and clean-environment installation remain unverified.
