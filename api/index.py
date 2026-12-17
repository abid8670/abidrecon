"""Vercel Python entry point for AbidRecon.

Vercel imports this module and looks for the WSGI callable named ``app``.
The repo root is the Flask app root: app.py, templates/ and static/ live here.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import app  # noqa: E402,F401  (Vercel looks for `app`)
