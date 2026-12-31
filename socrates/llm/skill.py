from dataclasses import dataclass
from pathlib import Path

from socrates.core.errors import PlanningError


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    body: str


def load_skill(path: Path) -> Skill:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise PlanningError(f"The skill file could not be read: {path}") from error
    parts = text.split("---", 2)
    if len(parts) != 3 or parts[0].strip():
        raise PlanningError(f"The skill file has no frontmatter: {path}")
    metadata = {}
    for line in parts[1].splitlines():
        key, separator, value = line.partition(":")
        if separator:
            metadata[key.strip()] = value.strip().strip('"')
    return Skill(
        name=metadata.get("name", path.parent.name),
        description=metadata.get("description", ""),
        body=parts[2].strip(),
    )
