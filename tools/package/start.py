"""Bootstrap only the private Python packages beside this installed entry point."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "packages"))
from trackplanner.desktop import main

raise SystemExit(main())
