"""Run notebooks top to bottom and save their outputs in place.

    just notebooks                 # all of notebooks/
    just notebooks 03 04           # those whose name starts with 03 or 04

Uses nbclient directly, so personal Jupyter settings cannot change the run.
"""

from __future__ import annotations

import sys
import time

import nbformat
from nbclient import NotebookClient

from src import config as cfg


def main(argv=None) -> None:
    prefixes = argv or [""]
    books = sorted(p for p in (cfg.ROOT / "notebooks").glob("*.ipynb")
                   if any(p.name.startswith(x) for x in prefixes))
    for path in books:
        t0 = time.time()
        nb = nbformat.read(path, as_version=4)
        NotebookClient(nb, timeout=1800, kernel_name="python3",
                       resources={"metadata": {"path": str(path.parent)}}).execute()
        nbformat.write(nb, path)
        print(f"{path.name}: {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1:])
