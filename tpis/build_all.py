import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

for n in range(1, 8):
    importlib.import_module(f"lab{n}").build()
    print("lab", n, "ok")
