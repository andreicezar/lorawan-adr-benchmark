"""
FLoRa Analysis - Package Entry Point
====================================

Allows running the package as:
    python -m flora_analysis [options]
"""

import sys
from .cli import main

if __name__ == "__main__":
    sys.exit(main())
