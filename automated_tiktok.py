"""
Automated TikTok Generator

Pipeline:
  1. Pick a random space topic and write a short narration script with an LLM
     (Google Gemini by default, or Azure OpenAI).
  2. Download matching stock footage from the Pixabay API.
  3. Cut random 5-second clips, resize them to 1080x1920 and join them.
  4. Turn the script into a voiceover (Azure Speech by default, or Google Cloud TTS).
  5. Add word-timed captions and render the final MP4 with MoviePy.

API keys are read from environment variables (or a .env file). See .env.example.
"""

import argparse
import os
import random

import requests
from moviepy import (
    AudioFileClip,
    CompositeVideoClip,
    TextClip,
    VideoFileClip,
    concatenate_videoclips,
    vfx,
)

try:  # Optional: load keys from a .env file if python-dotenv is installed
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_DIR = os.path.join(BASE_DIR, "downloaded_videos")

VERTICAL_SIZE = (1080, 1920)  # 9:16 portrait
CLIP_LENGTH = 5               # Seconds taken from each stock clip
NUM_CLIPS = 12                # Number of clips stitched into the background

TOPICS = [
    "mars", "venus", "mercury", "saturn", "jupiter", "neptune", "uranus",
    "pluto", "blackholes", "exoplanets", "sun",
    "space mission by nasa", "space mission by soviet union",
]


def require_env(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing environment variable {name}. See .env.example.")
    return value


# --------------------------------------------------------------------------- #
# 1. Script generation
# --------------------------------------------------------------------------- #

SCRIPT_PROMPT = (
    "Write a captivating, under-one-minute (under 114 words) script about a space topic, "
    "preferably an interesting fact about {topic}. Begin with a thought-provoking question "
    "to grab attention, followed by an engaging description of the subject. Use clear and "
    "simple language with vivid imagery, so it can be easily understood and appreciated "
    "by a broad audience. Return only the narration text."
)


def generate_script_gemini(topic):
    from google import genai

    client = genai.Client(api_key=require_env("GEMINI_API_KEY"))
    response = client.models.generate_content(
        model=os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
        contents=SCRIPT_PROMPT.format(topic=topic),
    )
    return response.text.strip()


def generate_script_azure(topic):
    from openai import AzureOpenAI

    client = AzureOpenAI(
        api_key=require_env("AZURE_OPENAI_KEY"),
        azure_endpoint=require_env("AZURE_OPENAI_ENDPOINT"),
        api_version="2024-02-01",
    )
    response = client.chat.completions.create(
        model=require_env("AZURE_OPENAI_DEPLOYMENT"),
        messages=[{"role": "user", "content": SCRIPT_PROMPT.format(topic=topic)}],
        max_tokens=200,
        temperature=0.7,
    )
    return response.choices[0].message.content.strip()


# --------------------------------------------------------------------------- #
# 2-3. Background footage
# --------------------------------------------------------------------------- #

def download_stock_footage(topic):
    """Download up to 14 matching clips from Pixabay into DOWNLOAD_DIR."""
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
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
        download_path = os.path.join(DOWNLOAD_DIR, f"video_{index}.mp4")
        with requests.get(video_url, stream=True, timeout=60) as video_response:
            with open(download_path, "wb") as f:
                for chunk in video_response.iter_content(chunk_size=1024 * 64):
                    f.write(chunk)
        print(f"Downloaded {download_path}")


def create_background_video(topic, output_file):
    """Stitch random 5-second vertical clips into one background video."""
    download_stock_footage(topic)

    video_files = [
        f for f in os.listdir(DOWNLOAD_DIR) if f.endswith((".mp4", ".mov", ".avi"))
    ]
    if not video_files:
        raise RuntimeError(f"No video files found in {DOWNLOAD_DIR}")

    selected = random.sample(video_files, min(NUM_CLIPS, len(video_files)))
    clips = []

    for video_file in selected:
        clip = VideoFileClip(os.path.join(DOWNLOAD_DIR, video_file))
        if clip.duration > CLIP_LENGTH:
            start = random.randint(0, int(clip.duration - CLIP_LENGTH))
            clips.append(clip.subclipped(start, start + CLIP_LENGTH).resized(VERTICAL_SIZE))
        else:
            print(f"{video_file} is too short, skipping...")

    if not clips:
        raise RuntimeError("No clips were long enough to use.")

    final_clip = concatenate_videoclips(clips, method="compose")
    final_clip.write_videofile(output_file, codec="libx264", fps=30)
    print(f"Background video saved as {output_file}")


# --------------------------------------------------------------------------- #
# 4. Voiceover
# --------------------------------------------------------------------------- #

def generate_voiceover_azure(script_text, output_audio_file):
    """Narrate with Azure Speech using a deeper, slower SSML style."""
    import azure.cognitiveservices.speech as speechsdk

    speech_config = speechsdk.SpeechConfig(
        subscription=require_env("AZURE_SPEECH_KEY"),
        region=os.environ.get("AZURE_SPEECH_REGION", "eastus"),
    )
    audio_config = speechsdk.audio.AudioOutputConfig(filename=output_audio_file)
    synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=audio_config)

    ssml = f"""
    <speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>
        <voice name='en-GB-RyanNeural'>
            <prosody pitch='-10%' rate='0.85'>{script_text}</prosody>
        </voice>
    </speak>
    """
    result = synthesizer.speak_ssml_async(ssml).get()
    if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(f"Azure speech synthesis failed: {result.reason}")


def generate_voiceover_google(script_text, output_audio_file):
    """Narrate with Google Cloud Text-to-Speech (WaveNet voice).

    Uses Application Default Credentials (GOOGLE_APPLICATION_CREDENTIALS).
    """
    from google.cloud import texttospeech

    client = texttospeech.TextToSpeechClient()
    response = client.synthesize_speech(
        input=texttospeech.SynthesisInput(text=script_text),
        voice=texttospeech.VoiceSelectionParams(language_code="en-US", name="en-US-Wavenet-D"),
        audio_config=texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3),
    )
    with open(output_audio_file, "wb") as out:
        out.write(response.audio_content)


# --------------------------------------------------------------------------- #
# 5. Captions and final render
# --------------------------------------------------------------------------- #

def create_subtitle_clips(script_text, audio_duration, video_size, words_per_caption=3,
                          font_size=95, font_color="yellow", border_color="black", stroke_width=6):
    """Split the script into short captions spread evenly across the narration."""
    words = script_text.split()
    groups = [" ".join(words[i:i + words_per_caption]) for i in range(0, len(words), words_per_caption)]
    duration = audio_duration / len(groups)

    captions = []
    for i, group in enumerate(groups):
        caption = (
            TextClip(
                text=group,
                font="Arial",
                font_size=font_size,
                color=font_color,
                stroke_color=border_color,
                stroke_width=stroke_width,
                size=(video_size[0], None),
            )
            .with_position(("center", video_size[1] - 450))
            .with_duration(duration)
            .with_start(i * duration)
        )
        captions.append(caption)
    return captions


def create_video_with_voiceover(script_text, background_video_file, output_video_file, voice="azure"):
    audio_file = os.path.join(BASE_DIR, "voiceover.mp3")
    if voice == "google":
        generate_voiceover_google(script_text, audio_file)
    else:
        generate_voiceover_azure(script_text, audio_file)

    video = VideoFileClip(background_video_file)
    audio = AudioFileClip(audio_file)

    # Match the video length to the narration
    if video.duration < audio.duration:
        video = video.with_effects([vfx.Loop(duration=audio.duration)])
    else:
        video = video.subclipped(0, audio.duration)

    video = video.resized(VERTICAL_SIZE).with_audio(audio)
    captions = create_subtitle_clips(script_text, audio.duration, VERTICAL_SIZE)

    print("Rendering final video...")
    CompositeVideoClip([video, *captions]).write_videofile(
        output_video_file, codec="libx264", audio_codec="aac"
    )

    os.remove(audio_file)
    print(f"Done! Saved as {output_video_file}")


# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Generate a narrated, captioned space TikTok.")
    parser.add_argument("--topic", choices=TOPICS, help="Space topic (random if omitted)")
    parser.add_argument("--script", choices=["gemini", "azure"], default="gemini",
                        help="LLM used to write the script (default: gemini)")
    parser.add_argument("--voice", choices=["azure", "google"], default="azure",
                        help="Text-to-speech service (default: azure)")
    parser.add_argument("--output", default="space_tiktok.mp4", help="Output video file")
    args = parser.parse_args()

    topic = args.topic or random.choice(TOPICS)
    print(f"Topic: {topic}")

    script = generate_script_azure(topic) if args.script == "azure" else generate_script_gemini(topic)
    print(f"\nScript:\n{script}\n")

    background = os.path.join(BASE_DIR, "background.mp4")
    create_background_video(topic, background)
    create_video_with_voiceover(script, background, args.output, voice=args.voice)


if __name__ == "__main__":
    main()
