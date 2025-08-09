# backend/prompt_loader.py
import yaml
import os

PROMPT_FILE = os.path.join(os.path.dirname(__file__), "prompt_templates.yaml")

def load_prompts():
    try:
        with open(PROMPT_FILE, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except Exception as e:
        raise RuntimeError(f"Failed to load prompt templates: {e}")

PROMPT_TEMPLATES = load_prompts()

def get_system_prompt(persona: str) -> str:
    return PROMPT_TEMPLATES.get(persona, PROMPT_TEMPLATES.get("default", "You are a helpful assistant."))
