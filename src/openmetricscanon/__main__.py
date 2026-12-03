# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Module entry point for the Baysöz Labs CLI.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
