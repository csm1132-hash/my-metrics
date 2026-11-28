# 엔터티 · 키 · 관계

원본은 `docs/데이터_사전.md`. 아래 «확인»은 parquet 로 직접 조회해 맞춘 결과다.

## 키

| 테이블 | 한 행 | 키 | 행 수 |
|---|---|---|---:|
| `equipment` | 설비 1대 | `equip_id` | 60 |
| `lots` | 생산 로트 1개 | `lot_id` | 2,882 |
| `process_runs` | 로트의 공정 1단계 이력 | `run_id` | 11,504 |
| `test_results` | 로트 × 시험 항목 × 시도 차수 | `test_id` | 11,840 |
| `equipment_daily` | 설비 × 일 | `equip_id` + `sensor_date` | 22,200 |
| `maintenance_logs` | 정비 1건 | `log_id` | 378 |

## 관계

```
lots 1 ── 4   process_runs   (lot_id)
lots 1 ── 4~8 test_results   (lot_id)
equipment 1 ── N process_runs     (equip_id)
equipment 1 ── N equipment_daily  (equip_id)
equipment 1 ── N maintenance_logs (equip_id)
```

- 센서(`equipment_daily`)는 로트와 직접 이어지지 않는다. `process_runs.equip_id` 와 날짜(`run_date` = `sensor_date`)로 잇는다.
- 같은 공정 안에서만 설비를 비교한다. 로트는 공정마다 같은 종류 설비 15대 중 하나로 배정된다.

## 확인한 것

- `process_runs.step` 과 그 설비의 `equipment.equip_type` 은 모든 행에서 같다.
- `process_runs.qty_in` 은 모든 행에서 그 로트의 `lots.qty_in` 과 같다.
- `result = 'pass'` 인 행은 `defect_type` 이 비고 `defect_qty = 0` 이다. `fail` 행은 둘 다 값이 있다.
- 재시험(`attempt = 2`) 386행은 모두 같은 로트 · 같은 항목의 첫 시도가 fail 이었던 건이다(363개 로트).
- 시험 기록이 아직 없는 로트가 16개 있다(투입일 2025-12-29 ~ 12-31).
- 공정 이력이 4건 미만인 로트가 16개(같은 로트들, 투입일 12-29 ~ 12-31)이고 모두 합쳐 24건이 빠져 있다. 데이터가 2025-12-31 에서 잘려서다. 그래서 `process_runs` 는 «로트당 4건»이 아니라 11,504행(= 2,882×4 − 24)이다.
- 첫 시도 시험이 4개 항목에 못 미치는 로트가 5개 있다(투입일 2025-12-26, 시험일이 12-31 을 넘는 항목이 잘림).
