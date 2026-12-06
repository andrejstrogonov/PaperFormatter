import os
import sys
from pathlib import Path

# Make src/ importable without installing the package.
SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

REPO_ROOT = SRC.parent

# Run Qt tests offscreen so no window pops up on the desktop.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
