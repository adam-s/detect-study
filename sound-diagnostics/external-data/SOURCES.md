# external-data/ — public reference datasets (staging, include later)

Curated public datasets for **anchoring, calibration, and held-out eval** — NOT
primary training data (our YouTube+TikTok scrape already dwarfs these in
on-domain volume; see `.claude/reference/academic-research-2026.md` §Data-availability). Their
value is **verified ground truth** to calibrate our weak labels and a reproducible
benchmark, plus clean **normal-class** audio for the anomaly-detection fallback.

Kept out of `youtube/` and `tiktok/` deliberately — pull a set in only when a
defined consumer needs it. Run `bash fetch.sh <name>` to download on demand.

| Dataset | Use for us | License | Size | Status |
|---|---|---|---|---|
| **★ Kaggle car-diagnostics** (malakragaie) | **BEST on-domain** — verified car-fault audio by fault×state: worn brakes, power steering, serpentine belt, low oil, bad ignition, dead battery + clean **normal** (idle/brakes/startup). 1,386 clips. Directly calibrates our weak labels + gold test set. | check Kaggle | 177 MB | ⬇ fetched |
| **IDMT-ISA-Electric-Engine** | verified motor good/heavy/broken — anchor + transfer | CC-BY-NC-ND | 1.5 GB | ⬇ fetched |
| **DCASE 2025 Task 2 eval** | "unseen-machine" probe = our "unseen-creator" eval analog | CC-BY | 358 MB | ⬇ fetched |
| **MIMII** (pump/fan/valve/slider) | ground-truth anchors (bearings/pumps) + clean **normal** class | CC-BY-SA | 7–11 GB **per zip** | 📋 on-demand (too big to bulk) |
| **DCASE 2020 Task 2 dev** | extra ASD benchmark | CC-BY | 8.1 GB | 📋 on-demand |
| **Kaggle: AI-Mechanic engine** | small verified car-engine faults | Apache-2.0 | 38 MB | 🔑 needs Kaggle creds |
| **Kaggle: Vehicle Sounds** | car sound variety | check | small | 🔑 needs Kaggle creds |
| **Kaggle: Engine Acoustic Emissions** | engine audio | check | small | 🔑 needs Kaggle creds |

## Skipped (deliberately)
- Bearing-**vibration** zoo (awesome-bearing, PHM 2009): different modality
  (vibration, not acoustic) — marginal for our mic-based task.
- The 232-vehicle fine-grained set (arXiv 2403.11037): **not publicly released**
  (appears proprietary). Worth emailing the authors; don't count on it.

## Licensing note (matters even for a prototype)
IDMT is **NC-ND** (non-commercial, no-derivatives) — fine for research/eval, blocks
commercial use & derivative redistribution. MIMII is **share-alike**. Keep this
corpus private; revisit if this ever goes commercial.

## Kaggle credentials
The Kaggle sets need `~/.kaggle/kaggle.json` (API token from kaggle.com → Account
→ Create New API Token). Drop it there, then `bash fetch.sh kaggle`.

## Cloned GitHub repos (external-data/repos/)
| Repo | Useful audio | Verdict |
| --- | --- | --- |
| **AwaisSabit/Car-Engine-Sounds-Dataset** | 216 (mp4→wav in `_audio/`) | ★ verified normal/abnormal + per-vehicle fault (knocking/ticking/rod-bearing) + `Car Sounds Sheet.xlsx` |
| **faroukelfeky/Ai_Mechanic** | 297 (`ML dataset/Audio/`) | coarse 3-class: engine-issue / non-engine / normal |
| amrrashed/Sound-Based-Vehicle-Diagnostics | DB1: ~30 / DB2: ~950 | **DB1 = ★ ~27 fine fault types, ~1 verified clip each** (CV joint, fuel pump, strut mount, power steering, exhaust leak, vacuum leak, lifter tick, thrown rod, wheel bearing…) — few-shot anchors + taxonomy. DB2 = animals/sirens, skip. |
| diksha-nagi/Audio-Data-Collection | 0 | lab notebook, no data |

## Verified-anchor total
~1,900 trustworthy fault-labeled car clips (malakragaie 1386 + Car-Engine 216 + Ai_Mechanic 297) — the calibration/held-out test set for our ~12k weak-labeled scrape. The big vehicle-type/animal sets are skipped (off-topic).
