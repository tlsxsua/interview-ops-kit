-- funnel_check.py와 같은 기준으로 단계별 도달 인원과 진행 인원을 셉니다 (SQLite).
-- pipeline 테이블: candidate_id, position, stage, status (pipeline.csv와 같은 구조)
WITH stage_order(stage, ord) AS (
  VALUES ('서류', 1), ('직무인터뷰', 2), ('문화적합성인터뷰', 3), ('최종합격', 4)
),
p AS (
  SELECT pipeline.*, so.ord
  FROM pipeline
  JOIN stage_order AS so ON so.stage = pipeline.stage
)
SELECT
  so.stage,
  (SELECT COUNT(*) FROM p WHERE p.ord >= so.ord) AS reached,
  (SELECT COUNT(*) FROM p WHERE p.ord = so.ord AND p.status = '진행') AS active
FROM stage_order AS so
ORDER BY so.ord;
