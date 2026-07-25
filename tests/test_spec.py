import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from spec import SpecError, parse_spec, parse_spec_text

GOOD = """
[job]
description=rotate log archives
command=/usr/local/bin/archive-rotate --keep 14
schedule=*-*-* 03:30:00
working_dir=/var/lib/log-archives
user=archiver
environment=ARCHIVE_ROOT=/srv/logs RETENTION_DAYS=14
"""


class ParseSpecTextTest(unittest.TestCase):
    def test_reads_required_fields(self):
        spec = parse_spec_text(GOOD, "rotate")
        self.assertEqual(spec.name, "rotate")
        self.assertEqual(spec.schedule, "*-*-* 03:30:00")
        self.assertEqual(spec.service_unit, "timerforge-rotate.service")

    def test_environment_pairs(self):
        spec = parse_spec_text(GOOD, "rotate")
        self.assertIn(("RETENTION_DAYS", "14"), spec.environment)

    def test_missing_schedule(self):
        with self.assertRaises(SpecError):
            parse_spec_text("[job]\ncommand=/bin/true\n", "rotate")

    def test_bad_name(self):
        with self.assertRaises(SpecError):
            parse_spec_text(GOOD, "Rotate Logs")

    def test_bad_boolean(self):
        with self.assertRaises(SpecError):
            parse_spec_text(GOOD + "persistent=maybe\n", "rotate")


class ParseSpecFileTest(unittest.TestCase):
    def test_stem_becomes_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prune.ini"
            path.write_text(GOOD, encoding="utf-8")
            self.assertEqual(parse_spec(path).timer_unit, "timerforge-prune.timer")
