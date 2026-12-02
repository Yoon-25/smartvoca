#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - SQLite에 저장하는 설정과 진도 (ADR-014, REQ-005, REQ-006)
# 파일 위치: src/storage/db_state.py

import json

from src.models.progress import Progress
from src.models.settings import Settings
from src.storage.database import open_closing
from src.storage.json_store import (
    SettingsLoadResult,
    progress_from_mapping,
    progress_to_mapping,
    settings_from_mapping,
    settings_to_mapping,
)

# 설정과 진도는 kv 테이블에 키별로 저장한다. 값은 JSON 문자열이다
SETTINGS_KEYS = ("words_per_day", "prev_review_ratio", "wrong_review_ratio", "default_question_count")
PROGRESS_KEYS = ("current_day", "last_study_date")


def _read_mapping(db_path: str, keys: tuple) -> dict | None:
    """kv 테이블에서 주어진 키만 읽어 딕셔너리로 만든다. 하나도 없으면 None."""
    placeholders = ",".join("?" * len(keys))
    with open_closing(db_path) as conn:
        rows = conn.execute(
            f"SELECT name, value FROM kv WHERE name IN ({placeholders})", keys
        ).fetchall()
    if not rows:
        return None
    return {name: json.loads(value) for name, value in rows}


def _write_mapping(db_path: str, mapping: dict) -> None:
    rows = [(name, json.dumps(value, ensure_ascii=False)) for name, value in mapping.items()]
    with open_closing(db_path) as conn, conn:
        conn.executemany(
            "INSERT INTO kv (name, value) VALUES (?, ?) "
            "ON CONFLICT(name) DO UPDATE SET value = excluded.value",
            rows,
        )


def load_settings(db_path: str) -> SettingsLoadResult:
    return settings_from_mapping(_read_mapping(db_path, SETTINGS_KEYS))


def save_settings(db_path: str, settings: Settings) -> None:
    _write_mapping(db_path, settings_to_mapping(settings))


def load_progress(db_path: str) -> Progress:
    return progress_from_mapping(_read_mapping(db_path, PROGRESS_KEYS))


def save_progress(db_path: str, progress: Progress) -> None:
    _write_mapping(db_path, progress_to_mapping(progress))
