"""채용 단계별 인원을 원자료(pipeline.csv)에서 다시 세고 수기 집계표(manual_tally.csv)와 맞춰 봅니다.

집계 기준
- 도달 인원: 그 단계까지 올라온 지원자 수 (이후 불합격하거나 철회해도 포함)
- 진행 인원: 지금 그 단계에 있고 상태가 '진행'인 지원자 수
- 철회와 불참은 진행 인원에서 빼고 따로 모읍니다.
"""
import csv
from pathlib import Path

BASE = Path(__file__).parent
STAGES = ["서류", "직무인터뷰", "문화적합성인터뷰", "최종합격"]
DROPPED = ("철회", "불참")


def load(path=BASE / "pipeline.csv"):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def count(rows):
    reached = {s: 0 for s in STAGES}
    active = {s: 0 for s in STAGES}
    dropped = {s: [] for s in STAGES}
    for r in rows:
        idx = STAGES.index(r["stage"])
        for s in STAGES[: idx + 1]:
            reached[s] += 1
        if r["status"] == "진행":
            active[r["stage"]] += 1
        elif r["status"] in DROPPED:
            dropped[r["stage"]].append(f"{r['candidate_id']}({r['status']})")
    return reached, active, dropped


def main():
    reached, active, dropped = count(load())
    with open(BASE / "manual_tally.csv", encoding="utf-8") as f:
        manual = {r["stage"]: int(r["active"]) for r in csv.DictReader(f)}

    print("단계 | 도달 | 전 단계 대비 | 진행(원자료) | 진행(수기)")
    prev = None
    for s in STAGES:
        rate = f"{reached[s] / reached[prev]:.0%}" if prev else "-"
        flag = "" if manual.get(s) == active[s] else "  <- 다름"
        print(f"{s} | {reached[s]}명 | {rate} | {active[s]}명 | {manual.get(s, '-')}명{flag}")
        prev = s

    for s in STAGES:
        if s in manual and manual[s] != active[s]:
            print(f"\n[{s}] 수기 {manual[s]}명, 원자료 {active[s]}명 (차이 {manual[s] - active[s]:+d}명)")
            if dropped[s]:
                print(f"  같은 단계의 철회·불참: {', '.join(dropped[s])}")
                print("  수기 표에서 이 지원자들을 진행으로 셌는지 확인이 필요합니다.")


if __name__ == "__main__":
    main()
