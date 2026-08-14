# timerforge

Ini spec in, systemd service and timer out. No template engine and no daemon,
just text rendering plus a couple of guards around overwrites.

## What it does

- reads a `[job]` section; `command` and `schedule` are required
- renders `timerforge-<name>.service` and `timerforge-<name>.timer` into `--out`
- refuses to clobber existing units unless `--force` is passed
- `--dry-run` prints both units and leaves the disk untouched

## Spec

```ini
[job]
description=rotate log archives
command=/usr/local/bin/archive-rotate --keep 14
schedule=*-*-* 03:30:00
working_dir=/var/lib/log-archives
user=archiver
persistent=true
environment=ARCHIVE_ROOT=/srv/logs RETENTION_DAYS=14
```

The job name comes from the file stem, so `rotate.ini` renders
`timerforge-rotate.service`.

## Usage

```
python cli.py rotate.ini --out units/
systemctl --user link "$PWD/units/timerforge-rotate.timer"
```

## Caveats

- units are written but never linked; enable them yourself
- `OnCalendar` strings pass through unvalidated
- `%` is escaped to `%%` so specifiers stay literal

## Tests

```
python -m unittest discover -s tests -v
```
