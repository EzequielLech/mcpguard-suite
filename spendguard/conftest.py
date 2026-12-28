"""Pytest path setup for the spendguard MVP."""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Local asset (not on PyPI): /d/Web3JobAgent/burncap contains the burncap package.
for candidate in (pathlib.Path(r"D:/Web3JobAgent/burncap"), pathlib.Path(r"D:/Web3JobAgent")):
    if candidate.is_dir() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))
