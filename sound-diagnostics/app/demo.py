# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = ["transformers", "torch", "numpy", "librosa", "soundfile", "scikit-learn", "joblib"]
# ///
"""The demo: an audio file -> honest coarse triage with calibrated confidence.

What it does (and ONLY what the data supports — see docs/STATUS.md):
  1. Engine-internal noise  vs  running-gear (wheel/suspension/driveline) noise
  2. a CALIBRATED probability + a HIGH/MEDIUM/LOW-or-abstain band, so a human
     knows when to trust it. Validated held-out: cov@p80 1.0 (every clip
     answerable at 80% precision), cov@p90 0.82.

It deliberately does NOT name the exact part (brake vs bushing vs steering):
audio can't, and the model stays honest by abstaining instead of guessing.

    uv run app/demo.py path/to/sound.wav
    uv run app/demo.py clip.wav --json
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
WIN = 10.0

# model classes are "engine" / "chassis"; chassis == running gear here
PLAIN = {
    "engine": "ENGINE-INTERNAL — coming from inside the running engine "
              "(e.g. knock, lifter/valvetrain tick, low-oil rattle).",
    "chassis": "RUNNING GEAR — wheels / suspension / driveline "
               "(e.g. wheel-bearing hum, CV/joint click, suspension clunk).",
}
NEXT = {
    "engine": "Check oil level/condition; note if it tracks engine RPM. "
              "Treat internal engine noise as urgent.",
    "chassis": "Note when it happens — over bumps, while turning, or rising "
               "with road speed — to localize wheel vs suspension vs driveline.",
}


def embed_windows(path):
    """Mean CLAP embedding over up to 3 windows (light TTA for stability)."""
    from transformers import ClapModel, ClapProcessor
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    m = ClapModel.from_pretrained("laion/clap-htsat-unfused").to(dev).eval()
    pr = ClapProcessor.from_pretrained("laion/clap-htsat-unfused")
    dur = librosa.get_duration(path=str(path))
    offs = [0.0] if dur <= WIN else [0, (dur - WIN) / 2, dur - WIN][:3]
    vecs = []
    for off in offs:
        y, _ = librosa.load(str(path), sr=SR, mono=True, offset=max(0, off),
                            duration=WIN)
        if len(y) < SR // 2:
            continue
        inp = pr(audio=y, sampling_rate=SR, return_tensors="pt").to(dev)
        with torch.no_grad():
            out = m.get_audio_features(**inp)
            e = (out if torch.is_tensor(out)
                 else getattr(out, "audio_embeds", out.pooler_output))
        v = e[0].cpu().numpy()
        vecs.append(v / (np.linalg.norm(v) + 1e-9))
    v = np.mean(vecs, 0)
    return v / (np.linalg.norm(v) + 1e-9)


def band(conf):
    # thresholds + glosses from the MEASURED held-out reliability table
    # (creator-grouped OOF: HIGH 90% / MEDIUM 84% / LOW 82% / abstain 57%)
    if conf >= 0.90:
        return "HIGH", "~90% of similar held-out cases were correct"
    if conf >= 0.80:
        return "MEDIUM", "~84% of similar held-out cases were correct"
    if conf >= 0.65:
        return "LOW", "a lean, not a call — verify"
    return "ABSTAIN", "too close to call from this audio"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    art = joblib.load(DATA / "triage_model.joblib")
    clf, classes = art["model"], np.array(art["classes"])
    x = embed_windows(args.audio)
    p = clf.predict_proba([x])[0]
    i = int(p.argmax())
    label, conf = classes[i], float(p[i])
    tier, gloss = band(conf)

    result = {
        "file": args.audio, "triage": str(label), "confidence": round(conf, 3),
        "band": tier,
        "p": {str(c): round(float(v), 3) for c, v in zip(classes, p)},
    }
    if args.json:
        print(json.dumps(result, indent=1))
        return
    print(f"\n  {args.audio}")
    print(f"  {'─' * 56}")
    cl = list(classes)
    if tier == "ABSTAIN":
        print(f"  CAN'T TELL from this audio (engine {p[cl.index('engine')]:.0%}"
              f" / running-gear {p[cl.index('chassis')]:.0%}).")
        print("  Try a longer/closer recording with the noise clearly audible.")
    else:
        print(f"  {PLAIN[label]}")
        print(f"\n  Confidence: {tier}  ({conf:.0%}) — {gloss}")
        bar = "█" * int(conf * 24)
        print(f"  {bar:<24} {conf:.0%}")
        print(f"\n  Next: {NEXT[label]}")
    print(f"  {'─' * 56}")
    print("  Coarse triage only — does not name the exact part (audio can't "
          "reliably\n  separate brake vs bushing vs steering). Use as a "
          "starting point.\n")


if __name__ == "__main__":
    main()
