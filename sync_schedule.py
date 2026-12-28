"""
Reads schedule_config.json (human-readable local times like "07:00", "14:00", "22:00")
and updates the cron schedule in .github/workflows/update_news.yml automatically.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "schedule_config.json"
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "update_news.yml"


def to_utc_cron(time_str: str, tz_offset: int) -> str:
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", time_str.strip())
    if not match:
        raise ValueError(f"Invalid time format '{time_str}'. Use HH:MM (e.g. 07:00).")
    hour, minute = int(match.group(1)), int(match.group(2))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"Time out of range: '{time_str}'.")

    utc_hour = (hour - tz_offset) % 24
    return f"{minute} {utc_hour} * * *"


def main():
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    tz_offset = int(config.get("timezone_offset", 7))
    times = config.get("times", [])
    if not times:
        raise ValueError("schedule_config.json 'times' list cannot be empty.")

    cron_lines = []
    for t in times:
        cron_expr = to_utc_cron(t, tz_offset)
        cron_lines.append(f'    - cron: "{cron_expr}" # {t} (UTC+{tz_offset})')

    workflow_text = WORKFLOW_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        r"(# BEGIN_SCHEDULE\n).*?(# END_SCHEDULE)",
        re.DOTALL,
    )
    if not pattern.search(workflow_text):
        raise RuntimeError("Schedule markers (# BEGIN_SCHEDULE / # END_SCHEDULE) not found in workflow.")

    new_block = "# BEGIN_SCHEDULE\n" + "\n".join(cron_lines) + "\n    # END_SCHEDULE"
    updated = pattern.sub(new_block, workflow_text)
    WORKFLOW_PATH.write_text(updated, encoding="utf-8")
    print(f"[OK] Updated {WORKFLOW_PATH} with {len(cron_lines)} schedule(s):")
    for line in cron_lines:
        print(line)


if __name__ == "__main__":
    main()
