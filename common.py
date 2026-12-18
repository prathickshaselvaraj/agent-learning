import os
import time
from google import genai
from google.genai import types
from google.genai.errors import ClientError

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-2.5-flash"

def generate(contents, config, retries=5):
    for attempt in range(retries):
        try:
            return client.models.generate_content(model=MODEL, contents=contents, config=config)
        except ClientError as e:
            if e.code == 429 and attempt < retries - 1:
                time.sleep(30)  # free tier: wait for the per-minute window to reset
            else:
                raise

def llm(prompt, system=None, max_tokens=1024):
    config = types.GenerateContentConfig(
        max_output_tokens=max_tokens,
        system_instruction=system,
        thinking_config=types.ThinkingConfig(thinking_budget=0),
    )
    return generate(prompt, config).text