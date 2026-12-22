#!/usr/bin/env python3
"""Build the extended fonts from the untouched upstream files in sources/.

    python tools/build.py              # everything
    python tools/build.py "Mr Eaves"   # paths containing this text
"""

import logging
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from dndfonts.builder import build_font  # noqa: E402
from dndfonts.config import FONTS  # noqa: E402


def run(config):
    logging.getLogger("fontTools").setLevel(logging.ERROR)
    started = time.time()
    missing = build_font(ROOT / "sources", config, ROOT / config.path)
    return config.path, missing, time.time() - started


def main():
    wanted = sys.argv[1:]
    fonts = [f for f in FONTS if not wanted or any(w.lower() in f.path.lower() for w in wanted)]
    with ProcessPoolExecutor() as pool:
        for path, missing, seconds in pool.map(run, fonts):
            print(f"{path}  {seconds:.1f}s" + (f"  not drawn: {''.join(missing)}" if missing else ""))


if __name__ == "__main__":
    main()
