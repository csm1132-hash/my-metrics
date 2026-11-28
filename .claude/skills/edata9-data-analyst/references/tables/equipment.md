# 설비: equipment, equipment_daily, maintenance_logs

## equipment — 한 행 = 설비 1대 (60행)

| 컬럼 | 타입 | 뜻 |
|---|---|---|
| equip_id | VARCHAR | `EQ01` ~ `EQ60` |
| equip_type | VARCHAR | 설비 종류 = 공정 이름. `증착` · `식각` · `본딩` · `패키징` (종류마다 15대) |
| line | VARCHAR | 라인 `L1` ~ `L4` |
| vendor | VARCHAR | 제조사 `A사` · `B사` · `C사` |
| install_date | DATE | 설치일 |

## equipment_daily — 한 행 = 설비 1대의 하루 센서 평균 (22,200행)

60대 × 평일. 결측은 없다.

| 컬럼 | 타입 | 뜻 |
|---|---|---|
| equip_id | VARCHAR | 설비 번호 |
| sensor_date | DATE | 일자 (평일만) |
| vibration | DOUBLE | 진동(mm/s). 평소 약 2.1 |
| avg_temp | DOUBLE | 평균 온도(℃). 평소 약 72 |
| power_kwh | DOUBLE | 전력 사용량(kWh) |

센서 값은 설비 하루 평균이라 로트와 직접 연결되지 않는다. 설비 번호와 날짜로 잇는다.

## maintenance_logs — 한 행 = 정비 1건 (378행)

| 컬럼 | 타입 | 뜻 |
|---|---|---|
| log_id | VARCHAR | 정비 번호 |
| equip_id | VARCHAR | 설비 번호 |
| log_date | DATE | 정비일 |
| log_type | VARCHAR | `정기PM` (360건, 평균 중단 약 6.1시간) · `긴급수리` (18건, 평균 약 10.2시간) |
| downtime_h | DOUBLE | 가동 중단 시간(시간) |

정기 PM 은 설비마다 약 90일 주기이고, PM 을 건너뛴 설비는 진동이 서서히 오른다(데이터 사전).
