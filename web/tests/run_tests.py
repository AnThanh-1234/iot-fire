"""Chạy mọi hàm test_* không cần pytest:  python tests/run_tests.py"""

import importlib
import pathlib
import sys
import traceback

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

failed = 0
for p in sorted((ROOT / "tests").glob("test_*.py")):
    mod = importlib.import_module(p.stem)
    for name in sorted(n for n in dir(mod) if n.startswith("test_")):
        try:
            getattr(mod, name)()
            print(f"OK    {p.stem}.{name}")
        except Exception:
            failed += 1
            print(f"LOI   {p.stem}.{name}")
            traceback.print_exc()
print("\n" + ("TAT CA DAT" if not failed else f"{failed} BAI LOI"))
sys.exit(1 if failed else 0)
