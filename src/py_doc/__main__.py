"""``python -m py_doc`` — write one sample PDF per document type × form.

A thin wrapper around :mod:`examples.generate_samples` so the package itself can
produce its sample output without the user locating the script first.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Make the repo's examples/ importable when run from a source checkout.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples"))

from generate_samples import main  # noqa: E402

if __name__ == "__main__":
    main()
