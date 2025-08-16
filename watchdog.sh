#!/bin/bash

cd "$(dirname "$0")"

echo "Starting service health monitoring..."

python3 watchdog.py "$@"

echo "Service health monitoring completed"