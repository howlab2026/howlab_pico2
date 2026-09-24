# Implementation Report - CSV 파일 로컬 컴퓨터 다운로드 기능 완전 해결
> 작성일시: 2026-09-24 18:00 (KST)

## 1. 문제 분석 및 원인
- **기존 방식의 한계**:
  - 기존 `<a href="/api/file/...csv?format=csv" download>CSV 받기</a>` 태그는 브라우저(특히 Chrome, Edge, 모바일 브라우저) 설정에 따라:
    1. 파일로 다운로드되지 않고 브라우저 탭 화면에 raw CSV 텍스트로 바로 열리거나,
    2. 로컬 IP(HTTP) 상에서 자동 다운로드가 무반응으로 차단되는 문제 발생.
  - 마이크로파이썬 서버 헤더가 `text/csv`로 전송되어 브라우저가 화면 표시용 텍스트 문서로 인식할 가능성 존재.

## 2. 해결 및 구현 내용
1. **자바스크립트 Blob 기반 강제 파일 다운로드 도입 ([www/index.html](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/www/index.html))**:
   - `downloadCsvFile(filename)` 구현:
     - `fetch()`로 피코 서버로부터 데이터를 바이트 스트림으로 수신.
     - `Blob` 생성 및 `window.URL.createObjectURL(blob)`로 임시 객체 URL 생성.
     - 가상 `<a>` 요소에 `download="${filename}"`을 지정하여 프로그래밍 방식으로 `click()` 호출.
     - 사용자 브라우저가 **로컬 컴퓨터의 `다운로드` 폴더에 실제 파일로 즉각 저장**하도록 강제.
     - `[filename] PC 다운로드 완료!` 토스트 알림을 즉시 띄워 성공 여부 피드백 제공.
2. **웹 에디터 상단 `📥 PC 다운로드` 버튼 신설 ([www/index.html](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/www/index.html))**:
   - `downloadCurrentFile()` 구현:
     - 파일 탐색기에서 선택된 파일(`.py`, `.html`, `.csv` 등)의 내용을 언제든지 버튼 클릭 한 번으로 사용자 로컬 PC에 텍스트 파일로 저장할 수 있도록 구현.
3. **피코 백엔드 다운로드 스트리밍 헤더 보강 ([web_server.py](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/web_server.py), [data_logger.py](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/data_logger.py))**:
   - `Content-Type: application/octet-stream` 바이너리 스트리밍 지정.
   - `Content-Disposition: attachment; filename="{filename}"` 적용.
   - `Access-Control-Allow-Origin: *` 및 `Access-Control-Expose-Headers` 추가.
   - `read_file_chunked()` 바이너리(`rb`) 모드 읽기 및 다중 후보 경로 탐색 보강.

## 3. 실기기(COM8) 동기화 및 브라우저 검증
- 피코 2W에 `data_logger.py`, `web_server.py`, `www/index.html` 업로드 및 서버 재기동.
- 브라우저 서브에이전트 검증:
  - `📥 CSV 받기` 버튼 클릭 시 `[20260924_174659.csv] 로컬 컴퓨터로 다운로드 완료` 정상 작동 확인 (`csv_download_toast_confirm_1790240163458.png`).
  - 파일 탐색기에서 `20260924_174659.csv` 열람 후 에디터 상단의 `📥 PC 다운로드` 버튼 노출 및 다운로드 기능 동작 확인 (`file_editor_pc_download_1790240244281.png`).
