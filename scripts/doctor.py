from __future__ import annotations

import platform
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    print("=== 121click local doctor ===")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Platform: {platform.platform()}")
    print(f"Repo root: {root}")

    required = [
        root / "web_app.py",
        root / "src" / "trade_doc_system" / "service.py",
        root / "tests" / "test_service.py",
    ]

    missing = [str(p) for p in required if not p.exists()]
    if missing:
        print("[FAIL] Missing required files:")
        for m in missing:
            print(f" - {m}")
        return 1

    print("[OK] required files exist")
    print("Next step:")
    print("  python -m unittest discover -s tests -v")
    print("  python web_app.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
