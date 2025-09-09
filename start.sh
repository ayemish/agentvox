#!/bin/bash
set -e

# Set default port if not provided
if [ -z "$PORT" ]; then
    export PORT=8000
fi

echo "Starting Voice Agent Platform on port $PORT..."

# Start the server
python3 -m uvicorn src.main:app --host 0.0.0.0 --port $PORT
