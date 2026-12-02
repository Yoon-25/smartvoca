#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - 데스크톱 UI 모듈을 SQLite 저장 함수로 바꾸는 1회성 편집 스크립트 (ADR-014)
# 파일 위치: ai-agent/claude/251202_SQLite전환검토/script/apply_desktop_sqlite.py

import io
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))


def edit(rel_path, pairs, regex_pairs=()):
    path = os.path.join(ROOT, rel_path)
    text = io.open(path, encoding="utf-8").read()
    for old, new, expected in pairs:
        count = text.count(old)
        if count != expected:
            sys.exit(f"[실패] {rel_path}: 찾은 수 {count}, 기대 {expected}: {old[:60]!r}")
        text = text.replace(old, new)
    for pattern, replacement in regex_pairs:
        text, hits = re.subn(pattern, replacement, text)
        if hits == 0:
            sys.exit(f"[실패] {rel_path}: 패턴 없음 {pattern}")
    io.open(path, "w", encoding="utf-8", newline="").write(text)
    print(f"[완료] {rel_path}")


# 암기·시험 화면: 이력 경로 인자 이름만 db_path로 바꾸고 SQLite 함수를 쓴다
for view in ("src/ui/memorize_view.py", "src/ui/quiz_view.py"):
    edit(
        view,
        [("from src.storage.history_csv import append_records", "from src.storage.db_history import append_records", 1)],
        [(r"\bhistory_path\b", "db_path"), (r"\b_history_path\b", "_db_path")],
    )

# 메인 창: 경로 세 개 대신 DB 경로 하나
edit(
    "src/ui/main_window.py",
    [
        ("from src.storage.history_csv import read_history, read_records",
         "from src.storage.db_history import read_history, read_records", 1),
        ("from src.storage.json_store import save_progress, save_settings",
         "from src.storage.db_state import save_progress, save_settings", 1),
        (
            "    def __init__(self, words: list[Word], settings: Settings, progress: Progress,\n"
            "                 progress_path: str, history_path: str, reports_dir: str | None = None,\n"
            "                 word_file_path: str = \"\", skipped: list | None = None,\n"
            "                 settings_path: str | None = None, parent=None):",
            "    def __init__(self, words: list[Word], settings: Settings, progress: Progress,\n"
            "                 db_path: str, reports_dir: str | None = None,\n"
            "                 skipped: list | None = None, parent=None):",
            1,
        ),
        (
            "        self._progress_path = progress_path\n"
            "        self._history_path = history_path\n"
            "        # 보고서 폴더를 생략하면 이력 파일 옆의 reports 폴더를 쓴다 (데이터 설계서 8절)\n"
            "        self._reports_dir = reports_dir or os.path.join(os.path.dirname(os.path.abspath(history_path)), \"reports\")\n"
            "        self._word_file_path = word_file_path\n"
            "        # 설정 파일을 생략하면 이력 파일 옆의 settings.json을 쓴다\n"
            "        self._settings_path = settings_path or os.path.join(os.path.dirname(os.path.abspath(history_path)), \"settings.json\")\n",
            "        self._db_path = db_path\n"
            "        # 보고서 폴더를 생략하면 DB 파일 옆의 reports 폴더를 쓴다 (데이터 설계서 8절)\n"
            "        self._reports_dir = reports_dir or os.path.join(os.path.dirname(os.path.abspath(db_path)), \"reports\")\n",
            1,
        ),
        ("self._word_file_path = path", "self._db_path = path", 1),
        ("self._words, self._skipped, self._word_file_path, busy_check=self._is_in_progress,",
         "self._words, self._skipped, self._db_path, busy_check=self._is_in_progress,", 1),
    ],
    [(r"\bself\._(history_path|progress_path|settings_path|word_file_path)\b", "self._db_path")],
)

# 단어 목록 화면: DB가 작업 저장소. CSV는 불러오기(초안)와 내보내기로만 쓴다
edit(
    "src/ui/word_list_view.py",
    [
        ("from src.storage.word_csv import LoadResult, SkipInfo, WordFileError, load_words, save_words_with_backup",
         "import sqlite3\n\nfrom src.storage import db_words, word_csv\nfrom src.storage.word_csv import SkipInfo, WordFileError", 1),
        ("        self._saved_keys = [word.key for word in words]  # 파일에 있는 키 순서 (일차 구성 변경 판정)",
         "        self._saved_keys = [word.key for word in words]  # DB에 있는 키 순서 (일차 구성 변경 판정)", 1),
        ("            warnings.append(f\"건너뛴 행 {len(self._skipped)}개는 저장하면 파일에서 사라집니다. 직전 파일은 .bak으로 남습니다.\")",
         "            warnings.append(f\"건너뛴 행 {len(self._skipped)}개는 저장하면 사라집니다. 직전 단어장은 .bak 파일로 남습니다.\")", 1),
        ("        self._save_to(self._file_path)\n", "        self._save_to_db()\n", 1),
        (
            "    def _on_save_as_clicked(self):\n"
            "        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, \"단어장 저장\", DEFAULT_SAVE_NAME, \"CSV 파일 (*.csv)\")\n"
            "        if path:\n"
            "            self._save_to(path)\n"
            "\n"
            "    def _save_to(self, path: str) -> bool:\n"
            "        if not self._words:\n"
            "            self._warn(\"저장\", \"저장할 단어가 없습니다.\")\n"
            "            return False\n"
            "        try:\n"
            "            self._check_not_busy()\n"
            "        except RuntimeError as error:\n"
            "            self._warn(\"저장\", str(error))\n"
            "            return False\n"
            "        if not path:\n"
            "            return False\n",
            "    def _on_save_as_clicked(self):\n"
            "        \"\"\"CSV 파일로 내보낸다. DB의 단어장은 바뀌지 않는다 (DB 저장은 저장 버튼).\"\"\"\n"
            "        if not self._words:\n"
            "            self._warn(\"내보내기\", \"내보낼 단어가 없습니다.\")\n"
            "            return\n"
            "        path, _ = QtWidgets.QFileDialog.getSaveFileName(self, \"단어장 내보내기\", DEFAULT_SAVE_NAME, \"CSV 파일 (*.csv)\")\n"
            "        if not path:\n"
            "            return\n"
            "        try:\n"
            "            word_csv.save_words(path, self._words)\n"
            "        except OSError as error:\n"
            "            self._warn(\"내보내기 실패\", f\"파일을 쓰지 못했습니다. (원인: {error})\")\n"
            "            return\n"
            "        QtWidgets.QMessageBox.information(\n"
            "            self, \"내보내기\", f\"{len(self._words):,}개 단어를 CSV로 내보냈습니다.\\n{path}\\n(DB 저장은 저장 버튼으로 합니다.)\"\n"
            "        )\n"
            "\n"
            "    def _save_to_db(self) -> bool:\n"
            "        if not self._words:\n"
            "            self._warn(\"저장\", \"저장할 단어가 없습니다.\")\n"
            "            return False\n"
            "        try:\n"
            "            self._check_not_busy()\n"
            "        except RuntimeError as error:\n"
            "            self._warn(\"저장\", str(error))\n"
            "            return False\n",
            1,
        ),
        (
            "            backup = save_words_with_backup(path, self._words)\n"
            "        except OSError as error:\n"
            "            self._warn(\"저장 실패\", f\"파일을 저장하지 못했습니다. 기존 파일은 그대로 있습니다. (원인: {error})\")\n"
            "            return False\n"
            "\n"
            "        self._file_path = path\n",
            "            backup = db_words.save_words_with_backup(self._file_path, self._words)\n"
            "        except (OSError, sqlite3.Error) as error:\n"
            "            self._warn(\"저장 실패\", f\"단어장을 저장하지 못했습니다. 기존 단어장은 그대로 있습니다. (원인: {error})\")\n"
            "            return False\n"
            "\n",
            1,
        ),
        (
            "        message = f\"{len(self._words):,}개 단어를 저장했습니다.\\n{path}\"\n"
            "        if backup:\n"
            "            message += f\"\\n직전 파일은 {backup}에 남겼습니다.\"",
            "        message = f\"{len(self._words):,}개 단어를 데이터베이스에 저장했습니다.\"\n"
            "        if backup:\n"
            "            message += f\"\\n직전 단어장은 {backup}에 남겼습니다.\"",
            1,
        ),
        (
            "        if answer == QtWidgets.QMessageBox.StandardButton.Yes and self._file_path:\n"
            "            self._reload(self._file_path)",
            "        if answer == QtWidgets.QMessageBox.StandardButton.Yes:\n"
            "            self._reload_db()",
            1,
        ),
        (
            "    def _reload(self, path: str):\n"
            "        \"\"\"파일을 읽어 초안을 바꾼다. 실패하면 현재 단어장을 그대로 둔다.\"\"\"\n"
            "        try:\n"
            "            self._check_not_busy()\n"
            "            result: LoadResult = load_words(path)",
            "    def _reload_csv(self, path: str):\n"
            "        \"\"\"CSV를 읽어 초안으로 바꾼다. DB에 반영하려면 저장을 눌러야 한다. 실패하면 현재 단어장을 그대로 둔다.\"\"\"\n"
            "        try:\n"
            "            self._check_not_busy()\n"
            "            result = word_csv.load_words(path)",
            1,
        ),
        (
            "        self._words = result.words\n"
            "        self._skipped = result.skipped\n"
            "        self._file_path = path\n"
            "        self._saved_keys = [word.key for word in result.words]\n"
            "        self._dirty = False\n"
            "        self._search.clear()\n"
            "        self._render()\n",
            "        self._words = result.words\n"
            "        self._skipped = result.skipped\n"
            "        self._dirty = True\n"
            "        self._search.clear()\n"
            "        self._render()\n"
            "        QtWidgets.QMessageBox.information(\n"
            "            self, \"불러오기\", \"CSV를 초안으로 읽었습니다. 저장을 눌러야 데이터베이스에 반영됩니다.\"\n"
            "        )\n"
            "\n"
            "    def _reload_db(self):\n"
            "        \"\"\"DB에 저장된 단어장으로 초안을 되돌린다 (변경 취소).\"\"\"\n"
            "        try:\n"
            "            self._check_not_busy()\n"
            "            result = db_words.load_words(self._file_path)\n"
            "        except RuntimeError as error:\n"
            "            self._warn(\"단어장 오류\", str(error))\n"
            "            return\n"
            "        except sqlite3.Error as error:\n"
            "            self._warn(\"단어장 오류\", f\"데이터베이스를 읽지 못해 현재 단어장을 유지합니다.\\n{error}\")\n"
            "            return\n"
            "\n"
            "        self._words = result.words\n"
            "        self._skipped = []\n"
            "        self._saved_keys = [word.key for word in result.words]\n"
            "        self._dirty = False\n"
            "        self._search.clear()\n"
            "        self._render()\n",
            1,
        ),
        ("            self._reload(path)\n", "            self._reload_csv(path)\n", 1),
    ],
)
