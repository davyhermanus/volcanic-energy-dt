# Physical smartphone and emergency intranet demonstration

**Test date:** 15 December 2026
**Runtime label:** v0.7.0-rc1
**Baseline release:** [v0.7.0](https://github.com/davyhermanus/volcanic-energy-dt/releases/tag/v0.7.0)
**Proposed documentation release:** v0.7.1 (documentation release; publication pending)

This supplementary validation documents controlled physical-device access to the existing Energy SA research prototype. The mobile browser accessed the shared server through a smartphone hotspot and HTTPS in emergency intranet mode. The desktop client and mobile client displayed the same synthetic review state after reload/refresh. Inference runs on the server, not on the smartphone. No software change is introduced by this documentation package. The local read-only audit verified 50 software files against the v0.7.0 manifest and the PWA manifest against the tagged version.

## Observed functional results

| Task | Observed result | Reported processing time |
|---|---|---:|
| Component detection | Two candidate glass insulators; confidence 0.280 and 0.271 | 6.00 s |
| Volcanic segmentation | Eruption column 13.6%; ash emissions 21.0%; combined 34.6% | 10.14 s |
| Solar RGB estimation | Predicted training-scale label 0.5512 | 9.16 s |
| Component tracking | 64 of the first 120 frames had tracking IDs; source 12 FPS, H.264 | 10.01 s |
| Copilot | User-transcribed answer: 5 active and 3 idle modeled UAVs, 55 pending candidates, priority scores 0.68 and 0.475 | Not recorded |

Times are individual application-reported observations including model loading, not network round-trip times or a comparative performance benchmark. The example inputs are not independently ground-truthed; these results demonstrate functional integration, not model accuracy. Segmentation fractions are not ash concentration. The solar label is neither measured watts nor verified percentage loss. Tracking IDs are session-local.

## Cross-client evidence and review

| Observable | 14 December baseline | 15 December observed UI / audit |
|---|---:|---:|
| Uploaded evidence | 26 | 30 |
| Audit events | 5 | 6 |
| Active synthetic associations | 0 | 1 |
| Simulated candidate assets | 180 | 180 |
| Feasible simulated missions | 89 | 89 |
| Deferred / pending / in progress / completed at minute 60 | 91 / 55 / 5 / 29 | 91 / 55 / 5 / 29 |

The smartphone recorded an accepted synthetic association and the desktop subsequently displayed the same review state and evidence archive. The accepted tracking record was paired with a synthetic solar asset, so it demonstrates association mechanics only, not asset-type compatibility or physical verification. No reverse revocation was performed in this test. There is no claim of real-time push synchronization, physical verification, live UAV telemetry, flight authorization, field accuracy, disaster resilience, or comprehensive security testing.

## Evidence and scope

- `TEST_RESULTS.csv`: screenshot-derived observations and interpretation boundaries.
- `screenshots/`: crops of original interface screenshots; no generated or reconstructed visuals. Source photographs and video frames are withheld pending rights verification. Browser addresses, review identity, and credential forms are excluded from the selected crops.
- `SCREENSHOT_MANIFEST.csv`: original evidence IDs, original hashes, crop coordinates and output hashes. Original files are retained privately.
- `SHA256SUMS`: SHA-256 of files in this folder excluding the checksum file itself.

## Read-only integrity audit

The WP14 v2 audit returned PASS on all 19 checks. The 26 original database rows retained their baseline row digest; the actual Digital Twin replay file retained its baseline SHA-256 and matched the F4 report. All 30 evidence records were completed (15 detection, 5 segmentation, 6 solar, 4 tracking), with 20 distinct recorded digests. The four smartphone evidence IDs matched the archive. Six review events covered three reviewed records; one synthetic association remained active. No recorded ledger/evidence or ledger/replay digest mismatches were observed. The append-only trigger names were present; enforcement was not retested.

- `WP14_Runtime_Audit_v2.json`: original local audit output, copied after comparison with the reported PASS result.
- `verify_wp14_readonly_v2.py`: audit implementation; requires the original private runtime and local repository paths. The public package alone cannot rerun this database audit.

The audit does not rehash input media, independently verify inference-report values or establish security or accuracy. The screenshot-derived outputs and user-transcribed Copilot answer remain illustrative functional observations. Input media, raw runtime database, tokens, private keys, model weights and third-party photographs/video frames are excluded. Publication approval and final staged secret review are separate gates.
