---
name: edata9-data-analyst
description: "반도체 후공정 공장(가상 데이터) 생산 · 품질 분석 스킬. data/ 의 parquet 6개(equipment · lots · process_runs · test_results · equipment_daily · maintenance_logs)를 edata9-data 로 조회할 때 쓰는 로트 · 설비 · 시험 · 지표 맥락을 담고 있다. fail률, 재시험률, 재시험 통과율, 불량 수량, 설비의 불량 기여, 진동 · 온도 · 전력, 정기PM · 긴급수리, 가동 중단을 묻거나 SQL 을 짤 때 반드시 먼저 읽는다. 첫 시도와 재시험이 섞이는 질문, 로트 · 공정 · 시험 · 설비 테이블을 조인하는 질문에서 특히 쓴다."
---

# 반도체 생산 · 품질 데이터 분석

> 이 데이터는 수업용 **합성 데이터**다. 컬럼 뜻과 회사 기준은 `docs/데이터_사전.md` 가 원본이고, 이 스킬은 그것을 SQL 로 조회할 때 필요한 형태로 정리한 것이다. 지표 정의서(`metrics/`)는 아직 비어 있다.

## SQL 방언: DuckDB (parquet)

- `data/*.parquet` 6개를 `edata9-data` MCP 로 조회한다. **읽기 전용**이고 `SELECT` · `WITH` 로 시작하는 문장 한 개만 돈다.
- 날짜 리터럴은 `DATE '2025-12-31'`. 날짜 컬럼(`start_date`, `run_date`, `test_date`, `sensor_date`, `log_date`, `install_date`)은 모두 DATE 다.
- 결과는 «전체 행 수 + 앞 20행»만 돌아온다. 큰 결과는 집계해서 가져온다.
- 테이블은 SQL 에 나올 때 그 테이블만 읽는다.

---

## 지표를 세 달라는 말을 받으면 (가장 먼저)

1. `metrics/` 의 정의서를 찾아 읽고, **그 정의대로** 센다. 정의서에 sql 이 있으면 그 SQL 에 기준월을 넣어 쓴다.
2. 답의 첫 줄에 어느 정의서(id)를 따랐는지 적는다.
3. 정의서가 없으면 세지 말고, 정해야 할 암묵적 가정을 먼저 묻는다. 특히 **첫 시도만 볼지 재시험까지 볼지**, **기준 날짜가 투입일 · 시험일 중 무엇인지**를 묻는다.

현재 `metrics/index.json` 은 `[]` 이다. 아래 «용어»의 정의는 데이터 사전에 적힌 회사 기준이며, 정의서가 만들어지기 전까지의 출발점이다.

---

## 엔터티 구분

- **로트**(`lots.lot_id`): 한 번에 만드는 묶음. 모든 흐름의 중심 키다.
- **설비**(`equipment.equip_id`, `EQ01`~`EQ60`): 설비 종류(`equip_type`)가 곧 공정 이름이다. 증착 · 식각 · 본딩 · 패키징 각 15대.
- **공정 이력**(`process_runs`): 로트가 공정 1단계를 거친 1건. 로트당 4건.
- **시험**(`test_results`): 로트의 시험 항목 1개의 시도 1회. 재시험이 있으면 같은 항목이 2행이다.

**세는 단위를 섞지 않는다.** 시험 건수 · 로트 수 · 불량 수량(개)은 서로 다른 단위다. fail률은 «시험 행» 기준이고, 로트 단위 fail률은 따로 정의해야 한다.

관계와 키는 `references/entities.md`.

---

## 용어

| 용어 | 정의 | 주의 |
|---|---|---|
| fail률 | `result = 'fail'` 인 시험 건수 ÷ 시험 건수 | 보통 **첫 시도(`attempt = 1`)** 기준. 재시험을 섞으면 분모가 늘고 fail이 부풀어 보인다 |
| 재시험률 | 첫 시도가 fail 인 건 중 `attempt = 2` 행이 있는 비율 | 분모는 «첫 시도 fail» 건 |
| 재시험 통과율 | `attempt = 2` 중 pass 비율 | |
| 불량 수량 | `test_results.defect_qty` 의 합 | 단위는 개. fail 행에만 값이 있고 pass 는 0 |
| 설비의 불량 기여 | 그 설비를 거친 로트의 fail률 | 조인하면 행이 크게 늘어난다 (아래 «자주 하는 실수») |

---

## 표준 거르기

테스트 · 내부 데이터 플래그 컬럼은 **없다**. 항상 거는 조건은 지표 정의서의 «제외»에 있고, 정의서가 없으면 사용자에게 묻는다. 시험 지표에서 가장 흔한 기준은 첫 시도만 보는 것이다.

```sql
-- 첫 시도 fail률
SELECT COUNT(*) FILTER (WHERE result = 'fail') * 1.0 / COUNT(*) AS fail_rate
FROM test_results
WHERE attempt = 1
```

---

## 데이터 범위

| 테이블 | 기간 |
|---|---|
| `lots` | 투입일 2024-07-01 ~ 2025-12-31 (평일만) |
| `process_runs` | 공정일 2024-07-01 ~ 2025-12-31 |
| `test_results` | 시험일 2024-07-06 ~ 2025-12-31 |
| `equipment_daily` | 2024-07-01 ~ 2025-12-31 (평일만) |
| `maintenance_logs` | 2024-07-01 ~ 2025-12-29 |

- 시험은 투입 5~6일 뒤에, 재시험은 첫 시험 2일 뒤에 한다. **투입일 12-29 ~ 12-31 인 로트 16개는 시험 기록이 없고(공정 이력도 24건 빠짐), 12-26 투입 로트 5개는 일부 항목만 시험돼 있다.** 투입일 기준 월 지표에서 최근 달의 fail률은 시험이 덜 끝난 상태일 수 있다.
- `다음달/` 폴더(2026-01까지)는 이 앱에서 쓰지 않는다.

---

## 참고 파일

| 영역 | 파일 | 용도 |
|---|---|---|
| 데이터 사전 | `docs/데이터_사전.md` | 컬럼 · 회사 규칙의 원본 |
| 엔터티 | `references/entities.md` | 키 · 관계 · 조인 확인 결과 |
| 생산 · 시험 | `references/tables/production_test.md` | `lots`, `process_runs`, `test_results` |
| 설비 | `references/tables/equipment.md` | `equipment`, `equipment_daily`, `maintenance_logs` |

---

## 자주 쓰는 쿼리

### 월별 첫 시도 fail률 (시험일 기준)
```sql
SELECT strftime(test_date, '%Y-%m') AS ym,
       COUNT(*) AS tests,
       COUNT(*) FILTER (WHERE result = 'fail') AS fails,
       ROUND(COUNT(*) FILTER (WHERE result = 'fail') * 100.0 / COUNT(*), 2) AS fail_pct
FROM test_results
WHERE attempt = 1
GROUP BY 1 ORDER BY 1
```

### 시험 항목별 fail과 재시험
```sql
SELECT f.test_item,
       COUNT(*) AS first_fails,
       COUNT(r.test_id) AS retested,
       COUNT(*) FILTER (WHERE r.result = 'pass') AS retest_pass
FROM test_results f
LEFT JOIN test_results r
  ON r.lot_id = f.lot_id AND r.test_item = f.test_item AND r.attempt = 2
WHERE f.attempt = 1 AND f.result = 'fail'
GROUP BY 1 ORDER BY 1
```

### 공정 설비별 로트 fail률 (한 설비를 거친 로트의 첫 시도 fail률)
```sql
WITH lot_fail AS (
  SELECT lot_id,
         COUNT(*) AS tests,
         COUNT(*) FILTER (WHERE result = 'fail') AS fails
  FROM test_results WHERE attempt = 1 GROUP BY lot_id
)
SELECT p.equip_id, COUNT(*) AS lots,
       ROUND(SUM(f.fails) * 100.0 / SUM(f.tests), 2) AS fail_pct
FROM process_runs p
JOIN lot_fail f ON f.lot_id = p.lot_id
GROUP BY 1 ORDER BY fail_pct DESC
```
시험 결과를 로트 단위로 먼저 집계한 뒤 조인한다. 그대로 조인하지 않는다.

---

## 문제 해결

### 자주 하는 실수
- **재시험까지 합쳐 fail률을 낸다**: 첫 시도 fail 건이 재시험 행으로 한 번 더 세어진다 → `attempt = 1` 로 거른다.
- **`process_runs` 와 `test_results` 를 `lot_id` 로 바로 조인해 센다**: 로트당 공정 4행 × 시험 4~8행 = 16~32행으로 불어난다 → 한쪽을 로트 단위로 먼저 집계한다.
- **불량 수량과 불량 건수를 섞는다**: `defect_qty` 는 개수의 합, fail 행 수는 시험 건수다.
- **센서와 로트를 `lot_id` 로 잇는다**: `equipment_daily` 에는 `lot_id` 가 없다 → `process_runs.equip_id` + `run_date = sensor_date` 로 잇는다.
- **센서 일자를 주말 포함으로 가정한다**: 평일만 있다.

### 알고 있어야 할 것
- 설비의 불량 기여는 로트가 4개 설비를 거치므로, 한 설비 탓이라고 단정하지 않는다. 공정별로 나누거나 같은 공정의 설비끼리 비교한다.
- 정기 PM 을 건너뛴 설비는 진동이 서서히 오른다(데이터 사전). 진동 이상과 fail 의 관계는 확인된 것이 아니다.

### 성능
- 가장 큰 테이블이 `equipment_daily`(22,200행)와 `test_results`(11,840행)다. 작아서 그대로 조회해도 되지만, 조인할 때는 위 «자주 하는 실수»의 행 증가를 확인한다.
