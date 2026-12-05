"""
Command-line entry point:  python -m tiktok_generator [options]

Pipeline: topic -> LLM script -> Pixabay footage -> vertical background
          -> voiceover -> captions -> final MP4 in output/
"""

import argparse
import os
import random

from . import config
from .footage import create_background_video, download_stock_footage
from .script_writer import generate_script
from .video import render_video
from .voiceover import generate_voiceover


def main():
    parser = argparse.ArgumentParser(
        prog="python -m tiktok_generator",
        description="Generate a narrated, captioned space TikTok.",
    )
    parser.add_argument("--topic", choices=config.TOPICS, help="Space topic (random if omitted)")
    parser.add_argument("--script", choices=["gemini", "azure"], default="gemini",
                        help="LLM used to write the script (default: gemini)")
    parser.add_argument("--voice", choices=["azure", "google"], default="azure",
                        help="Text-to-speech service (default: azure)")
    parser.add_argument("--output", default="space_tiktok.mp4",
                        help="Output file name, saved in output/ (default: space_tiktok.mp4)")
    args = parser.parse_args()

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    background = os.path.join(config.OUTPUT_DIR, "background.mp4")
    audio_file = os.path.join(config.OUTPUT_DIR, "voiceover.mp3")
    output_file = os.path.join(config.OUTPUT_DIR, args.output)

    topic = args.topic or random.choice(config.TOPICS)
    print(f"Topic: {topic}")

    script = generate_script(topic, provider=args.script)
    print(f"\nScript:\n{script}\n")

    download_stock_footage(topic)
    create_background_video(background)
    generate_voiceover(script, audio_file, provider=args.voice)
    render_video(script, background, audio_file, output_file)

    os.remove(audio_file)


if __name__ == "__main__":
    main()
