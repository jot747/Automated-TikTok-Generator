"""Step 1: write a short narration script with an LLM."""

import os

from .config import require_env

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


def generate_script(topic, provider="gemini"):
    if provider == "azure":
        return generate_script_azure(topic)
    return generate_script_gemini(topic)
