#!/bin/sh
cd "$(dirname "$0")"
python3 src/prepare_data.py && python3 src/train.py
