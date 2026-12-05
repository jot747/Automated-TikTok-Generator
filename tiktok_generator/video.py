"""Step 5: add captions, sync with the voiceover and render the final MP4."""

from moviepy import AudioFileClip, CompositeVideoClip, TextClip, VideoFileClip, vfx

from . import config


def create_caption_clips(script_text, audio_duration, video_size, words_per_caption=3,
                         font="Arial", font_size=95, font_color="yellow",
                         border_color="black", stroke_width=6):
    """Split the script into short captions spread evenly across the narration."""
    words = script_text.split()
    groups = [" ".join(words[i:i + words_per_caption]) for i in range(0, len(words), words_per_caption)]
    duration = audio_duration / len(groups)

    captions = []
    for i, group in enumerate(groups):
        caption = (
            TextClip(
                text=group,
                font=font,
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


def render_video(script_text, background_video_file, audio_file, output_video_file, font="Arial"):
    """Combine background footage, narration and captions into the final video."""
    video = VideoFileClip(background_video_file)
    audio = AudioFileClip(audio_file)

    # Match the video length to the narration
    if video.duration < audio.duration:
        video = video.with_effects([vfx.Loop(duration=audio.duration)])
    else:
        video = video.subclipped(0, audio.duration)

    video = video.resized(config.VERTICAL_SIZE).with_audio(audio)
    captions = create_caption_clips(script_text, audio.duration, config.VERTICAL_SIZE, font=font)

    print("Rendering final video...")
    CompositeVideoClip([video, *captions]).write_videofile(
        output_video_file, codec="libx264", audio_codec="aac"
    )
    print(f"Done! Saved as {output_video_file}")
