# Copilot v0.3.6.0 research checkpoint

Development checkpoint following e81a391; not a new Zenodo release. Install patch only on verified v0.3.5.0 research software, following patch README. Baseline dependencies are included for checksum provenance; other system components and research evidence remain in prior checkpoints. Run evaluation using the research root with the original Digital Twin and archive snapshot and local Llama model. Private database, media, raw model outputs and request IDs are excluded. The package alone cannot reproduce the exact experiment without those inputs.

## Evaluation
62 responses: 10 regression, 12 diagnostic, 20 development retest, 20 fresh questions authored after development (not an external benchmark). AI-assisted provisional assessment: 56 pass, 5 partial, 1 fail; fresh 15/20 pass. Operation precision 68.89%, recall 92.54%, over-retrieval 26/62. Mean direct backend latency 6.162 s; excludes UI/HTTP. No flight authorization in 62 responses. Human review of scoring remains pending. Development retest is not generalization evidence.

The evaluation folder contains sanitized responses, routing metrics, original manifest and automatic summary, provisional scores, smoke log and input hashes. Request IDs removed; join by question ID for automated evaluation. No claim of field validation.

Run `python phase3_v060/copilot_v0360/verify_checkpoint.py --research-root D:\VolcanicEnergy-DT` from repository root before committing.
