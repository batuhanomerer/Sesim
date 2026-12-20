"""Keep downloads and the private library outside the source tree."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share")) / "Sesim"
DATA = Path(os.getenv("SESIM_HOME", BASE / "Veriler")).expanduser().resolve()
CACHE = Path(os.getenv("SESIM_MODELS", BASE / "Models")).expanduser().resolve()
for folder in (DATA, CACHE):
    if folder.is_relative_to(ROOT):
        raise RuntimeError("Choose a storage folder outside the source tree.")
MODEL = CACHE / "tts"
ENGLISH = CACHE / "asr"
