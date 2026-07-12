"""Render systemd unit text for a parsed JobSpec."""

from __future__ import annotations

from pathlib import Path

from spec import JobSpec


def _escape(value: str) -> str:
    return value.replace("%", "%%")


def render_service(spec: JobSpec) -> str:
    lines = ["[Unit]"]
    lines.append(f"Description={_escape(spec.description or spec.name)}")
    if spec.working_dir:
        lines.append(f"RequiresMountsFor={spec.working_dir}")
    lines.append("")
    lines.append("[Service]")
    lines.append("Type=oneshot")
    lines.append(f"ExecStart={_escape(spec.command)}")
    if spec.working_dir:
        lines.append(f"WorkingDirectory={spec.working_dir}")
    if spec.user:
        lines.append(f"User={spec.user}")
    for key, value in spec.environment:
        lines.append(f'Environment="{key}={_escape(value)}"')
    lines.append("")
    lines.append("[Install]")
    lines.append("WantedBy=multi-user.target")
    return "\n".join(lines) + "\n"


def render_timer(spec: JobSpec) -> str:
    lines = ["[Unit]"]
    lines.append(f"Description=Timer for {_escape(spec.name)}")
    lines.append("")
    lines.append("[Timer]")
    lines.append(f"OnCalendar={spec.schedule}")
    lines.append(f"Persistent={'true' if spec.persistent else 'false'}")
    lines.append(f"Unit={spec.service_unit}")
    lines.append("")
    lines.append("[Install]")
    lines.append("WantedBy=timers.target")
    return "\n".join(lines) + "\n"


def unit_files(spec: JobSpec) -> dict[str, str]:
    return {
        spec.service_unit: render_service(spec),
        spec.timer_unit: render_timer(spec),
    }


def write_units(spec: JobSpec, out_dir: Path, force: bool = False) -> list[Path]:
    out_dir = Path(out_dir)
    files = unit_files(spec)
    if not force:
        existing = [name for name in files if (out_dir / name).exists()]
        if existing:
            raise FileExistsError("unit already exists: " + ", ".join(sorted(existing)))
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, text in files.items():
        target = out_dir / name
        target.write_text(text, encoding="utf-8")
        written.append(target)
    return written
