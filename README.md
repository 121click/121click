# 121click - Trade Document Intelligence

무역 문서(스캔 이미지/PDF)에서 텍스트를 추출하고 문서 내용을 파악하며,
관련 문서를 서로 연결하는 시스템의 기획/구현 저장소입니다.

## 현재 문서
- MVP 설계안(한글): `docs/trade_document_mvp_plan_ko.md`

## 핵심 요구사항
- 문서 원본 보존 저장
- OCR 텍스트 추출 및 DB 저장
- 문서 분류 및 메타데이터(P/N 등) 추출
- EXXELIA 제품 P/N 기준으로 수입수리내역서/COC 연결 검색
- CPU-only vs ChatGPT Plus 모델 성능 비교 평가

## 개발 시작 (실행 가능한 MVP 코드)
- 하이브리드 파이프라인(1차 CPU 규칙 + 저신뢰 시 LLM fallback) 구현: `src/trade_doc_system/`
- 로컬 SQLite 저장소 + 원본파일 저장 + EXXELIA P/N 연결 로직 구현
- 데모 실행:

```bash
python run_demo.py
```

- 테스트 실행:

```bash
python -m unittest discover -s tests -v
```

- 수입수리내역서 필수 항목(1,2,4,6,8,33,35,36,37,38,39) 추출/저장

## 웹 UI 실행

```bash
python web_app.py
```

- 접속: `http://localhost:8000`
- 기능: 파일 업로드, 문서 상세 조회, EXXELIA P/N 검색
- PDF는 텍스트 레이어가 있는 경우 자동 인식(추출)


## 로컬 실행 준비 (사장님용 빠른 시작)

### macOS / Linux
```bash
bash scripts/start_local.sh
```

### Windows (cmd)
```bat
scripts\start_local.bat
```

### 실행 전 점검(선택)
```bash
python scripts/doctor.py
```

위 스크립트는 테스트를 먼저 실행한 뒤, 통과하면 웹 서버를 시작합니다.
