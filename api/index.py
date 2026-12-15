# Vercel entry point: exposes the Flask app in backend/ as a Python function.
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app import app  # noqa: E402
