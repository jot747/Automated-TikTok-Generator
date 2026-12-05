"""Shared settings, paths and helpers."""

import os

try:  # Optional: load keys from a .env file if python-dotenv is installed
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Repository root (one level above this package)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOAD_DIR = os.path.join(BASE_DIR, "downloaded_videos")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

VERTICAL_SIZE = (1080, 1920)  # 9:16 portrait
CLIP_LENGTH = 5               # Seconds taken from each stock clip
NUM_CLIPS = 12                # Number of clips stitched into the background

TOPICS = [
    "mars", "venus", "mercury", "saturn", "jupiter", "neptune", "uranus",
    "pluto", "blackholes", "exoplanets", "sun",
    "space mission by nasa", "space mission by soviet union",
]


def require_env(name):
    """Return an environment variable or fail with a helpful message."""
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing environment variable {name}. See .env.example.")
    return value
