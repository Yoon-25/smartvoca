#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - SQLite 단어장 읽기·쓰기, 저장 전 CSV 백업, 빈 DB 시드 (ADR-014, REQ-001, REQ-002)
# 파일 위치: src/storage/db_words.py

import os

from src.models.word import Word
from src.storage import word_csv
from src.storage.database import open_closing
from src.storage.word_csv import MEANING_SEPARATOR, LoadResult

# 저장 전 백업 파일 이름 (단어장 CSV 형식). data/*.bak은 .gitignore에 있다
BACKUP_FILE_NAME = "voca_2000.csv.bak"


def backup_path_for(db_path: str) -> str:
    """DB 파일이 있는 폴더의 백업 파일 경로."""
    return os.path.join(os.path.dirname(os.path.abspath(db_path)), BACKUP_FILE_NAME)


def load_words(db_path: str) -> LoadResult:
    """DB의 단어 목록을 순서대로 읽는다. 저장 시 검증을 거쳤으므로 건너뛴 행은 없다."""
    with open_closing(db_path) as conn:
        rows = conn.execute("SELECT english, pos, meanings FROM words ORDER BY idx").fetchall()

    words = [
        Word(
            key=english.lower(),
            english=english,
            pos=pos,
            meanings=meanings.split(MEANING_SEPARATOR),
            index=index,
        )
        for index, (english, pos, meanings) in enumerate(rows)
    ]
    return LoadResult(words=words, skipped=[])


def save_words(db_path: str, words: list[Word]) -> None:
    """단어 목록으로 DB의 단어장을 통째로 바꾼다. 한 트랜잭션이라 중간 실패 시 기존 내용이 남는다."""
    rows = [
        (index, word.english, word.pos, MEANING_SEPARATOR.join(word.meanings))
        for index, word in enumerate(words)
    ]
    with open_closing(db_path) as conn, conn:
        conn.execute("DELETE FROM words")
        conn.executemany(
            "INSERT INTO words (idx, english, pos, meanings) VALUES (?, ?, ?, ?)",
            rows,
        )


def save_words_with_backup(db_path: str, words: list[Word]) -> str | None:
    """현재 단어장을 CSV로 백업한 뒤 새 목록으로 바꾼다 (ADR-013).

    기존 단어가 없으면 백업을 만들지 않고 None을 돌려준다. 있으면 백업 경로를 돌려준다.
    """
    current = load_words(db_path).words
    backup_path = None
    if current:
        backup_path = backup_path_for(db_path)
        word_csv.save_words(backup_path, current)
    save_words(db_path, words)
    return backup_path


SEED_FLAG = "words_seeded"  # kv 테이블의 표시. 단어장을 한 번 채웠다는 뜻


def mark_seeded(db_path: str) -> None:
    """단어장이 채워졌음을 표시한다. 이후에는 단어를 모두 지워도 CSV로 다시 채우지 않는다."""
    with open_closing(db_path) as conn, conn:
        conn.execute(
            "INSERT INTO kv (name, value) VALUES (?, '1') ON CONFLICT(name) DO UPDATE SET value = '1'",
            (SEED_FLAG,),
        )


LEGACY_FILE_NAMES = ("progress.json", "settings.json", "study_history.csv")


class LegacyDataError(RuntimeError):
    """옛 CSV·JSON 학습 데이터를 자동으로 옮기지 못했을 때 발생한다 (원본은 그대로 남는다)."""


def seed_words_if_empty(db_path: str, csv_path: str) -> int:
    """DB를 처음 만들 때 CSV 단어장을 한 번 넣는다. 넣은 단어 수를 돌려준다.

    이미 채운 적이 있으면(표시가 있으면) 단어가 0개여도 다시 넣지 않는다.
    DB가 처음 만들어지는데 옛 CSV·JSON 학습 데이터가 있으면 자동으로 옮긴다 (ADR-014).
    옮기지 못하면 LegacyDataError를 발생시킨다.
    """
    with open_closing(db_path) as conn:
        already = conn.execute("SELECT 1 FROM kv WHERE name = ?", (SEED_FLAG,)).fetchone()
        has_words = conn.execute("SELECT 1 FROM words LIMIT 1").fetchone()
    if already or has_words:
        return 0
    folder = os.path.dirname(os.path.abspath(db_path))
    legacy = [name for name in LEGACY_FILE_NAMES if os.path.exists(os.path.join(folder, name))]
    if legacy:
        # 순환 import를 피하려고 함수 안에서 가져온다
        from src.storage.migrate_files import import_legacy

        error = import_legacy(folder, db_path)
        if error:
            raise LegacyDataError(error)
        imported = load_words(db_path).words
        if imported or not os.path.exists(csv_path):
            return len(imported)
        # 옛 데이터에 단어가 없으면 단어장 CSV로 채운다
        seeded = word_csv.load_words(csv_path).words
        save_words(db_path, seeded)
        return len(seeded)

    if not os.path.exists(csv_path):
        return 0
    seeded = word_csv.load_words(csv_path).words
    save_words(db_path, seeded)
    mark_seeded(db_path)
    return len(seeded)
