"""Regenerate every SVG asset of the wiki: runs each generator module in this directory (all but svgkit/build_all)."""

import pathlib
import runpy
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

for module in sorted(HERE.glob("*.py")):
    if module.stem in {"svgkit", "build_all"}:
        continue
    print(f"generating {module.name}")
    runpy.run_path(str(module), run_name="__main__")
