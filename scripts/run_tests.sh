#!/usr/bin/env bash
set -euo pipefail

PYTHONPATH=backend python3 -m unittest discover -s tests

