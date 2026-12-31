import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    ollama_url: str
    model: str
    max_workers: int
    skill_path: Path
    plans_dir: Path


def api_url(url: str) -> str:
    base = url.strip().rstrip("/")
    if "://" not in base:
        base = f"http://{base}"
    return base if base.endswith("/v1") else f"{base}/v1"


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env", override=True)
    return Settings(
        ollama_url=api_url(os.getenv("OLLAMA_BASE_URL") or "http://localhost:11434"),
        model=(os.getenv("OLLAMA_MODEL") or "").strip(),
        max_workers=max(1, int(os.getenv("SOCRATES_MAX_WORKERS") or 1)),
        skill_path=ROOT / "skills" / "socratic-tutor" / "SKILL.md",
        plans_dir=ROOT / "data" / "plans",
    )
