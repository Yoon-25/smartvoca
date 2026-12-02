#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-11-04 - smartvoca - 프로그램 시작점: 설정·단어장·진도 로드 후 메인 창 표시
# 파일 위치: src/main.py
# 실행: 프로젝트 루트에서 `python -m src.main`

import sqlite3
import sys

from PyQt6 import QtWidgets

from src.paths import DATA_DIR, DB_FILE, REPORTS_DIR, WORD_FILE
from src.storage import db_state, db_words
from src.storage.instance_lock import AlreadyRunningError, InstanceLock
from src.ui.main_window import MainWindow

SKIP_PREVIEW_COUNT = 5


def main() -> int:
    app = QtWidgets.QApplication(sys.argv)

    # 데스크톱과 웹은 같은 데이터를 쓰므로 동시에 실행하지 않는다 (이슈 #14, ADR-012)
    lock = InstanceLock(DATA_DIR, "데스크톱 버전")
    try:
        lock.acquire()
    except AlreadyRunningError as error:
        QtWidgets.QMessageBox.warning(None, "이미 실행 중", str(error))
        return 1
    try:
        return _run_app(app)
    finally:
        lock.release()


def _run_app(app) -> int:
    # DB를 처음 만들 때 단어장 CSV를 한 번 넣는다 (ADR-014)
    try:
        db_words.seed_words_if_empty(DB_FILE, WORD_FILE)
    except db_words.LegacyDataError as error:
        QtWidgets.QMessageBox.warning(None, "이전 필요", str(error))
        return 1

    settings_result = db_state.load_settings(DB_FILE)
    if settings_result.warnings:
        QtWidgets.QMessageBox.warning(None, "설정 경고", "\n".join(settings_result.warnings))

    words, skipped = _load_word_list()
    progress = db_state.load_progress(DB_FILE)

    window = MainWindow(
        words, settings_result.settings, progress, DB_FILE, REPORTS_DIR, skipped=skipped,
    )
    window.show()
    return app.exec()


def _load_word_list() -> tuple[list, list]:
    try:
        result = db_words.load_words(DB_FILE)
    except sqlite3.Error as error:
        QtWidgets.QMessageBox.warning(None, "단어장 오류", f"데이터베이스를 열지 못해 빈 단어장으로 시작합니다.\n{error}")
        return [], []

    if result.skipped:
        preview = "\n".join(f"{skip.line_no}행: {skip.reason}" for skip in result.skipped[:SKIP_PREVIEW_COUNT])
        QtWidgets.QMessageBox.information(
            None,
            "건너뛴 행",
            f"{len(result.skipped)}개 행을 건너뛰었습니다.\n{preview}",
        )
    return result.words, result.skipped


if __name__ == "__main__":
    sys.exit(main())
