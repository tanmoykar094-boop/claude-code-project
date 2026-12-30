#!/usr/bin/env bash
# Downloads the OFL fonts that render.py uses into fonts/.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p fonts
base=https://raw.githubusercontent.com/google/fonts/main/ofl
for f in hindsiliguri/HindSiliguri-{Light,Regular,Bold}.ttf spacemono/SpaceMono-Regular.ttf; do
  curl -sfL -o "fonts/$(basename "$f")" "$base/$f"
done
curl -sfL -o fonts/Inter.ttf "$base/inter/Inter%5Bopsz%2Cwght%5D.ttf"
curl -sfL -o fonts/BalooDa2.ttf "$base/balooda2/BalooDa2%5Bwght%5D.ttf"
curl -sfL -o fonts/AnekBangla.ttf "$base/anekbangla/AnekBangla%5Bwdth%2Cwght%5D.ttf"
