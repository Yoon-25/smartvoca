#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - 웹 테스트를 SQLite 저장 구조에 맞추는 1회성 편집 스크립트 (ADR-014)
# 파일 위치: ai-agent/claude/251202_SQLite전환검토/script/update_test_web_app.py

import io
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
PATH = os.path.join(ROOT, "tests", "test_web_app.py")


def must_replace(text, old, new, expected=1):
    count = text.count(old)
    if count != expected:
        sys.exit(f"[실패] 찾은 수 {count}, 기대 {expected}: {old[:70]!r}")
    return text.replace(old, new)


text = io.open(PATH, encoding="utf-8").read()

text = must_replace(
    text,
    "from src.storage.json_store import load_progress\n"
    "from src.storage.word_csv import load_words\n"
    "from src.storage.history_csv import read_records\n",
    "from src.models.settings import Settings\n"
    "from src.storage import db_state, db_words, word_csv\n"
    "from src.storage.db_history import read_records\n"
    "from src.storage.db_state import load_progress\n",
)

text = must_replace(
    text,
    '''        self.paths = WebPaths(
            word_file=os.path.join(root, "voca.csv"),
            settings_file=os.path.join(root, "settings.json"),
            progress_file=os.path.join(root, "progress.json"),
            history_file=os.path.join(root, "study_history.csv"),
            reports_dir=os.path.join(root, "reports"),
        )
        _write_word_file(self.paths.word_file)
        with open(self.paths.settings_file, "w", encoding="utf-8") as settings_file:
            json.dump(SAMPLE_SETTINGS, settings_file)
''',
    '''        self.paths = WebPaths(
            db_file=os.path.join(root, "voca.db"),
            draft_file=os.path.join(root, "voca_2000.csv.draft"),
            reports_dir=os.path.join(root, "reports"),
        )
        seed_csv = os.path.join(root, "seed.csv")
        _write_word_file(seed_csv)
        db_words.seed_words_if_empty(self.paths.db_file, seed_csv)
        db_state.save_settings(self.paths.db_file, Settings(**SAMPLE_SETTINGS))
''',
)

text = must_replace(
    text,
    "SAMPLE_SETTINGS = {\"words_per_day\": 10, \"prev_review_ratio\": 0.0, \"wrong_review_ratio\": 0.0,\n"
    "                   \"default_question_count\": 5}\n",
    "SAMPLE_SETTINGS = {\"words_per_day\": 10, \"prev_review_ratio\": 0.0, \"wrong_review_ratio\": 0.0,\n"
    "                   \"default_question_count\": 5}\n",
)

text = must_replace(
    text,
    "    def _file_word_count(self) -> int:\n        return len(load_words(self.paths.word_file).words)\n",
    "    def _file_word_count(self) -> int:\n        return len(db_words.load_words(self.paths.db_file).words)\n",
)

# 가져오기 헬퍼는 기반 클래스에 한 번만 둔다
text = must_replace(
    text,
    "        self.client = self.app.test_client()\n\n\nclass HomeAndWordsTest(WebTestBase):\n",
    "        self.client = self.app.test_client()\n\n"
    "    def _import_csv_for_test(self, csv_text: str):\n"
    "        return self.client.post(\n"
    "            \"/words/import\",\n"
    "            data={\"file\": (io.BytesIO(csv_text.encode(\"utf-8\")), \"new.csv\")},\n"
    "            content_type=\"multipart/form-data\",\n"
    "        )\n\n\nclass HomeAndWordsTest(WebTestBase):\n",
)

# 건너뛴 행: 파일에 잘못된 행을 덧붙이던 방식 대신 CSV 불러오기로 재현한다
text = must_replace(
    text,
    '''    def test_REQ002_words_page_lists_skipped_rows(self):
        with open(self.paths.word_file, "a", encoding="utf-8", newline="") as word_file:
            word_file.write("13,,명사,빈칸\\n")
        controller = StudyController.load(self.paths)
        client = create_app(self.paths, controller=controller).test_client()
        text = client.get("/words").get_data(as_text=True)
        self.assertIn("건너뛴 행 (1개)", text)
        self.assertIn("빈 칸", text)
''',
    '''    def test_REQ002_words_page_lists_skipped_rows(self):
        self._import_csv_for_test("번호,영단어,품사,뜻\\n1,ant,명사,개미\\n2,,명사,빈칸\\n")
        text = self.client.get("/words").get_data(as_text=True)
        self.assertIn("건너뛴 행 (1개)", text)
        self.assertIn("빈 칸", text)
''',
)

text = must_replace(
    text,
    '''    def test_ADR013_skipped_rows_warn_before_save(self):
        with open(self.paths.word_file, "a", encoding="utf-8", newline="") as word_file:
            word_file.write("13,,명사,빈칸\\n")
        self.controller = StudyController.load(self.paths)
        self.app = create_app(self.paths, controller=self.controller)
        client = self.app.test_client()

        client.post("/words/apple/delete", data={})
        client.post("/words/save", data={})
        self.assertEqual(self._file_word_count(), 12)
        client.post("/words/save", data={"confirm_change": "1"})
        self.assertEqual(self._file_word_count(), 11)
''',
    '''    def test_ADR013_skipped_rows_warn_before_save(self):
        self._import_csv_for_test("번호,영단어,품사,뜻\\n1,ant,명사,개미\\n2,,명사,빈칸\\n")
        self.client.post("/words/save", data={})
        self.assertEqual(self._file_word_count(), 12)
        self.client.post("/words/save", data={"confirm_change": "1"})
        self.assertEqual(self._file_word_count(), 1)
''',
)

text = must_replace(
    text,
    '''    def _draft_path(self) -> str:
        return self.paths.word_file + ".draft"
''',
    '''    def _draft_path(self) -> str:
        return self.paths.draft_file
''',
)

# 백업은 CSV 파일이다 (DB 옆 voca_2000.csv.bak)
text = must_replace(
    text,
    'load_words(self.paths.word_file + ".bak")',
    'word_csv.load_words(db_words.backup_path_for(self.paths.db_file))',
)
text = must_replace(
    text,
    'os.path.exists(self.paths.word_file + ".bak")',
    'os.path.exists(db_words.backup_path_for(self.paths.db_file))',
)
text = must_replace(
    text,
    'load_words(self._draft_path())',
    'word_csv.load_words(self._draft_path())',
    expected=text.count('load_words(self._draft_path())') or 0,
) if text.count("load_words(self._draft_path())") else text

text, hits = re.subn(r"(?<![\w.])load_words\(self\.paths\.word_file\)", "db_words.load_words(self.paths.db_file)", text)
print(f"[정보] load_words(paths.word_file) 치환 {hits}곳")

io.open(PATH, "w", encoding="utf-8", newline="").write(text)
print("[완료] tests/test_web_app.py")
