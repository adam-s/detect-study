"""Central path resolution for the reorganized sound-diagnostics tree.

Every script imports from here instead of computing `ROOT = parent.parent` and
hardcoding directory names. This is the single place that knows the layout:

    sound-diagnostics/
      paths.py            <- this file marks the project root
      ingest/{youtube,tiktok,reddit}/   scraping code
      pipeline/                         shared cross-platform stages
      training/{prep,features,models,eval}/
      coreml/  modal/  app/
      data/               all assets (gitignored)
        youtube/  tiktok/  reddit/      corpora + clips
        external/{car-diagnostics,ai-mechanic,sound-based-db1,car-engine}
        training/                       manifests, *.npz, *.joblib, models

The data files (manifests, corpora) still store *old* repo-root-relative clip
paths like "youtube/data/clips/x.wav" — those are treated as stable logical
ids. `resolve_clip()` translates them to their new on-disk location, so the
data never has to be rewritten and the id-keyed embedding caches stay valid.

Importing this module also puts the shared-utility code dirs (pipeline + the
training slices) on sys.path, so cross-slice imports like `import causes` or
`from confidence import feats` resolve no matter which slice the caller is in.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# --- code slices (added to sys.path for cross-slice bare-name imports) ---
# Module names across these dirs are unique (causes, confidence, dsp_features2,
# features, llm, fusion, ...), so adding them all is collision-free. Per-platform
# ingest dirs are NOT added globally (config.py/audio.py collide); scripts that
# need a specific platform's modules add that one dir themselves.
for _slice in ("pipeline", "training/prep", "training/features",
               "training/models", "training/eval"):
    _p = str(ROOT / _slice)
    if _p not in sys.path:
        sys.path.append(_p)

# --- data roots ---
DATA = ROOT / "data"
YT_DATA = DATA / "youtube"
TT_DATA = DATA / "tiktok"
REDDIT_DATA = DATA / "reddit"
TRAIN_DATA = DATA / "training"          # was training1/data
EXTERNAL = DATA / "external"

# --- external reference dataset roots (used by training/prep/prepare.py) ---
CARDIAG = EXTERNAL / "car-diagnostics" / "car diagnostics dataset"
AIMECH = EXTERNAL / "ai-mechanic" / "ML dataset" / "Audio"
DB1 = EXTERNAL / "sound-based-db1" / "Datasets" / "DB1"
CARENGINE = EXTERNAL / "car-engine" / "_audio"

# --- clip path translation -------------------------------------------------
# Stored paths use the OLD layout; map their prefixes to the NEW layout.
# Longest prefix wins.
_PREFIX_MAP = {
    "youtube/data/": "data/youtube/",
    "tiktok/data/": "data/tiktok/",
    "reddit/data/": "data/reddit/",
    "training1/data/": "data/training/",
    "external-data/kaggle/car-diagnostics-dataset/": "data/external/car-diagnostics/",
    "external-data/repos/Ai_Mechanic/": "data/external/ai-mechanic/",
    "external-data/repos/Sound-Based-Vehicle-Diagnostics-Emergency-Signal-Recognition/":
        "data/external/sound-based-db1/",
    "external-data/repos/Car-Engine-Sounds-Dataset/": "data/external/car-engine/",
}
# match longest prefixes first
_PREFIXES = sorted(_PREFIX_MAP, key=len, reverse=True)


def resolve_clip(path):
    """Map a stored (old-layout, repo-root-relative) clip path to its absolute
    location in the new tree. Absolute paths and already-new ("data/...") paths
    pass through unchanged (anchored at ROOT)."""
    s = str(path)
    p = Path(s)
    if p.is_absolute():
        return p
    for pre in _PREFIXES:
        if s.startswith(pre):
            return ROOT / (_PREFIX_MAP[pre] + s[len(pre):])
    # already-new or unknown: anchor at ROOT as-is
    return ROOT / s
