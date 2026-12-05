"""Step 4: turn the script into a narrated audio file."""

import os

from .config import require_env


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


def generate_voiceover(script_text, output_audio_file, provider="azure"):
    if provider == "google":
        generate_voiceover_google(script_text, output_audio_file)
    else:
        generate_voiceover_azure(script_text, output_audio_file)
