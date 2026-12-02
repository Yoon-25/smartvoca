#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - SQLite 저장 계층 테스트: 단어장, 설정·진도, 이력, 시드 1회 규칙 (ADR-014, 과제 R-06)
# 파일 위치: tests/test_db_storage.py

import os
import sqlite3
import tempfile
import unittest
from datetime import date, datetime

from src.models.history_record import ACTIVITY_MEMORIZE, ACTIVITY_QUIZ, HistoryRecord
from src.models.progress import Progress
from src.models.settings import Settings
from src.models.word import Word
from src.storage import db_history, db_state, db_words, word_csv
from src.storage.database import SCHEMA_VERSION, connect


def _words(*english_words: str) -> list[Word]:
    return [
        Word(key=w.lower(), english=w, pos="명사", meanings=["해", "연도"] if i == 0 else ["뜻"], index=i)
        for i, w in enumerate(english_words)
    ]


class DatabaseBase(unittest.TestCase):

    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.dir = temp_dir.name
        self.db_path = os.path.join(self.dir, "sub", "voca.db")  # 폴더가 없어도 만든다

    def _write_raw(self, name: str, value: str):
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("INSERT OR REPLACE INTO kv (name, value) VALUES (?, ?)", (name, value))
            conn.commit()
        finally:
            conn.close()


class SchemaTest(DatabaseBase):

    def test_ADR014_connect_creates_folder_tables_and_version(self):
        conn = connect(self.db_path)
        try:
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            version = conn.execute("PRAGMA user_version").fetchone()[0]
        finally:
            conn.close()
        self.assertTrue({"words", "kv", "history"} <= tables)
        self.assertEqual(version, SCHEMA_VERSION)


class WordStoreTest(DatabaseBase):

    def test_REQ001_words_round_trip_keeps_order_and_meanings(self):
        db_words.save_words(self.db_path, _words("apple", "Book"))
        loaded = db_words.load_words(self.db_path)
        self.assertEqual(loaded.skipped, [])
        self.assertEqual([w.english for w in loaded.words], ["apple", "Book"])
        self.assertEqual([w.key for w in loaded.words], ["apple", "book"])
        self.assertEqual(loaded.words[0].meanings, ["해", "연도"])
        self.assertEqual([w.index for w in loaded.words], [0, 1])

    def test_REQ002_save_replaces_all_words(self):
        db_words.save_words(self.db_path, _words("a1", "b2", "c3"))
        db_words.save_words(self.db_path, _words("only"))
        self.assertEqual([w.english for w in db_words.load_words(self.db_path).words], ["only"])

    def test_ADR014_seed_runs_once_even_after_all_words_are_deleted(self):
        seed_csv = os.path.join(self.dir, "seed.csv")
        with open(seed_csv, "w", encoding="utf-8", newline="") as csv_file:
            csv_file.write("번호,영단어,품사,뜻\n1,seed1,명사,씨앗\n2,seed2,명사,씨앗2\n")

        self.assertEqual(db_words.seed_words_if_empty(self.db_path, seed_csv), 2)
        self.assertEqual(db_words.seed_words_if_empty(self.db_path, seed_csv), 0)

        db_words.save_words(self.db_path, [])
        self.assertEqual(db_words.seed_words_if_empty(self.db_path, seed_csv), 0)
        self.assertEqual(db_words.load_words(self.db_path).words, [])

    def test_ADR014_legacy_progress_is_imported_on_first_creation(self):
        seed_csv = os.path.join(self.dir, "seed.csv")
        with open(seed_csv, "w", encoding="utf-8", newline="") as csv_file:
            csv_file.write("번호,영단어,품사,뜻\n1,seed1,명사,씨앗\n")
        folder = os.path.dirname(self.db_path)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "progress.json"), "w", encoding="utf-8") as legacy:
            legacy.write('{"current_day": 3}')

        self.assertEqual(db_words.seed_words_if_empty(self.db_path, seed_csv), 1)
        self.assertEqual(db_state.load_progress(self.db_path).current_day, 3)
        self.assertEqual([w.english for w in db_words.load_words(self.db_path).words], ["seed1"])
        self.assertTrue(os.path.exists(os.path.join(folder, "progress.json")))

    def test_ADR014_legacy_word_csv_and_history_are_imported_automatically(self):
        folder = os.path.dirname(self.db_path)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "voca_2000.csv"), "w", encoding="utf-8", newline="") as csv_file:
            csv_file.write("번호,영단어,품사,뜻\n1,old1,명사,옛뜻\n2,old2,명사,옛뜻2\n")
        with open(os.path.join(folder, "study_history.csv"), "w", encoding="utf-8", newline="") as history_file:
            history_file.write("일시,활동,세션ID,영단어,출제방향,유형,정답여부\n"
                               "2026-11-18 09:00:00,암기,,old1,암기,암기,\n")

        db_words.seed_words_if_empty(self.db_path, os.path.join(folder, "voca_2000.csv"))
        self.assertEqual([w.english for w in db_words.load_words(self.db_path).words], ["old1", "old2"])
        self.assertEqual(len(db_history.read_records(self.db_path)), 1)
        self.assertTrue(os.path.exists(os.path.join(folder, "study_history.csv")))

    def test_ADR014_seed_is_skipped_when_csv_is_missing(self):
        self.assertEqual(db_words.seed_words_if_empty(self.db_path, os.path.join(self.dir, "none.csv")), 0)

    def test_ADR013_backup_is_csv_next_to_database(self):
        db_words.save_words(self.db_path, _words("a1"))
        backup = db_words.save_words_with_backup(self.db_path, _words("b2"))
        self.assertEqual(backup, db_words.backup_path_for(self.db_path))
        self.assertEqual([w.english for w in word_csv.load_words(backup).words], ["a1"])


class SettingsAndProgressTest(DatabaseBase):

    def test_REQ005_settings_default_when_nothing_is_saved(self):
        result = db_state.load_settings(self.db_path)
        self.assertEqual(result.settings, Settings())
        self.assertEqual(result.warnings, [])

    def test_REQ005_settings_round_trip(self):
        saved = Settings(words_per_day=30, prev_review_ratio=0.25, wrong_review_ratio=0.1, default_question_count=12)
        db_state.save_settings(self.db_path, saved)
        self.assertEqual(db_state.load_settings(self.db_path).settings, saved)

    def test_REQ005_out_of_range_value_falls_back_with_warning(self):
        db_state.save_settings(self.db_path, Settings())
        self._write_raw("words_per_day", "500")
        result = db_state.load_settings(self.db_path)
        self.assertEqual(result.settings.words_per_day, Settings().words_per_day)
        self.assertTrue(any("words_per_day" in warning for warning in result.warnings))

    def test_REQ006_progress_default_and_round_trip(self):
        self.assertEqual(db_state.load_progress(self.db_path), Progress())
        saved = Progress(current_day=4, last_study_date=date(2026, 12, 1))
        db_state.save_progress(self.db_path, saved)
        self.assertEqual(db_state.load_progress(self.db_path), saved)


class HistoryStoreTest(DatabaseBase):

    def test_REQ010_history_appends_in_order(self):
        first = HistoryRecord(timestamp=datetime(2026, 11, 18, 9, 0, 0), activity=ACTIVITY_MEMORIZE, english="apple",
                              direction="암기", question_type="암기")
        second = HistoryRecord(timestamp=datetime(2026, 11, 18, 9, 5, 0), activity=ACTIVITY_QUIZ, english="book",
                               session_id="S1", direction="영→한", question_type="단답형", correct="O")
        db_history.append_records(self.db_path, [first])
        db_history.append_records(self.db_path, [second])

        loaded = db_history.read_history(self.db_path)
        self.assertEqual(loaded.skipped, 0)
        self.assertEqual(loaded.records, [first, second])

    def test_REQ010_empty_database_has_no_history(self):
        self.assertEqual(db_history.read_records(self.db_path), [])


if __name__ == "__main__":
    unittest.main()
