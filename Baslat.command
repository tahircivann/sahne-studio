#!/bin/sh
set -e
cd "$(dirname "$0")"
python3 kur.py
python3 studio.py --open
