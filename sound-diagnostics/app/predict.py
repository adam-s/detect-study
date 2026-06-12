# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = ["transformers", "torch", "numpy", "librosa", "soundfile", "scikit-learn", "joblib"]
# ///
"""Diagnose a car fault from an audio file — the app entry point.

Loads the clean-teacher heads (train_best.py) over frozen CLAP embeddings and
turns one recording into a structured diagnosis: is something wrong, is it an
engine knock, and the most likely part (top-k + confidence). Honest by design —
cause is top-k with probabilities, never a single confident answer (the
research showed fine cause from audio alone has a real ceiling).

Usage:
    uv run app/predict.py path/to/recording.wav
    uv run app/predict.py clip.wav --model data/best_model_clap.joblib
"""
import argparse
import json
import sys
from pathlib import Path

import joblib
import librosa
import numpy as np
import torch

_R = Path(__file__).resolve()
while _R != _R.parent and not (_R / "paths.py").exists():
    _R = _R.parent
sys.path.insert(0, str(_R))
import paths

DATA = paths.TRAIN_DATA
SR = 48000
MAX_S = 10.0

CAUSE_HELP = {
    "brakes": "worn brake pads/rotors — inspect brakes",
    "belt": "serpentine/accessory belt or tensioner",
    "power_steering": "power-steering pump or fluid",
    "accessories": "alternator / starter / battery / A-C",
    "fuel_ignition": "ignition or fuel delivery (hard start)",
    "low_oil": "low oil / top-end — check oil level NOW",
}


def embed(path):
    from transformers import ClapModel, ClapProcessor
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    m = ClapModel.from_pretrained("laion/clap-htsat-unfused").to(dev).eval()
    p = ClapProcessor.from_pretrained("laion/clap-htsat-unfused")
    dur = librosa.get_duration(path=str(path))
    # average embeddings over up-to-3 windows for stability (light TTA)
    offs = [0.0] if dur <= MAX_S else \
        [0, (dur - MAX_S) / 2, dur - MAX_S][:3]
    vecs = []
    for off in offs:
        y, _ = librosa.load(str(path), sr=SR, mono=True, offset=max(0, off),
                            duration=MAX_S)
        if len(y) < SR // 2:
            continue
        inp = p(audio=y, sampling_rate=SR, return_tensors="pt").to(dev)
        with torch.no_grad():
            out = m.get_audio_features(**inp)
            e = (out if torch.is_tensor(out)
                 else getattr(out, "audio_embeds", out.pooler_output))
        v = e[0].cpu().numpy()
        vecs.append(v / (np.linalg.norm(v) + 1e-9))
    v = np.mean(vecs, 0)
    return v / (np.linalg.norm(v) + 1e-9)


def proba(clf, x):
    return dict(zip(clf.classes_, clf.predict_proba([x])[0]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("--model", default=str(DATA / "best_model_clap.joblib"))
    ap.add_argument("--json", action="store_true", help="machine-readable")
    args = ap.parse_args()
    heads = joblib.load(args.model)["heads"]
    x = embed(args.audio)

    kind = proba(heads["kind"], x)
    p_fault = float(kind.get("fault", 0.0))
    knock = proba(heads["knock"], x)
    p_knock = float(knock.get("knock", 0.0))
    cause = proba(heads["cause"], x)
    topk = sorted(cause.items(), key=lambda kv: -kv[1])[:3]

    result = {
        "file": args.audio,
        "fault_probability": round(p_fault, 3),
        "verdict": ("likely fault" if p_fault >= 0.6 else
                    "likely normal" if p_fault <= 0.4 else "uncertain"),
        "engine_knock_probability": round(p_knock, 3),
        "top_causes": [{"part": k, "p": round(float(v), 3),
                        "note": CAUSE_HELP.get(k, "")} for k, v in topk],
    }
    if args.json:
        print(json.dumps(result, indent=1))
        return
    print(f"\n  {args.audio}")
    print(f"  {'─'*52}")
    print(f"  Verdict: {result['verdict'].upper()}  "
          f"(fault p={p_fault:.2f})")
    if p_knock >= 0.5:
        print(f"  ⚠  ENGINE KNOCK likely (p={p_knock:.2f}) — stop driving, "
              f"check oil")
    print(f"  Most likely cause (audio is suggestive, not definitive):")
    for k, v in topk:
        bar = "█" * int(v * 20)
        print(f"    {v:4.0%} {bar:<20} {k:14} {CAUSE_HELP.get(k,'')}")
    print(f"  {'─'*52}")
    print("  Note: fine cause from sound alone is uncertain; treat as "
          "triage,\n  not a final diagnosis.\n")


if __name__ == "__main__":
    main()
