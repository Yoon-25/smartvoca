#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - 웹 버전 시작점: 127.0.0.1에서 Flask 서버 실행, 빈 DB에 단어장 시드 (웹 버전, 로컬 전용, ADR-014)
# 파일 위치: src/web/__main__.py
# 실행: 프로젝트 루트에서 `python -m src.web`, 브라우저에서 http://127.0.0.1:5000

import sys
import threading
import webbrowser

from src.paths import DATA_DIR, DB_FILE, REPORTS_DIR, WORD_FILE
from src.storage import db_words
from src.storage.instance_lock import AlreadyRunningError, InstanceLock
from src.web.app import create_app
from src.web.controller import DRAFT_SUFFIX, WebPaths

# 로컬 전용. 외부 네트워크에 열지 않도록 주소를 고정한다 (ADR-012)
HOST = "127.0.0.1"
PORT = 5000
URL = f"http://{HOST}:{PORT}"


def main() -> int:
    # 데스크톱과 웹은 같은 데이터를 쓰므로 동시에 실행하지 않는다 (이슈 #14, ADR-012)
    lock = InstanceLock(DATA_DIR, "웹 버전")
    try:
        lock.acquire()
    except AlreadyRunningError as error:
        print(f"[중단] {error}")
        print(f"이미 실행 중인 웹 서버가 있으면 브라우저에서 {URL} 을 여세요.")
        return 1
    try:
        return _serve()
    finally:
        lock.release()


def _serve() -> int:
    try:
        db_words.seed_words_if_empty(DB_FILE, WORD_FILE)
    except db_words.LegacyDataError as error:
        print(f"[중단] {error}")
        return 1
    paths = WebPaths(
        db_file=DB_FILE,
        draft_file=WORD_FILE + DRAFT_SUFFIX,
        reports_dir=REPORTS_DIR,
    )
    app = create_app(paths)
    controller = app.config["CONTROLLER"]
    print(f"스마트 보카 웹 버전: {URL} (종료: Ctrl+C)")
    # 서버가 뜬 뒤 기본 브라우저에서 처음 화면을 연다 (실패해도 서버는 계속 실행한다)
    threading.Timer(1.5, lambda: webbrowser.open(URL)).start()
    try:
        # debug=False: 디버거 콘솔은 로컬이라도 열지 않는다
        app.run(host=HOST, port=PORT, debug=False)
    finally:
        # 종료할 때 저장하지 않은 변경이 있으면 알린다 (이슈 #13)
        message = controller.unsaved_exit_message()
        if message:
            print(f"\n[경고] {message}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
