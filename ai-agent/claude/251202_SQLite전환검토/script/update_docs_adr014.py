#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - ADR-014(SQLite 저장소) 반영: 결정 기록, 설계서, 데이터 설계서, 테스트 정의서 갱신 (1회성)
# 파일 위치: ai-agent/claude/251202_SQLite전환검토/script/update_docs_adr014.py

import io
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
DOCS = os.path.join(ROOT, "docs")


def edit(name, pairs):
    path = os.path.join(DOCS, name)
    text = io.open(path, encoding="utf-8").read()
    for old, new in pairs:
        count = text.count(old)
        if count != 1:
            sys.exit(f"[실패] {name}: 찾은 수 {count}: {old[:70]!r}")
        text = text.replace(old, new)
    io.open(path, "w", encoding="utf-8", newline="").write(text)
    print(f"[완료] {name}")


ADR14 = """## ADR-014 저장소: SQLite 단일 파일 (과제 R-06), CSV·JSON은 교환·이전 형식

- **배경**: 과제 요건 R-06은 데이터를 SQLite로 `DB_PATH`에 저장할 것을 요구한다. 현재 저장 방식(단어장 CSV, 진도·설정 JSON, 이력 CSV)은 데스크톱과 웹이 같은 파일을 쓰도록 되어 있었고, 과제 기준에 맞지 않았다. ADR-002(이력·단어장 CSV)와 ADR-003(설정·진도 JSON)의 저장 형식 결정은 이 결정으로 대체된다.
- **대안**
  - A. 웹만 SQLite로 전환하고 데스크톱은 CSV·JSON 유지: 변경 범위는 작지만 저장소가 둘이 되어, 같은 데이터를 두 방식으로 관리해야 한다.
  - B. 데스크톱과 웹 모두 SQLite로 전환하고, CSV·JSON은 불러오기·내보내기와 이전 원본으로만 남긴다 (채택).
  - C. SQLite는 웹 배포에만 쓰고 데스크톱은 그대로 두며, 두 저장소 사이 이전 도구를 계속 유지한다: A와 같은 문제가 남는다.
- **결정**: B안.
  1. 저장 파일은 `DB_PATH` 환경변수로 정하며 기본값은 `data/voca.db`이다. 컨테이너는 `/data/voca.db`를 쓴다.
  2. 테이블은 세 개다: `words`(단어장), `kv`(설정·진도 키-값, 시드 표시 포함), `history`(학습 이력). 세부 열은 데이터 설계서 11절이 정한다.
  3. 단어장 저장은 목록 전체 교체를 한 트랜잭션으로 한다. 저장 전 직전 단어장은 `voca_2000.csv.bak`(CSV)로 백업한다 (ADR-013 유지).
  4. 단어장 시드(CSV → DB)는 DB를 처음 채울 때 한 번만 한다. 시드 표시가 있으면 단어를 모두 지워도 다시 넣지 않는다.
  5. 설정·진도 검증 규칙은 `json_store.py`의 공용 함수를 그대로 쓴다. 허용 범위 밖 값은 기본값으로 바꾸고 경고한다 (데이터 설계서 6.1절).
  6. 보고서(`data/reports/`)는 생성된 결과물이므로 파일로 둔다.
  7. CSV 단어장은 불러오기(초안으로 읽고 저장해야 반영)와 내보내기에만 쓴다. CSV·JSON 기존 데이터는 이전 도구 `storage/migrate_files.py`로 옮긴다. 이전은 `--dry-run`으로 개수를 먼저 확인하고, 기존 DB가 있으면 `--force` 없이는 덮어쓰지 않으며, 옮긴 뒤 값을 다시 읽어 비교한다. 원본 파일은 지우지 않는다.
  8. 스키마 버전은 `PRAGMA user_version`으로 기록한다 (현재 1).
- **결정 근거**
  - 과제 R-06 요건을 충족하고, 저장소가 하나가 되어 잠금·이전 문제가 줄어든다.
  - 단일 파일이라 컨테이너 볼륨 하나로 배포와 백업이 단순하다.
  - Python 표준 라이브러리 `sqlite3`를 쓰므로 설치 패키지가 늘지 않는다.
- **제약**
  - 실제 학습 데이터(진도, 이력, 설정)의 이전은 사용자 확인 후 실행한다. 이 결정만으로는 이전하지 않는다.
  - 데스크톱과 웹은 여전히 동시에 실행하지 않는다 (ADR-012, 실행 잠금 유지). SQLite의 동시 쓰기 보호에 기대지 않는다.
  - 컨테이너는 워커 1개로 운영한다 (ADR-015).
  - 개인 학습 데이터 파일(`data/voca.db*`, 이전 원본)은 `.gitignore`와 `.dockerignore`에서 제외한다.
- **관련 요구사항**: 과제 R-06, ADR-002, ADR-003 (대체됨), ADR-011, ADR-013, ADR-015. 이슈는 별도 없음.

---

"""

# 1. 결정 기록 v1.10
edit("VocaFlashcard_Decision_Records_v1.10_261202.md", [
    ("**버전**: v1.9 (승인, 2026-12-02, ADR-016 추가: 저장소 라이선스 B안)",
     "**버전**: v1.10 (승인, 2026-12-02, ADR-014 추가: SQLite 단일 파일 저장소, R-06)"),
    ("## ADR-015 웹 배포", ADR14 + "## ADR-015 웹 배포"),
    ("| v1.9 | 2026-12-02 | ADR-016(저장소 라이선스: 코드 MIT, 데이터 CC BY-SA 4.0) 추가 및 승인. 이슈 #11 |\n",
     "| v1.9 | 2026-12-02 | ADR-016(저장소 라이선스: 코드 MIT, 데이터 CC BY-SA 4.0) 추가 및 승인. 이슈 #11 |\n"
     "| v1.10 | 2026-12-02 | ADR-014(SQLite 단일 파일 저장소, 과제 R-06) 추가. ADR-002·003의 저장 형식 결정을 대체. 실제 데이터 이전은 사용자 확인 후 |\n"),
])

# 2. 설계서 v1.8
edit("VocaFlashcard_Architecture_Design_v1.8_261202.md", [
    ("**버전**: v1.7 (승인, 2026-12-02, ADR-016 반영: 10절 표 추가)",
     "**버전**: v1.8 (승인, 2026-12-02, ADR-014 반영: SQLite 저장소. 2·6.1·11.5·10절 갱신)"),
    ("`VocaFlashcard_Decision_Records_v1.9_261202.md` (이하 ADR)",
     "`VocaFlashcard_Decision_Records_v1.10_261202.md` (이하 ADR)"),
    ("| 데이터 | CSV (`csv` 표준 모듈), JSON (`json` 표준 모듈) | ADR-002, ADR-003 |",
     "| 데이터 | SQLite (`sqlite3` 표준 모듈, 파일은 `DB_PATH`, 기본 `data/voca.db`). CSV는 불러오기·내보내기, JSON은 이전 원본 | ADR-014 (ADR-002, ADR-003 대체) |"),
    ("CSV/JSON 읽기·쓰기, 임시 파일 교체", "SQLite 읽기·쓰기, CSV 불러오기·내보내기, 임시 파일 교체"),
    ("| 모듈 | 함수 | 입력 | 출력 | 실패 시 |\n|------|------|------|------|---------|\n",
     "| 모듈 | 함수 | 입력 | 출력 | 실패 시 |\n|------|------|------|------|---------|\n"
     "| `storage/database.py` | `connect(db_path: str) -> sqlite3.Connection` | DB 경로 | 연결 (스키마 생성, `user_version` 기록) | 폴더 없으면 만든다 (ADR-014) |\n"
     "| `storage/db_words.py` | `load_words(db_path)`, `save_words(db_path, words)`, `save_words_with_backup(db_path, words)`, `seed_words_if_empty(db_path, csv_path)`, `mark_seeded(db_path)` | DB 경로, 단어 목록 | `LoadResult`, 백업 경로 | 저장은 한 트랜잭션. 시드는 한 번만 (ADR-014) |\n"
     "| `storage/db_state.py` | `load_settings(db_path)`, `save_settings(db_path, settings)`, `load_progress(db_path)`, `save_progress(db_path, progress)` | DB 경로 | 설정, 진도 | 검증은 `json_store`의 공용 규칙과 같다 |\n"
     "| `storage/db_history.py` | `append_records(db_path, records)`, `read_history(db_path)`, `read_records(db_path)` | DB 경로, 기록 | `HistoryLoad`, 기록 목록 | DB에는 형식 오류 행이 없다 (저장 시 검사) |\n"
     "| `storage/migrate_files.py` | `main(argv)` | 원본 폴더, DB 경로, `--dry-run`, `--force` | 종료 코드 | 원본은 바꾸지 않는다. 검증 실패 시 2 |\n"),
    ("### 6.2 서비스 계층",
     "CSV·JSON 함수(`word_csv.py`, `history_csv.py`, `json_store.py`의 파일 함수)는 불러오기·내보내기와 이전 도구의 입력으로만 쓴다 (ADR-014). `json_store.py`의 `*_from_mapping`, `*_to_mapping` 함수는 DB 저장도 함께 쓴다.\n\n### 6.2 서비스 계층"),
    ("- 데스크톱과 웹은 같은 `data/` 파일(단어장, 설정, 진도, 이력, 보고서)을 쓴다.",
     "- 데스크톱과 웹은 같은 DB 파일(`DB_PATH`, 기본 `data/voca.db`)의 단어장, 설정, 진도, 이력을 쓴다. 보고서는 `data/reports/` 파일이다 (ADR-014)."),
    ("| ADR-015 | 웹 배포: 학교 서버 Docker 컨테이너 (과제 요건) | 확정 (Decision Records v1.8) |",
     "| ADR-014 | 저장소: SQLite 단일 파일 (과제 R-06), CSV·JSON은 교환·이전 형식 | 확정 (Decision Records v1.10) |\n"
     "| ADR-015 | 웹 배포: 학교 서버 Docker 컨테이너 (과제 요건) | 확정 (Decision Records v1.8) |"),
    ("| v1.7 | 2026-12-02 | ADR-016 반영 (저장소 라이선스)",
     "| v1.8 | 2026-12-02 | ADR-014 반영 (SQLite 저장소): 2절 데이터, 6.1절 DB 모듈 추가, 6.2절 CSV·JSON 역할, 10절 ADR-014, 11.5절 DB 공유 |\n"
     "| v1.7 | 2026-12-02 | ADR-016 반영 (저장소 라이선스)"),
])

# 3. 데이터 설계서 v1.1 (CSV·JSON 명세는 교환·이전 형식으로 남기고, DB 스키마 절을 추가)
data_design_path = os.path.join(DOCS, "VocaFlashcard_Data_Design_v1.1_261202.md")
text = io.open(data_design_path, encoding="utf-8").read()
text = text.replace("**버전**: v1.0 (승인, 2026-10-28)",
                    "**버전**: v1.1 (승인, 2026-12-02, SQLite 저장 구조 추가: 11절, ADR-014)", 1)
text = text.rstrip("\n") + """

## 11. SQLite 저장 구조 (v1.1 추가, ADR-014)

앱의 저장 파일은 `DB_PATH`(기본 `data/voca.db`) 하나다. 아래 1~6절의 CSV·JSON 규격은 **불러오기·내보내기 형식**과 **이전 원본**의 규격으로 남는다.

### 11.1 테이블

| 테이블 | 열 | 내용 | 이전 원본 |
|--------|----|------|-----------|
| `words` | `idx` (INTEGER, PK, 0부터 순서), `english` (TEXT), `pos` (TEXT), `meanings` (TEXT, 뜻을 `/`로 이어 씀) | 단어장. 번호는 `idx + 1`로 계산한다 | `voca_2000.csv` (2장) |
| `kv` | `name` (TEXT, PK), `value` (TEXT, JSON 문자열) | 설정 키 4개, 진도 키 2개(`current_day`, `last_study_date`), 시드 표시 `words_seeded` | `settings.json` (6장), `progress.json` (4장) |
| `history` | `id` (INTEGER, PK, 자동 증가), `timestamp` (TEXT, `YYYY-MM-DD HH:MM:SS`), `activity`, `session_id`, `english`, `direction`, `question_type`, `correct` | 학습 이력. 열 의미는 5장과 같다 | `study_history.csv` (5장) |

### 11.2 규칙

- 단어 키(`key`)는 2.4절에서 정한 대로 영단어를 소문자로 바꾼 값이며, DB에는 따로 저장하지 않고 읽을 때 계산한다.
- 단어장 저장은 목록 전체를 한 트랜잭션으로 바꾼다. 저장 전에 직전 단어장을 `voca_2000.csv.bak`(CSV)로 백업한다 (ADR-013). 기존 단어가 없으면 백업을 만들지 않는다.
- 시드는 DB를 처음 채울 때 한 번만 한다. `words_seeded` 표시가 있으면 단어를 모두 지워도 CSV로 다시 채우지 않는다 (ADR-014).
- 설정과 진도의 허용 범위와 기본값은 6.1절과 4장과 같다. 범위 밖 값은 기본값으로 바꾸고 경고한다.
- 이력은 저장 전에 5.3절의 검사를 거친다. DB에는 형식이 맞는 행만 들어가므로 읽을 때 무시한 행 수는 0이다.
- 스키마 버전은 `PRAGMA user_version`으로 기록한다 (현재 1).
- 보고서(8장)는 DB에 넣지 않고 `data/reports/` 파일로 둔다.

### 11.3 이전 (CSV·JSON → DB)

- 도구: `python -m src.storage.migrate_files --data-dir data --db data/voca.db [--dry-run] [--force]`
- `--dry-run`은 원본 개수와 경고만 보여 주고 아무것도 쓰지 않는다.
- DB에 데이터가 이미 있으면 `--force`가 없는 한 중단한다. `--force`를 쓰면 기존 DB를 `voca.db.bak-<시각>`으로 옮긴 뒤 다시 만든다.
- 깨진 JSON은 옮기지 않고 기본값을 쓴다. 원본 파일은 이름을 바꾸거나 지우지 않는다.
- 옮긴 뒤 DB 값을 다시 읽어 원본 검증 결과와 비교한다. 다르면 종료 코드 2를 돌려준다.
- 실제 학습 데이터 이전은 사용자 확인 후 실행한다.

### 11.4 개인정보와 보관

- `data/voca.db*`(DB, 저널, 백업)와 이전 원본(`settings.json`, `progress.json`, `study_history.csv`)은 `.gitignore`와 `.dockerignore`에서 제외한다.
- 단어장 시드(`data/voca_2000.csv`)만 커밋 대상이다.
"""
io.open(data_design_path, "w", encoding="utf-8", newline="").write(text)
print("[완료] VocaFlashcard_Data_Design_v1.1_261202.md")

# 4. 테스트 정의서 v1.6
edit("VocaFlashcard_Test_Specification_v1.6_261202.md", [
    ("**버전**: v1.5 (승인, 2026-12-02, 기준 문서 버전 갱신: 설계서 v1.7, 결정 기록 v1.9. 테스트 변경 없음)",
     "**버전**: v1.6 (승인, 2026-12-02, SQLite 저장소 테스트 추가 (ADR-014). 실행 204개 OK)"),
    ("`VocaFlashcard_Architecture_Design_v1.7_261202.md`", "`VocaFlashcard_Architecture_Design_v1.8_261202.md`"),
    ("| v1.5 | 2026-12-02 | 기준 문서 참조를 설계서 v1.7로 갱신. 테스트 항목 변경 없음 |\n",
     "| v1.6 | 2026-12-02 | SQLite 저장소 테스트 추가 (ADR-014): 부록 B. 웹·데스크톱 테스트를 DB 기준으로 갱신. 실행 결과 204개 OK |\n"
     "| v1.5 | 2026-12-02 | 기준 문서 참조를 설계서 v1.7로 갱신. 테스트 항목 변경 없음 |\n"),
])
test_spec_path = os.path.join(DOCS, "VocaFlashcard_Test_Specification_v1.6_261202.md")
text = io.open(test_spec_path, encoding="utf-8").read().rstrip("\n")
text += """

---

## 부록 B. SQLite 저장소 테스트 (v1.6 추가, ADR-014)

| 파일 | 클래스 | 테스트 수 | 확인 내용 |
|------|--------|-----------|-----------|
| `tests/test_db_storage.py` | `SchemaTest` | 1 | DB 폴더 생성, 테이블과 `user_version` |
| | `WordStoreTest` | 5 | 단어장 왕복, 전체 교체, 시드 1회 규칙, CSV 없을 때 시드 안 함, CSV 백업 위치 |
| | `SettingsAndProgressTest` | 4 | 기본값, 설정 왕복, 범위 밖 값 경고, 진도 왕복 |
| | `HistoryStoreTest` | 2 | 이력 순서 보존, 빈 DB |
| `tests/test_migrate_files.py` | `MigrateFilesTest` | 5 | 건조 실행, 전체 이전과 검증, 기존 DB 덮어쓰기 거부, `--force` 백업, 깨진 JSON 보존 |
| `tests/test_wsgi.py` | `WsgiBuildTest` | 3 신규·변경 | 첫 실행 시드(DB), 볼륨 CSV 시드, 빈 DB 재시드 금지 |
| `tests/test_word_list_flow.py` | `WordListDbSaveTest` | 3 | DB 저장과 CSV 백업, CSV 불러오기는 초안, 변경 취소는 DB에서 다시 읽기 |
| `tests/test_word_editor.py` | `BackupSaveTest` | 2 (변경) | DB 저장 백업 경로(CSV) |

- 기존 웹·데스크톱 테스트(`test_web_app`, `test_ui_smoke`, `test_word_editing_flow`, `test_report_flow`, `test_shortcuts`, `test_settings_dialog`)는 저장 경로를 DB로 바꿨다. 검증하는 흐름은 그대로다.
- 실행 결과: 전체 204개 OK (v1.5의 183개에서 21개 증가).
"""
io.open(test_spec_path, "w", encoding="utf-8", newline="").write(text + "\n")
print("[완료] VocaFlashcard_Test_Specification_v1.6_261202.md")
