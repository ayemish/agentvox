#!/bin/bash
export PORT=${PORT:-8000}
python3 -m uvicorn src.main:app --host 0.0.0.0 --port $PORT --reload
