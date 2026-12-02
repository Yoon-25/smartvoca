#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - CSV·JSON → SQLite 이전 도구 테스트: 건조 실행, 검증, 중복 방지, 깨진 JSON 보존 (ADR-014)
# 파일 위치: tests/test_migrate_files.py

import contextlib
import io
import json
import os
import tempfile
import unittest

from src.storage import db_history, db_state, db_words
from src.storage.migrate_files import main

WORD_CSV = "번호,영단어,품사,뜻\n1,apple,명사,사과\n2,book,명사,책/서적\n3,,명사,빈칸\n"
HISTORY_CSV = (
    "일시,활동,세션ID,영단어,출제방향,유형,정답여부\n"
    "2026-11-18 09:00:00,암기,,apple,암기,암기,\n"
    "2026-11-18 09:05:00,시험,S1,book,영→한,단답형,O\n"
    "잘못된 일시,암기,,cat,암기,암기,\n"
)


def _run(argv: list[str]) -> int:
    with contextlib.redirect_stdout(io.StringIO()):
        return main(argv)


class MigrateFilesTest(unittest.TestCase):

    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.data_dir = os.path.join(temp_dir.name, "data")
        self.db_path = os.path.join(self.data_dir, "voca.db")
        os.makedirs(self.data_dir)
        self._write("voca_2000.csv", WORD_CSV)
        self._write("study_history.csv", HISTORY_CSV)
        self._write("settings.json", json.dumps({"words_per_day": 25, "prev_review_ratio": 0.3,
                                                 "wrong_review_ratio": 0.1, "default_question_count": 8}))
        self._write("progress.json", json.dumps({"current_day": 3, "last_study_date": "2026-11-20"}))

    def _write(self, name: str, text: str):
        with open(os.path.join(self.data_dir, name), "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def test_ADR014_dry_run_writes_nothing(self):
        self.assertEqual(_run(["--data-dir", self.data_dir, "--db", self.db_path, "--dry-run"]), 0)
        self.assertFalse(os.path.exists(self.db_path))

    def test_ADR014_migration_copies_every_store_and_verifies(self):
        self.assertEqual(_run(["--data-dir", self.data_dir, "--db", self.db_path]), 0)

        # 단어장 행 3개 중 빈 칸 행 1개는 검증에서 빠진다
        self.assertEqual([w.english for w in db_words.load_words(self.db_path).words], ["apple", "book"])
        self.assertEqual(db_words.load_words(self.db_path).words[1].meanings, ["책", "서적"])
        history = db_history.read_history(self.db_path).records
        self.assertEqual([r.english for r in history], ["apple", "book"])
        self.assertEqual(db_state.load_settings(self.db_path).settings.words_per_day, 25)
        self.assertEqual(db_state.load_progress(self.db_path).current_day, 3)

    def test_ADR014_refuses_to_overwrite_existing_database(self):
        self.assertEqual(_run(["--data-dir", self.data_dir, "--db", self.db_path]), 0)
        self.assertEqual(_run(["--data-dir", self.data_dir, "--db", self.db_path]), 1)
        self.assertEqual(len(db_history.read_records(self.db_path)), 2)

    def test_ADR014_force_backs_up_existing_database_first(self):
        self.assertEqual(_run(["--data-dir", self.data_dir, "--db", self.db_path]), 0)
        self.assertEqual(_run(["--data-dir", self.data_dir, "--db", self.db_path, "--force"]), 0)
        backups = [name for name in os.listdir(self.data_dir) if name.startswith("voca.db.bak-")]
        self.assertEqual(len(backups), 1)
        self.assertEqual(len(db_history.read_records(self.db_path)), 2)

    def test_ADR014_broken_json_is_left_in_place_and_defaults_are_used(self):
        self._write("settings.json", "{깨진 json")
        self.assertEqual(_run(["--data-dir", self.data_dir, "--db", self.db_path]), 0)
        self.assertTrue(os.path.exists(os.path.join(self.data_dir, "settings.json")))
        self.assertFalse(os.path.exists(os.path.join(self.data_dir, "settings.json.bak")))
        self.assertEqual(db_state.load_settings(self.db_path).settings.words_per_day, 20)


if __name__ == "__main__":
    unittest.main()
