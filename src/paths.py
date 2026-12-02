#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 2026-12-02 - smartvoca - 데스크톱·웹이 함께 쓰는 데이터 경로 상수 (아키텍처 설계서 6.3절, ADR-014)
# 파일 위치: src/paths.py

import os

# 경로 상수는 이 파일에만 둔다 (아키텍처 설계서 6.3절)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 배포 환경(컨테이너)에서는 DATA_DIR 환경변수로 영속 볼륨 경로를 준다 (과제 배포 요건)
DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(BASE_DIR, "data")
# 단어장, 설정, 진도, 이력을 담는 SQLite 파일 (과제 R-06, ADR-014). DB_PATH로 바꿀 수 있다
DB_FILE = os.environ.get("DB_PATH") or os.path.join(DATA_DIR, "voca.db")
# 처음 한 번만 DB에 넣는 단어장 CSV (DB가 비었을 때). 불러오기 기본 위치이기도 하다
WORD_FILE = os.path.join(DATA_DIR, "voca_2000.csv")
REPORTS_DIR = os.path.join(DATA_DIR, "reports")
