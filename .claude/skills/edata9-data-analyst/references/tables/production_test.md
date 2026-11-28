# 생산 · 시험: lots, process_runs, test_results

## lots — 한 행 = 생산 로트 1개 (2,882행)

| 컬럼 | 타입 | 뜻 |
|---|---|---|
| lot_id | VARCHAR | 로트 번호 (`LOT000001` …) |
| product | VARCHAR | 제품 `M-100` · `M-200` · `M-300` · `M-400` |
| start_date | DATE | 투입일 (평일만) |
| qty_in | BIGINT | 투입 수량(개) |

## process_runs — 한 행 = 로트가 공정 1단계를 거친 이력 (11,504행)

로트당 정확히 4건(증착 → 식각 → 본딩 → 패키징).

| 컬럼 | 타입 | 뜻 |
|---|---|---|
| run_id | VARCHAR | 공정 이력 번호 |
| lot_id | VARCHAR | 로트 번호 |
| step | VARCHAR | `증착` · `식각` · `본딩` · `패키징` |
| equip_id | VARCHAR | 그 공정에서 쓴 설비 (같은 종류 15대 중 하나) |
| run_date | DATE | 공정 일자 |
| qty_in | BIGINT | 투입 수량 (로트의 `qty_in` 과 같음) |

## test_results — 한 행 = 시험 항목 1개의 시도 1회 (11,840행)

로트당 항목 4개(`외관` · `치수` · `전기특성` · `X-ray`). 첫 시도가 fail 이면 2일 뒤 재시험 행이 하나 더 생긴다.

| 컬럼 | 타입 | 뜻 |
|---|---|---|
| test_id | VARCHAR | 시험 번호 |
| lot_id | VARCHAR | 로트 번호 |
| test_item | VARCHAR | 시험 항목 |
| attempt | BIGINT | 1 = 첫 시험, 2 = 재시험 |
| test_date | DATE | 시험일 (투입 5~6일 뒤) |
| result | VARCHAR | `pass` · `fail` |
| defect_type | VARCHAR | fail 일 때만. 누설전류 · 단선 · 두께편차 · 보이드 · 선폭편차 · 스크래치 · 이물 · 접합불량 |
| defect_qty | BIGINT | fail 일 때만 불량 수량(개), pass 는 0 |

### 분포 (확인)

| attempt | result | 건수 |
|---|---|---:|
| 1 | pass | 10,997 |
| 1 | fail | 457 |
| 2 | pass | 249 |
| 2 | fail | 137 |

첫 시도 fail률은 457 ÷ 11,454 = 약 3.99%, 재시험 통과율은 249 ÷ 386 = 약 64.5% 다. (정의서가 아니라 데이터 사전 기준으로 센 참고값이다.)
