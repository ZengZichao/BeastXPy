"""Allow ``python -m beastxpy`` as an alternative to the console script.

Useful when the environment's ``bin`` directory is not on ``PATH`` (common in
CI images and on Windows); the arguments and exit codes are identical to the
``beastxpy`` entry point.
"""

from __future__ import annotations

import sys

from .main import main

if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
