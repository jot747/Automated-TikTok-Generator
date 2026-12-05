# Automated TikTok Generator

A Python pipeline that turns a space topic into a ready-to-post vertical short. One command produces a finished MP4 with an AI-written script, stock footage, an AI voiceover and word-timed captions.

<p align="center">
  <img src="docs/demo.jpg" width="280" alt="Example output frame">
</p>

▶️ **[Watch an example video](https://www.youtube.com/shorts/CgK8PqUxZAQ)**

## How it works

```
 random topic ──► LLM script ──► Pixabay footage ──► 5s vertical clips ──► voiceover ──► captions ──► MP4
   ("saturn")    Gemini / Azure     (REST API)        cut + resized         Azure / Google   MoviePy
                    OpenAI                            to 1080×1920              TTS
```

1. **Script:** picks a space topic and asks an LLM for a short narration (under 114 words) that opens with a hook question. Google Gemini is the default and Azure OpenAI is optional.
2. **Footage:** searches the **Pixabay API** for matching clips and downloads them.
3. **Background:** cuts random 5-second segments, resizes them to 9:16 portrait (1080×1920) and joins them with **MoviePy**.
4. **Voiceover:** narrates the script with **Azure Speech** (a deeper, slower voice set with SSML) or **Google Cloud Text-to-Speech** (WaveNet).
5. **Captions and render:** splits the script into 3-word captions, spreads them evenly across the narration, loops or trims the footage to match the audio length, and renders an H.264/AAC MP4.

## Setup

Requires Python 3.9+ and [FFmpeg](https://ffmpeg.org/) (used by MoviePy).

```sh
git clone https://github.com/jot747/Automated-TikTok-Generator.git
cd Automated-TikTok-Generator
pip install -r requirements.txt
cp .env.example .env   # then add your API keys
```

| Variable | Needed for |
|----------|------------|
| `PIXABAY_API_KEY` | Stock footage (always) |
| `GEMINI_API_KEY` | Script generation (default); `GEMINI_MODEL` optionally overrides `gemini-2.5-flash` |
| `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION` | Voiceover (default) |
| `AZURE_OPENAI_KEY`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT` | `--script azure` |
| `GOOGLE_APPLICATION_CREDENTIALS` | `--voice google` |

## Usage

```sh
# Random topic, Gemini script, Azure voice
python automated_tiktok.py

# Pick the topic and providers
python automated_tiktok.py --topic saturn --script azure --voice google --output saturn.mp4
```

Downloaded footage goes in `downloaded_videos/`. Generated media is git-ignored.

## Project structure

```
├── automated_tiktok.py   # The full pipeline
├── requirements.txt
├── .env.example          # Template for API keys
└── docs/
    └── demo.jpg
```

## Ideas for next steps

- Caption timing from real word timestamps (Azure Speech word-boundary events) instead of even spacing
- More voices and topics, plus background music
- Transitions between clips
- Uploading directly to TikTok or YouTube Shorts

## Tech

Python · MoviePy · Pixabay API · Google Gemini · Azure OpenAI · Azure AI Speech · Google Cloud Text-to-Speech
