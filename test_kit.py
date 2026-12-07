import sqlite3
import unittest
from pathlib import Path

import funnel_check as fc
import schedule_match as sm

BASE = Path(__file__).parent


class ScheduleTest(unittest.TestCase):
    def setUp(self):
        self.interviewers = sm.load_interviewers()
        self.candidates = sm.load_candidates()
        self.schedule, self.unassigned, self.booked = sm.match(self.interviewers, self.candidates)

    def test_every_candidate_is_handled(self):
        self.assertEqual(len(self.schedule) + len(self.unassigned), len(self.candidates))

    def test_no_double_booking(self):
        for name, slots in self.booked.items():
            slots = sorted(slots)
            for (_, end1), (start2, _) in zip(slots, slots[1:]):
                self.assertGreaterEqual(start2, end1 + sm.BUFFER, f"{name} 연속 배정 간격 부족")

    def test_slot_inside_interviewer_time(self):
        for name, slots in self.booked.items():
            windows = [w for (n, _), ws in self.interviewers.items() if n == name for w in ws]
            for s, e in slots:
                self.assertTrue(any(ws <= s and e <= we for ws, we in windows), name)

    def test_slot_inside_candidate_time(self):
        windows = {c["candidate_id"]: c["windows"] for c in self.candidates}
        for r in self.schedule:
            s = sm.parse(r["date"], r["start"])
            e = sm.parse(r["date"], r["end"])
            self.assertTrue(any(ws <= s and e <= we for ws, we in windows[r["candidate_id"]]), r["candidate_id"])


class FunnelTest(unittest.TestCase):
    def test_withdrawn_is_reached_but_not_active(self):
        reached, active, dropped = fc.count([{"candidate_id": "X1", "stage": "직무인터뷰", "status": "철회"}])
        self.assertEqual(reached["서류"], 1)
        self.assertEqual(reached["직무인터뷰"], 1)
        self.assertEqual(active["직무인터뷰"], 0)
        self.assertEqual(dropped["직무인터뷰"], ["X1(철회)"])

    def test_python_and_sql_agree(self):
        rows = fc.load()
        reached, active, _ = fc.count(rows)
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE pipeline (candidate_id TEXT, position TEXT, stage TEXT, status TEXT)")
        con.executemany("INSERT INTO pipeline VALUES (?, ?, ?, ?)",
                        [(r["candidate_id"], r["position"], r["stage"], r["status"]) for r in rows])
        sql = (BASE / "funnel.sql").read_text(encoding="utf-8")
        for stage, r, a in con.execute(sql):
            self.assertEqual((r, a), (reached[stage], active[stage]), stage)


if __name__ == "__main__":
    unittest.main()
