#!/usr/bin/env bash
# On-demand fetch for staged reference datasets. Usage: bash fetch.sh <name>
# Names: idmt | dcase2025 | mimii-pump | mimii-fan | mimii-valve | dcase2020 | kaggle | all-small
set -euo pipefail
cd "$(dirname "$0")"
zf() { # zenodo file: zf <record> <filename>
  curl -L -o "$2" "https://zenodo.org/records/$1/files/$2?download=1"
}

case "${1:-}" in
  idmt)        mkdir -p idmt && zf 7551261 IDMT-ISA-ELECTRIC-ENGINE.zip && mv IDMT-ISA-ELECTRIC-ENGINE.zip idmt/ ;;
  dcase2025)   mkdir -p dcase2025-eval && cd dcase2025-eval
               for m in Polisher BandSealer AutoTrash ToyPet CoffeeGrinder ScrewFeeder ToyRCCar HomeCamera; do
                 zf 15519362 "eval_data_${m}_test.zip"; done ;;
  mimii-pump)  mkdir -p mimii && zf 3384388 0_dB_pump.zip && mv 0_dB_pump.zip mimii/ ;;   # ~8GB
  mimii-fan)   mkdir -p mimii && zf 3384388 0_dB_fan.zip  && mv 0_dB_fan.zip  mimii/ ;;   # ~10GB
  mimii-valve) mkdir -p mimii && zf 3384388 0_dB_valve.zip && mv 0_dB_valve.zip mimii/ ;; # ~7GB
  dcase2020)   mkdir -p dcase2020-dev && cd dcase2020-dev && zf 3678171 dev_data_fan.zip ;; # part; see record
  kaggle)
    # bearer-token API (KGAT_…) — no CLI needed
    TOK="$(tr -d '\n\r' < "${KAGGLE_TOKEN_FILE:-$HOME/.kaggle/access_token}")"
    mkdir -p kaggle && cd kaggle
    for slug in \
      malakragaie/car-diagnostics-dataset \
      eoinedge/ai-mechanic-engine-condition-audio-fault-finding \
      janboubiabderrahim/vehicle-sounds-dataset \
      julienjta/engine-acoustic-emissions; do
      dest="${slug##*/}"; mkdir -p "$dest"
      echo "==> $slug"
      curl -sSL -H "Authorization: Bearer $TOK" \
        "https://www.kaggle.com/api/v1/datasets/download/$slug" -o "$dest/_dl.zip"
      unzip -o -q "$dest/_dl.zip" -d "$dest" && rm -f "$dest/_dl.zip"
    done ;;
  all-small)   bash "$0" idmt && bash "$0" dcase2025 ;;
  *) echo "usage: bash fetch.sh {idmt|dcase2025|mimii-pump|mimii-fan|mimii-valve|dcase2020|kaggle|all-small}"; exit 1 ;;
esac
echo "done: ${1:-}"
