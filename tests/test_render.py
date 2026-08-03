import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from render import render_service, render_timer, unit_files, write_units
from spec import JobSpec


def make_spec(**overrides):
    base = dict(
        name="rotate",
        command="/usr/local/bin/archive-rotate --keep 14",
        schedule="*-*-* 03:30:00",
        description="rotate log archives",
        working_dir="/var/lib/log-archives",
        user="archiver",
        environment=(("RETENTION_DAYS", "14"),),
    )
    base.update(overrides)
    return JobSpec(**base)


class RenderTest(unittest.TestCase):
    def test_service_sections(self):
        text = render_service(make_spec())
        self.assertIn("[Service]", text)
        self.assertIn("ExecStart=/usr/local/bin/archive-rotate --keep 14", text)
        self.assertIn('Environment="RETENTION_DAYS=14"', text)

    def test_timer_points_at_service(self):
        self.assertIn("Unit=timerforge-rotate.service", render_timer(make_spec()))

    def test_percent_is_escaped(self):
        text = render_service(make_spec(command="/bin/echo 100%"))
        self.assertIn("ExecStart=/bin/echo 100%%", text)

    def test_unit_files_pair(self):
        self.assertEqual(
            sorted(unit_files(make_spec())),
            ["timerforge-rotate.service", "timerforge-rotate.timer"],
        )


class WriteUnitsTest(unittest.TestCase):
    def test_refuses_overwrite_without_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "units"
            write_units(make_spec(), out)
            with self.assertRaises(FileExistsError):
                write_units(make_spec(), out)

    def test_force_rewrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "units"
            write_units(make_spec(), out)
            self.assertEqual(len(write_units(make_spec(), out, force=True)), 2)
