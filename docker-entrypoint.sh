#!/bin/sh
# Run pending DB migrations (idempotent, additive) before starting the app.
set -e
python migrate.py
exec "$@"
