"""Central settings. Change models / temperatures / sizes here, not inside the steps."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
VIZ_DIR = ROOT / "visualizations"
LOG_DIR = ROOT / "logs"

# Any Instructor provider string works: "openai/gpt-4o-mini", "anthropic/claude-haiku-4-5", "groq/llama-3.3-70b-versatile" ...
# With LLM_BASE_URL set there is no safe default, so a blank model stays blank and get_client() stops with a clear message.
_DEFAULT_MODEL = "" if os.getenv("LLM_BASE_URL") else "openai/gpt-4o-mini"
GENERATOR_MODEL = os.getenv("GENERATOR_MODEL") or _DEFAULT_MODEL
JUDGE_MODEL = os.getenv("JUDGE_MODEL") or _DEFAULT_MODEL

# The judge must run colder than the generator (spec requirement).
GENERATOR_TEMPERATURE = 0.9
JUDGE_TEMPERATURE = 0.0

ITEMS_PER_CATEGORY = int(os.getenv("ITEMS_PER_CATEGORY", "12"))  # 5 x 12 = 60 items, above the 50 minimum
REQUEST_DELAY_SECONDS = float(os.getenv("REQUEST_DELAY_SECONDS", "0.5"))  # simple rate limiting
MAX_RETRIES = 3

# The 5 categories, each with sub-topics so the prompt produces varied questions.
CATEGORIES: dict[str, list[str]] = {
    "appliance_repair": ["refrigerator", "washing machine", "dryer", "dishwasher", "oven", "garbage disposal"],
    "plumbing_repair": ["leaking faucet", "clogged drain", "running toilet", "pipe leak", "low water pressure", "shower valve"],
    "electrical_repair": ["outlet replacement", "light switch", "light fixture", "GFCI outlet", "dimmer switch", "ceiling fan wiring"],
    "hvac_maintenance": ["air filter", "thermostat", "vent and register cleaning", "condensate drain line", "furnace not igniting", "AC not cooling"],
    "general_home_repair": ["drywall hole", "sticking door", "drafty window", "squeaky floor", "loose stair railing", "cabinet hinge"],
}
DIFFICULTIES = ["beginner", "intermediate", "advanced"]

# Benchmark: dipenbhuva/home-diy-repair-qa has 1,000 items in each category (20% each).
BENCHMARK_DATASET = "dipenbhuva/home-diy-repair-qa"
MIN_CATEGORY_SHARE = 0.18  # 20% target with a small tolerance

DIMENSIONS = [
    "answer_completeness",    # D1
    "safety_specificity",     # D2
    "tool_realism",           # D3
    "scope_appropriateness",  # D4
    "context_clarity",        # D5
    "tip_usefulness",         # D6
]
