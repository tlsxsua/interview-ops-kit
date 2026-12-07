"""배정된 일정(out/schedule.csv)으로 지원자 안내 문구와 전날 리마인드 문구를 만듭니다.

schedule_match.py를 먼저 실행해야 합니다.
"""
import csv
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path(__file__).parent
OUT = BASE / "out"
WEEKDAY = "월화수목금토일"


def when(date, start, end):
    d = datetime.strptime(date, "%Y-%m-%d")
    return f"{d.month}월 {d.day}일({WEEKDAY[d.weekday()]}) {start}~{end}"


def build_messages(schedule, names, template):
    messages = []
    for r in schedule:
        day_before = datetime.strptime(r["date"], "%Y-%m-%d") - timedelta(days=1)
        messages.append(template.format(
            name=names[r["candidate_id"]],
            position=r["position"],
            when=when(r["date"], r["start"], r["end"]),
            remind_date=f"{day_before.month}월 {day_before.day}일",
        ))
    return messages


def main():
    with open(OUT / "schedule.csv", encoding="utf-8-sig") as f:
        schedule = list(csv.DictReader(f))
    with open(BASE / "candidates.csv", encoding="utf-8") as f:
        names = {r["candidate_id"]: r["name"] for r in csv.DictReader(f)}
    template = (BASE / "invite_template.txt").read_text(encoding="utf-8")
    messages = build_messages(schedule, names, template)
    (OUT / "messages.txt").write_text("\n\n".join(messages), encoding="utf-8")
    print(f"안내 문구 {len(messages)}건을 out/messages.txt에 저장했습니다.\n")
    if messages:
        print(messages[0])


if __name__ == "__main__":
    main()
