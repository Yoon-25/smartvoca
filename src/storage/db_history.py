#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - SQLite 학습 이력 추가·읽기 (ADR-014, REQ-010, REQ-011)
# 파일 위치: src/storage/db_history.py

from datetime import datetime

from src.models.history_record import HistoryRecord
from src.storage.database import open_closing
from src.storage.history_csv import HistoryLoad, TIME_FORMAT


def append_records(db_path: str, records: list[HistoryRecord]) -> None:
    """이력을 끝에 덧붙인다. 기존 행은 건드리지 않는다."""
    if not records:
        return
    rows = [
        (
            record.timestamp.strftime(TIME_FORMAT),
            record.activity,
            record.session_id,
            record.english,
            record.direction,
            record.question_type,
            record.correct,
        )
        for record in records
    ]
    with open_closing(db_path) as conn, conn:
        conn.executemany(
            "INSERT INTO history (timestamp, activity, session_id, english, direction, question_type, correct) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            rows,
        )


def read_history(db_path: str) -> HistoryLoad:
    """이력을 입력 순서대로 읽는다. DB에는 형식이 맞는 행만 들어가므로 무시한 행 수는 0이다."""
    with open_closing(db_path) as conn:
        rows = conn.execute(
            "SELECT timestamp, activity, session_id, english, direction, question_type, correct "
            "FROM history ORDER BY id"
        ).fetchall()
    records = [
        HistoryRecord(
            timestamp=datetime.strptime(timestamp_text, TIME_FORMAT),
            activity=activity,
            english=english,
            session_id=session_id,
            direction=direction,
            question_type=question_type,
            correct=correct,
        )
        for timestamp_text, activity, session_id, english, direction, question_type, correct in rows
    ]
    return HistoryLoad(records=records, skipped=0)


def read_records(db_path: str) -> list[HistoryRecord]:
    return read_history(db_path).records
