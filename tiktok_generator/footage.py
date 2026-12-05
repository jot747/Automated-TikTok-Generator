"""Steps 2-3: download stock footage and build the vertical background video."""

import os
import random

import requests
from moviepy import VideoFileClip, concatenate_videoclips

from . import config
from .config import require_env


def download_stock_footage(topic):
    """Download up to 14 matching clips from Pixabay into DOWNLOAD_DIR."""
    os.makedirs(config.DOWNLOAD_DIR, exist_ok=True)
    query = f"space {topic}"
    print(f"Searching Pixabay for '{query}'...")

    response = requests.get(
        "https://pixabay.com/api/videos/",
        params={"key": require_env("PIXABAY_API_KEY"), "q": query, "per_page": 14},
        timeout=30,
    )
    response.raise_for_status()
    hits = response.json().get("hits", [])

    if not hits:
        print("No videos found.")
        return

    for index, hit in enumerate(hits, start=1):
        video_url = hit["videos"]["large"]["url"]
        download_path = os.path.join(config.DOWNLOAD_DIR, f"video_{index}.mp4")
        with requests.get(video_url, stream=True, timeout=60) as video_response:
            with open(download_path, "wb") as f:
                for chunk in video_response.iter_content(chunk_size=1024 * 64):
                    f.write(chunk)
        print(f"Downloaded {download_path}")


def create_background_video(output_file):
    """Stitch random 5-second vertical clips from DOWNLOAD_DIR into one video."""
    video_files = [
        f for f in os.listdir(config.DOWNLOAD_DIR) if f.endswith((".mp4", ".mov", ".avi"))
    ]
    if not video_files:
        raise RuntimeError(f"No video files found in {config.DOWNLOAD_DIR}")

    selected = random.sample(video_files, min(config.NUM_CLIPS, len(video_files)))
    clips = []

    for video_file in selected:
        clip = VideoFileClip(os.path.join(config.DOWNLOAD_DIR, video_file))
        if clip.duration > config.CLIP_LENGTH:
            start = random.randint(0, int(clip.duration - config.CLIP_LENGTH))
            clips.append(
                clip.subclipped(start, start + config.CLIP_LENGTH).resized(config.VERTICAL_SIZE)
            )
        else:
            print(f"{video_file} is too short, skipping...")

    if not clips:
        raise RuntimeError("No clips were long enough to use.")

    final_clip = concatenate_videoclips(clips, method="compose")
    final_clip.write_videofile(output_file, codec="libx264", fps=30)
    print(f"Background video saved as {output_file}")
