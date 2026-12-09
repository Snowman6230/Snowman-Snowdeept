#!/bin/sh
# SNOWMAN by Alpindata – GEO-kalibrering av SNOWMAN Base (Linux/Mac). Første gong: lagar .venv og installerer RTKLIB.
cd "$(dirname "$0")" || exit 1
[ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt; } || exit 1
exec .venv/bin/python geo_kalibrering.py "$@"
