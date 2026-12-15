"""Small shared helpers: JSONL read/write, timestamps, the LLM client."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import os

import instructor
from openai import OpenAI


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def append_jsonl(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def get_client(model: str) -> instructor.Instructor:
    """Instructor client.

    - If LLM_BASE_URL is set (any OpenAI-compatible provider), talk to that endpoint with
      LLM_API_KEY, and `model` is the provider's plain model name.
    - Otherwise `model` is an Instructor provider string like 'openai/gpt-4o-mini'.
    """
    base_url = os.getenv("LLM_BASE_URL")
    if base_url:
        if not os.getenv("LLM_API_KEY"):
            sys.exit("LLM_API_KEY is empty. Add it to .env.")
        if not model:
            sys.exit("No model set. Run `python -m pipeline.list_models`, then fill GENERATOR_MODEL and JUDGE_MODEL in .env.")
        mode = instructor.Mode.JSON if os.getenv("INSTRUCTOR_MODE", "json") == "json" else instructor.Mode.TOOLS
        return instructor.from_openai(OpenAI(base_url=base_url, api_key=os.environ["LLM_API_KEY"]), mode=mode)
    return instructor.from_provider(model)


def model_kwargs(model: str) -> dict:
    """OpenAI-compatible endpoints need the model name on every call; Instructor provider strings bind it already."""
    return {"model": model} if os.getenv("LLM_BASE_URL") else {}


def raw_text(completion) -> str:
    """Best-effort dump of the provider's raw response for the Step 1 log."""
    try:
        return completion.model_dump_json()
    except Exception:
        return str(completion)
