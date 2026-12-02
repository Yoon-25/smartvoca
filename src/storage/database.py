#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - SQLite 연결과 스키마 생성 (ADR-014, 과제 R-06)
# 파일 위치: src/storage/database.py

import os
import sqlite3
from contextlib import closing

# 스키마 버전. 바꾸면 ensure_schema에 이전 절차를 추가한다
SCHEMA_VERSION = 1

_SCHEMA = """
CREATE TABLE IF NOT EXISTS words (
    idx INTEGER PRIMARY KEY,
    english TEXT NOT NULL,
    pos TEXT NOT NULL,
    meanings TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS kv (
    name TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    activity TEXT NOT NULL,
    session_id TEXT NOT NULL,
    english TEXT NOT NULL,
    direction TEXT NOT NULL,
    question_type TEXT NOT NULL,
    correct TEXT NOT NULL
);
"""


def connect(db_path: str) -> sqlite3.Connection:
    """DB 파일을 열고 스키마를 맞춘다. 파일이 없으면 만든다. 호출한 쪽이 닫는다."""
    folder = os.path.dirname(os.path.abspath(db_path))
    os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=10)
    ensure_schema(conn)
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(_SCHEMA)
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    conn.commit()


def open_closing(db_path: str):
    """with 문에서 쓰는 연결 관리자. 블록이 끝나면 연결을 닫는다 (sqlite3의 with는 닫지 않는다)."""
    return closing(connect(db_path))
