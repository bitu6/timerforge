"""Spec parsing for timerforge: turn a small ini file into a JobSpec."""

from __future__ import annotations

import configparser
import re
from dataclasses import dataclass
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
ENV_RE = re.compile(r"^[A-Z_][A-Z0-9_]*$")

REQUIRED = ("command", "schedule")
BOOLEAN_TRUE = {"1", "true", "yes", "on"}
BOOLEAN_FALSE = {"0", "false", "no", "off"}


class SpecError(ValueError):
    """Raised when a spec cannot be read or fails validation."""


@dataclass(frozen=True)
class JobSpec:
    name: str
    command: str
    schedule: str
    description: str = ""
    working_dir: str = ""
    user: str = ""
    persistent: bool = True
    environment: tuple[tuple[str, str], ...] = ()

    @property
    def unit_stem(self) -> str:
        return f"timerforge-{self.name}"

    @property
    def service_unit(self) -> str:
        return f"{self.unit_stem}.service"

    @property
    def timer_unit(self) -> str:
        return f"{self.unit_stem}.timer"


def _as_bool(raw: str, key: str) -> bool:
    value = raw.strip().lower()
    if value in BOOLEAN_TRUE:
        return True
    if value in BOOLEAN_FALSE:
        return False
    raise SpecError(f"{key} must be a boolean, got {raw!r}")


def _parse_environment(raw: str) -> tuple[tuple[str, str], ...]:
    pairs = []
    for chunk in raw.replace("\n", " ").split():
        if "=" not in chunk:
            raise SpecError(f"environment entry {chunk!r} needs KEY=value")
        key, value = chunk.split("=", 1)
        if not ENV_RE.match(key):
            raise SpecError(f"environment key {key!r} is not upper snake case")
        pairs.append((key, value))
    return tuple(pairs)


def parse_spec_text(text: str, name: str) -> JobSpec:
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read_string(text)
    except configparser.Error as exc:
        raise SpecError(f"cannot parse spec: {exc}") from exc
    if not parser.has_section("job"):
        raise SpecError("spec needs a [job] section")
    section = parser["job"]
    missing = [key for key in REQUIRED if not section.get(key, "").strip()]
    if missing:
        raise SpecError("missing required keys: " + ", ".join(missing))
    if not NAME_RE.match(name):
        raise SpecError(f"job name {name!r} must match [a-z0-9][a-z0-9_-]*")
    return JobSpec(
        name=name,
        command=section["command"].strip(),
        schedule=section["schedule"].strip(),
        description=section.get("description", "").strip(),
        working_dir=section.get("working_dir", "").strip(),
        user=section.get("user", "").strip(),
        persistent=_as_bool(section.get("persistent", "true"), "persistent"),
        environment=_parse_environment(section.get("environment", "")),
    )


def parse_spec(path: Path) -> JobSpec:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SpecError(f"cannot read {path}: {exc}") from exc
    return parse_spec_text(text, path.stem)
