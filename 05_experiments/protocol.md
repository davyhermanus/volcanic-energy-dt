# Experimental protocol (draft)
F0: verify datasets and freeze splits.

F1: compare candidate detectors on the same held-out data; report precision, recall, mAP50, mAP50–95, per-class metrics and inference latency. Record hardware, versions and seeds.

F2: compare verification policies under identical resource and hazard conditions; report coverage, missed critical assets, delay, energy and uncertainty. Document distributions and sensitivity; avoid assigning favorable outcome values.

F3: compare grounded vs ungrounded LLM on a fixed case set and a prespecified rubric. Retain outputs and scoring rules.

F4: replay evidence through the integrated pipeline; trace every output to source or explicit assumption.
