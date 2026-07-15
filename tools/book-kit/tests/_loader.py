from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

BOOK_KIT_DIR = Path(__file__).resolve().parents[1]


def load_module(name: str):
    if str(BOOK_KIT_DIR) not in sys.path:
        sys.path.insert(0, str(BOOK_KIT_DIR))
    path = BOOK_KIT_DIR / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module
