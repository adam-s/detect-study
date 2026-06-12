# sound-diagnostics

Name a car's mechanical fault from its sound: a multi-signal scrape + labeling
pipeline that builds a corpus, and a model that maps **audio → fault**.

This is a reorganized lift of the original `detect-mech-issues` effort — same
data and same keeper pipeline, regrouped into slices by concern (scraping vs.
shared stages vs. Python ML vs. Apple CoreML vs. Modal cloud jobs), with all
path handling centralized in [`paths.py`](paths.py) and the one-off training
experiments dropped. See [docs/STATUS.md](docs/STATUS.md) for the research state
(written against the old layout; the science is unchanged).

## Two-level target
- **L1 = sound type** (grind / squeal / knock / whine / tick / …) — decidable from audio.
- **L2 = cause / part-family** (wheel bearing, brakes, belt, …) — derived from text at
  corpus-build time; fine cause is acoustically undecidable. Inference is **audio-only**.

## Layout

```
paths.py            Central path resolution — every script imports from here.
ingest/             Scraping & corpus-build code, per platform
  youtube/          discover → pipeline/batch → capture/enrich/normalize (+ discover_diagnostic)
  tiktok/           discover → batch (stealth-browser intercept) → normalize/expand
  reddit/           scrape → pipeline (+ label_reddit, Modal)
pipeline/           Shared cross-platform stages: fusion (Sonnet), gate_tier, music_gate, llm
training/           Python ML world
  prep/             prepare (manifests), causes (label canon.), text_mine, join_sublabels
  features/         embed (CLAP), embed_ast (AST/BEATs), dsp_features2, features, fill_features
  models/           train_heads, train_best, triage, confidence
  eval/             calibrate, systems_eval/confidence, precision_coverage, split_check, …
coreml/             Apple / Swift world: cml_train.swift, cml_score.swift, build_cml.py
modal/              Cloud-GPU jobs: modal_audio (Qwen2-Audio), modal_qwen, prep_smoke
app/                Inference entry points: predict.py, demo.py
external-data/      Metadata only (SOURCES.md, fetch.sh) for the unused reference sets
docs/               Project status & plans
data/               All assets — GITIGNORED (see below)
```

### `data/` (gitignored)
```
data/youtube/   clips/ + corpus*.jsonl + meta/(*.info.json) + worklist.json
data/tiktok/    clips/ + corpus*.jsonl + music_scores.json
data/reddit/    clips/ + audio/(raw) + corpus/labels/posts.jsonl
data/external/  the 4 reference datasets the pipeline actually consumes:
                car-diagnostics, ai-mechanic, sound-based-db1, car-engine
data/training/  manifests (train/val/test/external_eval/anchors_fewshot),
                *.npz feature caches, *.joblib + cml/ models, calibration, smoke/
```

## How paths work (the one thing to know)

Scripts never compute `ROOT` or hardcode directory names. They bootstrap up to
the project root and `import paths`, which exposes `ROOT`, the data roots
(`YT_DATA`, `TT_DATA`, `REDDIT_DATA`, `TRAIN_DATA`, `EXTERNAL`), the external
dataset roots (`CARDIAG`, `AIMECH`, `DB1`, `CARENGINE`), and `resolve_clip()`.

The data files still store **old-style** repo-relative clip paths
(e.g. `youtube/data/clips/x.wav`); these are treated as stable logical ids.
`resolve_clip()` translates them to their on-disk location, so the data never
had to be rewritten and the **id-keyed** embedding caches stay valid (no
re-embedding). Importing `paths` also puts the shared code slices on `sys.path`,
so cross-slice imports (`import causes`, `from confidence import feats`, …)
resolve from anywhere.

## Running

Scripts are self-contained `uv` scripts (PEP-723 inline deps); run from this
directory so the bootstrap finds `paths.py`:

```sh
uv run training/prep/prepare.py        # (re)build manifests from corpora + external anchors
uv run training/features/embed.py      # CLAP-embed manifest clips -> data/training/clap_embeddings.npz
uv run training/models/train_heads.py  # train linear heads + honest held-out eval
uv run app/predict.py <audio.wav>      # diagnose a clip
```

Verified after the reorg: `prepare.py` reproduces all five manifests exactly,
and `train_heads.py` reproduces the documented eval numbers.

## What was intentionally NOT lifted
- One-off training experiments (`knock_experiment`, `sublabel_experiment`,
  `relabel_experiment`, `iterate`, `clean_iterate`, `granularity_frontier`).
- ~15GB of external reference datasets referenced by no code (DCASE / MIMII /
  IDMT / vehicle-sounds / engine-acoustic-emissions) — refetchable via
  [external-data/fetch.sh](external-data/fetch.sh).
- Junk: browser profiles, `tmp/`, logs, `.json3` subtitle intermediates, caches.
