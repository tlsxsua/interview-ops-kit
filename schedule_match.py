"""면접관 가능 시간과 지원자 희망 시간을 겹쳐 패널 인터뷰 일정을 배정합니다.

규칙
- 인터뷰 1회는 60분, 같은 포지션 면접관 2명이 함께 들어갑니다.
- 같은 면접관이 연달아 들어가면 사이에 10분 이상 쉬는 시간을 둡니다.
- 서류 합격일이 빠른 지원자부터 일정을 확정합니다.
- 면접관이 여러 명 비어 있으면 지금까지 배정이 적은 사람을 먼저 넣습니다.
- 배정하지 못한 지원자는 이유와 함께 따로 남겨서 사람이 다시 연락하게 합니다.
"""
import csv
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path(__file__).parent
OUT = BASE / "out"
SLOT = timedelta(minutes=60)
BUFFER = timedelta(minutes=10)
STEP = timedelta(minutes=30)
PANEL = 2


def parse(day, hm):
    return datetime.strptime(f"{day} {hm}", "%Y-%m-%d %H:%M")


def load_interviewers(path=BASE / "interviewers.csv"):
    """{(면접관, 포지션): [(시작, 끝), ...]}"""
    free = {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = (r["interviewer"], r["position"])
            free.setdefault(key, []).append((parse(r["date"], r["start"]), parse(r["date"], r["end"])))
    return free


def load_candidates(path=BASE / "candidates.csv"):
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            windows = []
            for w in r["available"].split(";"):
                day, span = w.strip().split(" ")
                start, end = span.split("-")
                windows.append((parse(day, start), parse(day, end)))
            rows.append({**r, "windows": sorted(windows)})
    return sorted(rows, key=lambda r: (r["passed_at"], r["candidate_id"]))


def is_free(name, start, end, windows, booked):
    inside = any(s <= start and end <= e for s, e in windows)
    clash = any(start < b_end + BUFFER and b_start - BUFFER < end for b_start, b_end in booked.get(name, []))
    return inside and not clash


def find_slot(candidate, interviewers, booked):
    pool = sorted(name for (name, pos) in interviewers if pos == candidate["position"])
    for w_start, w_end in candidate["windows"]:
        t = w_start
        while t + SLOT <= w_end:
            ready = [n for n in pool
                     if is_free(n, t, t + SLOT, interviewers[(n, candidate["position"])], booked)]
            if len(ready) >= PANEL:
                ready.sort(key=lambda n: (len(booked.get(n, [])), n))
                return t, ready[:PANEL]
            t += STEP
    return None


def match(interviewers, candidates):
    booked, schedule, unassigned = {}, [], []
    for c in candidates:
        found = find_slot(c, interviewers, booked)
        if found is None:
            unassigned.append({"candidate_id": c["candidate_id"], "position": c["position"],
                               "reason": f"희망 시간 안에 면접관 {PANEL}명이 함께 비는 60분이 없음"})
            continue
        t, panel = found
        for n in panel:
            booked.setdefault(n, []).append((t, t + SLOT))
        schedule.append({"candidate_id": c["candidate_id"], "position": c["position"],
                         "date": t.strftime("%Y-%m-%d"), "start": t.strftime("%H:%M"),
                         "end": (t + SLOT).strftime("%H:%M"), "interviewers": " / ".join(panel)})
    return schedule, unassigned, booked


def write(path, rows, fields):
    OUT.mkdir(exist_ok=True)
    # 엑셀에서 한글이 깨지지 않도록 utf-8-sig로 저장
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    interviewers = load_interviewers()
    schedule, unassigned, booked = match(interviewers, load_candidates())
    write(OUT / "schedule.csv", schedule, ["candidate_id", "position", "date", "start", "end", "interviewers"])
    write(OUT / "unassigned.csv", unassigned, ["candidate_id", "position", "reason"])
    print(f"배정 {len(schedule)}명, 미배정 {len(unassigned)}명")
    for r in schedule:
        print(f"  {r['candidate_id']} | {r['position']} | {r['date']} {r['start']}-{r['end']} | {r['interviewers']}")
    for r in unassigned:
        print(f"  {r['candidate_id']} | {r['position']} | 미배정: {r['reason']}")
    print("면접관별 배정: " + ", ".join(f"{n} {len(v)}회" for n, v in sorted(booked.items())))


if __name__ == "__main__":
    main()
