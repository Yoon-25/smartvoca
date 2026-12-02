#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - 기존 CSV·JSON 데이터를 SQLite로 옮기는 1회성 이전 도구 (ADR-014)
# 파일 위치: src/storage/migrate_files.py
# 사용: python -m src.storage.migrate_files --data-dir data --db data/voca.db [--dry-run] [--force]

import argparse
import json
import os
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime

from src.storage import db_history, db_state, db_words, history_csv, word_csv
from src.storage.database import connect
from src.storage.json_store import progress_from_mapping, settings_from_mapping

WORD_CSV_NAME = "voca_2000.csv"
SETTINGS_JSON_NAME = "settings.json"
PROGRESS_JSON_NAME = "progress.json"
HISTORY_CSV_NAME = "study_history.csv"


@dataclass
class MigrationPlan:
    words: list
    word_skipped: int
    settings_mapping: dict | None
    progress_mapping: dict | None
    history_records: list
    history_skipped: int
    warnings: list[str]


def read_plan(data_dir: str) -> MigrationPlan:
    """원본 파일을 읽기만 한다. 파일을 옮기거나 고치지 않는다 (깨진 JSON도 그대로 둔다)."""
    warnings: list[str] = []

    word_path = os.path.join(data_dir, WORD_CSV_NAME)
    words, word_skipped = [], 0
    if os.path.exists(word_path):
        result = word_csv.load_words(word_path)
        words, word_skipped = result.words, len(result.skipped)
        if word_skipped:
            warnings.append(f"단어장 건너뛴 행 {word_skipped}개 (검증 실패, DB에 넣지 않음)")

    settings_mapping = _read_json_mapping(os.path.join(data_dir, SETTINGS_JSON_NAME), warnings)
    progress_mapping = _read_json_mapping(os.path.join(data_dir, PROGRESS_JSON_NAME), warnings)

    history_path = os.path.join(data_dir, HISTORY_CSV_NAME)
    history = history_csv.read_history(history_path) if os.path.exists(history_path) else None
    history_records = history.records if history else []
    history_skipped = history.skipped if history else 0
    if history_skipped:
        warnings.append(f"이력 무시한 행 {history_skipped}개 (형식 오류, DB에 넣지 않음)")

    return MigrationPlan(
        words=words,
        word_skipped=word_skipped,
        settings_mapping=settings_mapping,
        progress_mapping=progress_mapping,
        history_records=history_records,
        history_skipped=history_skipped,
        warnings=warnings,
    )


def _read_json_mapping(path: str, warnings: list[str]) -> dict | None:
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as json_file:
            data = json.load(json_file)
    except ValueError:
        warnings.append(f"{os.path.basename(path)}: JSON이 깨져 이전하지 않음 (기본값 사용)")
        return None
    if not isinstance(data, dict):
        warnings.append(f"{os.path.basename(path)}: 객체가 아니어서 이전하지 않음")
        return None
    return data


def apply_plan(plan: MigrationPlan, db_path: str) -> None:
    """DB에 쓴다. 설정과 진도는 앱과 같은 검증을 거친 값으로 쓴다."""
    db_words.save_words(db_path, plan.words)
    db_words.mark_seeded(db_path)  # 이전 뒤에는 단어를 지워도 CSV 시드를 다시 넣지 않는다
    settings = settings_from_mapping(plan.settings_mapping).settings
    db_state.save_settings(db_path, settings)
    progress = progress_from_mapping(plan.progress_mapping)
    db_state.save_progress(db_path, progress)
    db_history.append_records(db_path, plan.history_records)


def count_db(db_path: str) -> dict:
    """DB 안의 행 수와 설정·진도 값을 읽는다 (검증용)."""
    return {
        "words": len(db_words.load_words(db_path).words),
        "history": len(db_history.read_records(db_path)),
        "settings": db_state.load_settings(db_path).settings,
        "progress": db_state.load_progress(db_path),
    }


def _db_has_data(db_path: str) -> bool:
    if not os.path.exists(db_path):
        return False
    conn = connect(db_path)
    try:
        return any(
            conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("words", "history", "kv")
        )
    finally:
        conn.close()


def _matches(plan: MigrationPlan, after: dict) -> bool:
    """옮긴 DB 값이 원본 검증 결과와 같은지 확인한다."""
    return (
        after["words"] == len(plan.words)
        and after["history"] == len(plan.history_records)
        and after["settings"] == settings_from_mapping(plan.settings_mapping).settings
        and after["progress"] == progress_from_mapping(plan.progress_mapping)
    )


def import_legacy(data_dir: str, db_path: str) -> str | None:
    """DB가 처음 만들어질 때 옛 CSV·JSON을 자동으로 옮긴다 (원본은 바꾸지 않는다).

    성공하면 None, 실패하면 사람이 읽을 오류 메시지를 돌려준다.
    DB가 비어 있다고 가정하므로 기존 데이터를 덮어쓰지 않는다.
    """
    plan = read_plan(data_dir)
    apply_plan(plan, db_path)
    if _matches(plan, count_db(db_path)):
        return None
    return "옛 학습 데이터를 옮겼지만 값이 일치하지 않습니다. 원본 파일은 그대로 있습니다. 이전 도구로 다시 확인하세요."


def run(data_dir: str, db_path: str, dry_run: bool, force: bool) -> int:
    plan = read_plan(data_dir)
    print(f"[원본] 단어 {len(plan.words)}개, 이력 {len(plan.history_records)}개, "
          f"설정 {'있음' if plan.settings_mapping else '없음'}, "
          f"진도 {'있음' if plan.progress_mapping else '없음'}")
    for warning in plan.warnings:
        print(f"[주의] {warning}")

    if dry_run:
        print("[건조 실행] DB에 쓰지 않았습니다.")
        return 0

    if _db_has_data(db_path):
        if not force:
            print(f"[중단] {db_path}에 이미 데이터가 있습니다. 덮어쓰려면 --force를 쓰세요.")
            return 1
        backup = f"{db_path}.bak-{datetime.now():%Y%m%d%H%M%S}"
        shutil.copy2(db_path, backup)
        os.remove(db_path)
        print(f"[백업] 기존 DB를 {backup}로 옮겼습니다.")

    apply_plan(plan, db_path)
    after = count_db(db_path)

    ok = _matches(plan, after)
    print(f"[DB] 단어 {after['words']}개, 이력 {after['history']}개 기록")
    print("[검증] 통과" if ok else "[검증] 실패: 원본과 DB 값이 다릅니다.")
    return 0 if ok else 2


def main(argv: list[str] | None = None) -> int:
    # Windows 콘솔 기본 코드페이지에서 한글 출력이 깨지지 않도록 UTF-8로 맞춘다
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="CSV·JSON 데이터를 SQLite로 옮긴다 (ADR-014)")
    parser.add_argument("--data-dir", required=True, help="원본 CSV·JSON이 있는 폴더")
    parser.add_argument("--db", required=True, help="만들 SQLite 파일 경로")
    parser.add_argument("--dry-run", action="store_true", help="원본 개수만 출력하고 DB에 쓰지 않는다")
    parser.add_argument("--force", action="store_true", help="DB에 데이터가 있으면 백업 후 다시 만든다")
    args = parser.parse_args(argv)
    return run(args.data_dir, args.db, args.dry_run, args.force)


if __name__ == "__main__":
    sys.exit(main())
