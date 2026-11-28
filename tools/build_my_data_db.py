# -*- coding: utf-8 -*-
"""data/*.parquet 로 SQLite 파일 my_data.db 를 (다시) 만든다.

앱은 data/ 의 parquet 를 그대로 읽는다. 이 스크립트는 data/ 와 앱 코드를 바꾸지 않고, 프로젝트 폴더에 my_data.db 만 만든다.

  python tools/build_my_data_db.py

순서
  1. 키 점검  — 기본 키에 중복 · 빈 값이 없는지, 외래 키가 가리키는 값이 상대 테이블에 다 있는지 조회한다.
               하나라도 어긋나면 DB 를 만들지 않고 멈춘다.
  2. 만들기   — 아래 SCHEMA 로 테이블을 만들고 parquet 의 행을 넣는다 (외래 키 검사를 켠 채로).
  3. 확인     — 테이블마다 «원본 행 수 · DB 행 수 · 외래 키를 어기는 행 수» 를 표로 보여 준다.

날짜는 SQLite 에 날짜 형식이 없어서 'YYYY-MM-DD' 글자로 넣는다 (date(), strftime() 이 그대로 읽는다).
필요한 것: duckdb (pip install duckdb). sqlite3 는 파이썬에 들어 있다.
"""
import datetime
import os
import sqlite3
import sys

import duckdb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
DB = os.path.join(ROOT, "my_data.db")

# 부모 테이블이 먼저 오도록 순서를 둔다.
SCHEMA = {
    "equipment": """
        CREATE TABLE equipment (
            equip_id     TEXT PRIMARY KEY,
            equip_type   TEXT NOT NULL,
            line         TEXT NOT NULL,
            vendor       TEXT NOT NULL,
            install_date TEXT NOT NULL
        )""",
    "lots": """
        CREATE TABLE lots (
            lot_id     TEXT PRIMARY KEY,
            product    TEXT NOT NULL,
            start_date TEXT NOT NULL,
            qty_in     INTEGER NOT NULL
        )""",
    "process_runs": """
        CREATE TABLE process_runs (
            run_id   TEXT PRIMARY KEY,
            lot_id   TEXT NOT NULL REFERENCES lots (lot_id),
            step     TEXT NOT NULL,
            equip_id TEXT NOT NULL REFERENCES equipment (equip_id),
            run_date TEXT NOT NULL,
            qty_in   INTEGER NOT NULL,
            UNIQUE (lot_id, step)
        )""",
    "test_results": """
        CREATE TABLE test_results (
            test_id     TEXT PRIMARY KEY,
            lot_id      TEXT NOT NULL REFERENCES lots (lot_id),
            test_item   TEXT NOT NULL,
            attempt     INTEGER NOT NULL CHECK (attempt IN (1, 2)),
            test_date   TEXT NOT NULL,
            result      TEXT NOT NULL CHECK (result IN ('pass', 'fail')),
            defect_type TEXT,
            defect_qty  INTEGER NOT NULL,
            UNIQUE (lot_id, test_item, attempt)
        )""",
    "equipment_daily": """
        CREATE TABLE equipment_daily (
            equip_id    TEXT NOT NULL REFERENCES equipment (equip_id),
            sensor_date TEXT NOT NULL,
            vibration   REAL NOT NULL,
            avg_temp    REAL NOT NULL,
            power_kwh   REAL NOT NULL,
            PRIMARY KEY (equip_id, sensor_date)
        )""",
    "maintenance_logs": """
        CREATE TABLE maintenance_logs (
            log_id     TEXT PRIMARY KEY,
            equip_id   TEXT NOT NULL REFERENCES equipment (equip_id),
            log_date   TEXT NOT NULL,
            log_type   TEXT NOT NULL,
            downtime_h REAL NOT NULL
        )""",
}

# 기본 키(복합 포함) · 외래 키 · 그 밖에 중복이 없어야 하는 조합 — 만들기 전에 데이터로 확인한다.
PK = {
    "equipment": ["equip_id"], "lots": ["lot_id"], "process_runs": ["run_id"], "test_results": ["test_id"],
    "equipment_daily": ["equip_id", "sensor_date"], "maintenance_logs": ["log_id"],
}
UNIQUE = {"process_runs": ["lot_id", "step"], "test_results": ["lot_id", "test_item", "attempt"]}
FK = [  # (자식 테이블, 자식 컬럼, 부모 테이블, 부모 컬럼)
    ("process_runs", "lot_id", "lots", "lot_id"),
    ("process_runs", "equip_id", "equipment", "equip_id"),
    ("test_results", "lot_id", "lots", "lot_id"),
    ("equipment_daily", "equip_id", "equipment", "equip_id"),
    ("maintenance_logs", "equip_id", "equipment", "equip_id"),
]


def src(t):
    return "read_parquet('{}')".format(os.path.join(DATA, t + ".parquet").replace("\\", "/").replace("'", "''"))


def check_keys(con):
    """키 점검. 어긋난 것이 있으면 메시지 목록을 돌려준다."""
    bad = []
    print("[1] 키 점검 (원본 parquet 를 조회)")
    for t in SCHEMA:
        n = con.execute(f"SELECT COUNT(*) FROM {src(t)}").fetchone()[0]
        cols = PK[t]
        nulls = con.execute("SELECT COUNT(*) FROM {} WHERE {}".format(src(t), " OR ".join(f"{c} IS NULL" for c in cols))).fetchone()[0]
        dup = n - con.execute("SELECT COUNT(*) FROM (SELECT DISTINCT {} FROM {})".format(", ".join(cols), src(t))).fetchone()[0]
        print(f"    기본 키 {t}({', '.join(cols)}): 행 {n:,} · 빈 값 {nulls} · 중복 {dup}")
        if nulls or dup:
            bad.append(f"{t} 기본 키: 빈 값 {nulls}, 중복 {dup}")
        if t in UNIQUE:
            u = UNIQUE[t]
            d2 = n - con.execute("SELECT COUNT(*) FROM (SELECT DISTINCT {} FROM {})".format(", ".join(u), src(t))).fetchone()[0]
            print(f"    유일 조합 {t}({', '.join(u)}): 중복 {d2}")
            if d2:
                bad.append(f"{t} 유일 조합 {u}: 중복 {d2}")
    for ch, cc, pa, pc in FK:
        orphan = con.execute(f"SELECT COUNT(*) FROM {src(ch)} c WHERE c.{cc} IS NOT NULL AND c.{cc} NOT IN (SELECT {pc} FROM {src(pa)})").fetchone()[0]
        nulls = con.execute(f"SELECT COUNT(*) FROM {src(ch)} WHERE {cc} IS NULL").fetchone()[0]
        print(f"    외래 키 {ch}.{cc} → {pa}.{pc}: 상대 테이블에 없는 값 {orphan}행 · 빈 값 {nulls}행")
        if orphan or nulls:
            bad.append(f"{ch}.{cc} → {pa}.{pc}: 없는 값 {orphan}행, 빈 값 {nulls}행")
    return bad


def value(v):
    return v.isoformat() if isinstance(v, (datetime.date, datetime.datetime)) else v


def build(con):
    if os.path.exists(DB):
        os.remove(DB)
    db = sqlite3.connect(DB)
    db.execute("PRAGMA foreign_keys = ON")
    print("[2] my_data.db 만들기")
    for t, ddl in SCHEMA.items():
        db.execute(ddl)
        cur = con.execute(f"SELECT * FROM {src(t)}")
        cols = [d[0] for d in cur.description]
        sql = "INSERT INTO {} ({}) VALUES ({})".format(t, ", ".join(cols), ", ".join("?" * len(cols)))
        total = 0
        while True:
            rows = cur.fetchmany(5000)
            if not rows:
                break
            db.executemany(sql, [tuple(value(v) for v in r) for r in rows])
            total += len(rows)
        print(f"    {t}: {total:,}행 넣음")
    db.commit()
    return db


def report(con, db):
    print("[3] 확인")
    viol = {}
    for r in db.execute("PRAGMA foreign_key_check"):
        viol[r[0]] = viol.get(r[0], 0) + 1
    print(f"    {'테이블':<18}{'원본 행 수':>12}{'DB 행 수':>12}{'외래 키 위반 행':>16}")
    ok = True
    for t in SCHEMA:
        a = con.execute(f"SELECT COUNT(*) FROM {src(t)}").fetchone()[0]
        b = db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        v = viol.get(t, 0)
        ok &= (a == b and v == 0)
        print(f"    {t:<18}{a:>12,}{b:>12,}{v:>16,}")
    return ok


if __name__ == "__main__":
    con = duckdb.connect()
    problems = check_keys(con)
    if problems:
        print("\n키 점검에서 어긋난 곳이 있어 DB 를 만들지 않았습니다:")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    db = build(con)
    ok = report(con, db)
    db.close()
    print("\n" + ("완료: 행 수가 모두 같고 외래 키 위반이 없습니다 → " + DB if ok else "주의: 행 수가 다르거나 외래 키 위반이 있습니다"))
    sys.exit(0 if ok else 1)
