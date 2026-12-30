#!/usr/bin/env python3
"""Build this module from content.md."""
import sys
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(MODULE_DIR.parents[1] / "theme"))

import markdown_module  # noqa: E402

if __name__ == "__main__":
    print(markdown_module.build(MODULE_DIR))
