import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.utils.env_check import main  # noqa: E402

raise SystemExit(main())
