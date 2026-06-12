# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = ["numpy"]
# ///
"""Materialize curated region clips into CreateML's folder layout, using OUR
creator-grouped split (NOT CreateML's leaky random auto-split).

CreateML MLSoundClassifier wants  root/<class>/<file>.wav. To compare it
honestly to the CLAP head we must train/test on the SAME creator partition the
CLAP held-out used (md5(creator)%4==0 -> test), so the two backbones are scored
on identical clips and identical unseen creators.

    uv run coreml/build_cml.py
Writes data/training/cml/{train,test}/{engine,chassis}/<eid>.wav (symlinks)
   +  data/training/cml/test_labels.json  (eid -> {label, wav})
"""
import glob
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

_R = Path(__file__).resolve()
while _R != _R.parent and not (_R / "paths.py").exists():
    _R = _R.parent
sys.path.insert(0, str(_R))
import paths

DATA = paths.TRAIN_DATA
OUT = DATA / "cml"
ENGINE = {"engine_internal", "valvetrain", "low_oil"}
CHASSIS = {"suspension", "driveline", "steering"}
CORPORA = [("yo", "youtube", paths.YT_DATA / "corpus.enriched.tiered.jsonl"),
           ("yo", "youtube", paths.YT_DATA / "corpus.jsonl"),
           ("ti", "tiktok", paths.TT_DATA / "corpus_labeled.tiered.jsonl"),
           ("rd", "reddit", paths.REDDIT_DATA / "corpus.jsonl")]


def channel_map():
    m = {}
    for p in glob.glob(str(paths.YT_DATA / "meta" / "*" / "*.info.json")):
        try:
            d = json.load(open(p))
            m[d["id"]] = d.get("channel_id") or d.get("uploader_id") or d["id"]
        except Exception:
            pass
    return m


def path_map():
    m = {}
    for pre, plat, p in CORPORA:
        if not p.exists():
            continue
        for l in open(p):
            r = json.loads(l)
            if r.get("clip_id") and r.get("file"):
                m.setdefault(f"{pre}:{r['clip_id']}",
                             paths.resolve_clip(f"{plat}/{r['file']}"))
    return m


def main():
    chan, pm = channel_map(), path_map()
    if OUT.exists():
        shutil.rmtree(OUT)
    reg = lambda c: ("engine" if c in ENGINE
                     else "chassis" if c in CHASSIS else None)
    test_labels, counts = {}, Counter()
    for l in open(DATA / "corpus_textmined_clean.jsonl"):
        o = json.loads(l)
        r = reg(o["tm_category"])
        src = pm.get(o["eid"])
        if not r or not src or not src.exists():
            continue
        cre = ("yt:" + chan.get(o["video"], o["video"])
               if o["platform"] == "youtube"
               else o["platform"][:2] + ":" + o["video"])
        split = ("test" if int(hashlib.md5(cre.encode()).hexdigest(), 16) % 4 == 0
                 else "train")
        d = OUT / split / r
        d.mkdir(parents=True, exist_ok=True)
        dst = d / (o["eid"].replace(":", "_") + ".wav")
        if not dst.exists():
            dst.symlink_to(src.resolve())
        counts[(split, r)] += 1
        if split == "test":
            test_labels[o["eid"]] = {"label": r, "wav": str(dst)}
    json.dump(test_labels, open(OUT / "test_labels.json", "w"))
    for k in sorted(counts):
        print(f"  {k[0]:5} / {k[1]:8}: {counts[k]}")
    print(f"wrote {OUT} | test_labels {len(test_labels)}")


if __name__ == "__main__":
    main()
