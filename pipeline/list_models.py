"""Print the model names your OpenAI-compatible provider offers (uses LLM_BASE_URL + LLM_API_KEY from .env).

Usage:
    python -m pipeline.list_models
"""

import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"])
for m in sorted(client.models.list(), key=lambda m: m.id):
    print(m.id)
