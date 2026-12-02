#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - 데스크톱 테스트를 SQLite 저장 구조에 맞추는 1회성 편집 스크립트 (ADR-014)
# 파일 위치: ai-agent/claude/251202_SQLite전환검토/script/update_desktop_tests.py

import io
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))


def load(rel):
    return io.open(os.path.join(ROOT, rel), encoding="utf-8").read()


def save(rel, text):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(text)
    print(f"[완료] {rel}")


def rep(text, old, new, expected=1, label=""):
    count = text.count(old)
    if count != expected:
        sys.exit(f"[실패] {label} 찾은 수 {count}, 기대 {expected}: {old[:70]!r}")
    return text.replace(old, new)


def rx(text, pattern, repl, label=""):
    text, hits = re.subn(pattern, repl, text)
    if hits == 0:
        sys.exit(f"[실패] {label} 패턴 없음: {pattern}")
    return text


# ---------- test_report_flow.py ----------
rel = "tests/test_report_flow.py"
t = load(rel)
t = rep(t, "from src.ui.main_window import MainWindow  # noqa: E402\n",
        "from datetime import datetime  # noqa: E402\n"
        "from src.models.history_record import ACTIVITY_MEMORIZE, HistoryRecord  # noqa: E402\n"
        "from src.storage.db_history import append_records  # noqa: E402\n"
        "from src.ui.main_window import MainWindow  # noqa: E402\n", label=rel)
t = rep(t, '''        self.history_path = os.path.join(self._temp_dir.name, "study_history.csv")
        self.reports_dir''', '''        self.db_path = os.path.join(self._temp_dir.name, "voca.db")
        self.reports_dir''', label=rel)
t = rep(t, '''            os.path.join(self._temp_dir.name, "progress.json"), self.history_path, self.reports_dir,''',
        '''            self.db_path, self.reports_dir,''', label=rel)
t = rep(t, '''        with open(self.history_path, "w", encoding="utf-8", newline="") as history_file:
            history_file.write("일시,활동,세션ID,영단어,출제방향,유형,정답여부\\n")
            history_file.write("2026-11-17 09:00:00,암기,,apple,암기,암기,\\n")
            history_file.write("깨진 행\\n")
''', '''        append_records(self.db_path, [
            HistoryRecord(timestamp=datetime(2026, 11, 17, 9, 0, 0), activity=ACTIVITY_MEMORIZE,
                          english="apple", direction="암기", question_type="암기"),
        ])
''', label=rel)
t = rep(t, '''        self.assertIn("무시한 이력 행: 1개", preview)
''', "", label=rel)
t = rep(t, "import os\n", "import os\n", label=rel)
save(rel, t)

# ---------- test_settings_dialog.py ----------
rel = "tests/test_settings_dialog.py"
t = load(rel)
t = rep(t, "from src.storage.json_store import load_settings  # noqa: E402",
        "from src.storage.db_state import load_settings  # noqa: E402", label=rel)
t = rep(t, '''        self.settings_path = os.path.join(self.dir, "settings.json")
        self.window = MainWindow(make_words(50), Settings(), Progress(),
                                 os.path.join(self.dir, "p.json"), os.path.join(self.dir, "h.csv"),
                                 os.path.join(self.dir, "reports"), settings_path=self.settings_path)''',
        '''        self.settings_path = os.path.join(self.dir, "voca.db")
        self.window = MainWindow(make_words(50), Settings(), Progress(), self.settings_path,
                                 os.path.join(self.dir, "reports"))''', label=rel)
t = rep(t, "        self.assertFalse(os.path.exists(self.settings_path))",
        "        self.assertEqual(load_settings(self.settings_path).settings, Settings())", label=rel)
save(rel, t)

# ---------- test_shortcuts.py ----------
rel = "tests/test_shortcuts.py"
t = load(rel)
t = rep(t, "from src.storage.history_csv import read_records  # noqa", "from src.storage.db_history import read_records  # noqa",
        label=rel)
t = rx(t, r'os\.path\.join\(self\._temp_dir\.name, "p\.json"\),\s*', "", label=rel)
t = t.replace('"h.csv"', '"voca.db"')
t = rep(t, '''        self.history_path = os.path.join(self._temp_dir.name, "voca.db")''',
        '''        self.history_path = os.path.join(self._temp_dir.name, "voca.db")''', label=rel) if 'self.history_path = os.path.join(self._temp_dir.name, "voca.db")' in t else t
save(rel, t)

# ---------- test_ui_smoke.py ----------
rel = "tests/test_ui_smoke.py"
t = load(rel)
t = rep(t, "from src.storage.history_csv import read_records", "from src.storage.db_history import read_records", label=rel) if "from src.storage.history_csv import read_records" in t else t
t = rep(t, "from src.storage.json_store import load_progress", "from src.storage.db_state import load_progress", label=rel)
t = rep(t, 'self.progress_path = os.path.join(self._temp_dir.name, "progress.json")',
        'self.progress_path = os.path.join(self._temp_dir.name, "voca.db")', expected=2, label=rel)
t = rep(t, 'self.history_path = os.path.join(self._temp_dir.name, "study_history.csv")',
        'self.history_path = self.progress_path', expected=2, label=rel)
t = rep(t, ", self.progress_path, self.history_path)", ", self.progress_path)", expected=2, label=rel)
save(rel, t)

# ---------- test_word_editing_flow.py ----------
rel = "tests/test_word_editing_flow.py"
t = load(rel)
t = rep(t, "from src.storage.word_csv import BACKUP_SUFFIX, load_words, save_words  # noqa: E402",
        "from src.storage import db_words, word_csv  # noqa: E402", label=rel)
t = rep(t, 'self.path = os.path.join(self.dir, "voca.csv")', 'self.path = os.path.join(self.dir, "voca.db")', label=rel)
t = rep(t, "        save_words(self.path, make_words(3))", "        db_words.save_words(self.path, make_words(3))", label=rel)
t = rep(t, "        words = load_words(self.path).words\n        view = WordListView(words, [], self.path, busy_check=lambda: busy)",
        "        words = db_words.load_words(self.path).words\n        view = WordListView(words, [], self.path, busy_check=lambda: busy)", label=rel) if \
    "        words = load_words(self.path).words\n        view = WordListView(words, [], self.path, busy_check=lambda: busy)" in t else t
t = t.replace("load_words(self.path + BACKUP_SUFFIX)", "word_csv.load_words(db_words.backup_path_for(self.path))")
t = t.replace("            saved = view._save_to(self.path)", "            saved = view._save_to_db()")
t = t.replace("        saved = view._save_to(self.path)", "        saved = view._save_to_db()")
t = rx(t, r"(?<![\w.])load_words\(self\.path\)", "db_words.load_words(self.path)", label=rel)
save(rel, t)

# ---------- test_word_list_flow.py ----------
rel = "tests/test_word_list_flow.py"
t = load(rel)
t = rep(t, "from src.storage.word_csv import load_words  # noqa: E402",
        "from src.storage import db_words, word_csv  # noqa: E402", label=rel)
t = t.replace("load_words(path).words", "word_csv.load_words(path).words")
t = t.replace("load_words(path).words[0]", "word_csv.load_words(path).words[0]")
t = rep(t, 'mock.patch("src.ui.word_list_view.save_words_with_backup", side_effect=OSError("disk full"))',
        'mock.patch("src.storage.word_csv.save_words", side_effect=OSError("disk full"))', label=rel)
t = rep(t, '''        with mock.patch.object(QtWidgets.QFileDialog, "getOpenFileName", return_value=(path, "")):
            view._on_load_clicked()''', '''        with mock.patch.object(QtWidgets.QFileDialog, "getOpenFileName", return_value=(path, "")), \\
                mock.patch.object(QtWidgets.QMessageBox, "information"):
            view._on_load_clicked()''', label=rel)
t = rep(t, '''        with mock.patch.object(QtWidgets.QFileDialog, "getOpenFileName", return_value=(path, "")):
            window._word_list_view._on_load_clicked()''', '''        with mock.patch.object(QtWidgets.QFileDialog, "getOpenFileName", return_value=(path, "")), \\
                mock.patch.object(QtWidgets.QMessageBox, "information"):
            window._word_list_view._on_load_clicked()''', label=rel)
t = rep(t, '''        window = MainWindow(make_words(2), Settings(), Progress(),
                            os.path.join(self.dir, "p.json"), os.path.join(self.dir, "h.csv"),
                            os.path.join(self.dir, "reports"))''', '''        window = MainWindow(make_words(2), Settings(), Progress(),
                            os.path.join(self.dir, "voca.db"), os.path.join(self.dir, "reports"))''', label=rel)
t = rep(t, '''

if __name__ == "__main__":''', '''

class WordListDbSaveTest(unittest.TestCase):
    """저장은 DB에 쓰고, CSV 불러오기는 초안으로만 읽는다 (ADR-014)."""

    @classmethod
    def setUpClass(cls):
        cls._app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.dir = temp_dir.name
        self.db_path = os.path.join(self.dir, "voca.db")
        db_words.save_words(self.db_path, make_words(3))

    def _view(self) -> WordListView:
        view = WordListView(db_words.load_words(self.db_path).words, [], self.db_path)
        self.addCleanup(view.deleteLater)
        return view

    def test_REQ002_save_writes_database_and_keeps_csv_backup(self):
        view = self._view()
        view.delete_entry("w0")
        with mock.patch.object(QtWidgets.QMessageBox, "question", return_value=QtWidgets.QMessageBox.StandardButton.Yes), \\
                mock.patch.object(QtWidgets.QMessageBox, "information"):
            self.assertTrue(view._save_to_db())
        self.assertEqual(len(db_words.load_words(self.db_path).words), 2)
        backup = db_words.backup_path_for(self.db_path)
        self.assertEqual(len(word_csv.load_words(backup).words), 3)

    def test_REQ002_csv_import_is_a_draft_until_saved(self):
        csv_path = os.path.join(self.dir, "new.csv")
        with open(csv_path, "w", encoding="utf-8", newline="") as csv_file:
            csv_file.write(HEADER + "1,new1,명사,새뜻\\n")
        view = self._view()
        with mock.patch.object(QtWidgets.QMessageBox, "information"):
            view._reload_csv(csv_path)
        self.assertTrue(view.has_unsaved_changes())
        self.assertEqual(len(db_words.load_words(self.db_path).words), 3)
        with mock.patch.object(QtWidgets.QMessageBox, "question", return_value=QtWidgets.QMessageBox.StandardButton.Yes), \\
                mock.patch.object(QtWidgets.QMessageBox, "information"):
            view._save_to_db()
        self.assertEqual([w.english for w in db_words.load_words(self.db_path).words], ["new1"])

    def test_REQ002_discard_reloads_database(self):
        view = self._view()
        view.delete_entry("w0")
        with mock.patch.object(QtWidgets.QMessageBox, "question", return_value=QtWidgets.QMessageBox.StandardButton.Yes):
            view._on_discard_clicked()
        self.assertEqual(len(view.words), 3)
        self.assertFalse(view.has_unsaved_changes())


if __name__ == "__main__":''', label=rel)
save(rel, t)
print("[끝]")
