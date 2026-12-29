#!/bin/bash

if [ "$#" -ne 2 ]; then
    echo "Usage: ./tracker.sh <input_plots.json> <output_tracks.json>"
    read -p "Press Enter to close..."
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
python "$SCRIPT_DIR/main.py" "$1" "$2"

read -p "Press Enter to close..."