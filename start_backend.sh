#!/bin/bash
# Start script for Accounting AI Backend
# Run this from the project root directory

echo "Starting Accounting AI Backend..."
echo ""
echo "Make sure you're in the project root directory!"
echo ""

python -m uvicorn backend.main:app --reload

