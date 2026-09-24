# Implementation Report - 새 센서 추가, 이력 삭제 수정, 피코 파일 매니저/에디터 구현
> 작성일시: 2026-09-24 17:05 (KST)

## 1. 구현 완료 상세 내역

### 1) 새 센서 동적 추가 (Custom Sensor Builder) 및 실시간 값 테스트
- **파일**: [sensor_manager.py](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/sensor_manager.py), [web_server.py](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/web_server.py), [www/index.html](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/www/index.html)
- **주요 기능**:
  - 대시보드 상단에 **`➕ 새 센서 추가`** 버튼 구현 및 모달 창 제공.
  - 센서 이름, 단위, 통신방식(아날로그, 디지털, I2C, UART), 쉴드 연결 포트 선택 기능.
  - **`⚡ 값 읽어보기` (테스트 읽기)** 버튼:
    - **아날로그(A0~A2)**: 즉시 ADC 16비트 Raw 값 및 변환 전압(V) 실시간 측정/표시
    - **디지털(D16, D18, D20)**: GPIO 입력 상태(High: 1 / Low: 0) 실시간 측정/표시
    - **I2C(I2C0, I2C1)**: I2C 버스를 스캔하여 응답하는 디바이스의 16진수 I2C 주소(예: `0x76`, `0x23` 등) 실시간 감지/표시
    - **UART(UART0, UART1)**: 직렬 포트 상태 및 수신 바이트 수 표시
  - 등록 완료 시 실시간 센서 카드 및 차트 모니터링 목록에 즉시 반영되며, 필요 시 삭제 가능.

### 2) 실험 이력 CSV 삭제 버그 수정
- **파일**: [web_server.py](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/web_server.py), [www/index.html](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/www/index.html)
- **원인 및 수정**:
  - 기존 웹 서버의 `delete_file` 라우트에서 쿼리스트링 파라미터 처리 및 경로 구분자 매칭 이슈로 인해 404/500 에러 발생.
  - JSON 페이로드(`{"filename": "..."}`) 및 쿼리 파라미터(`?filename=...`)를 모두 수용하도록 핸들러를 보강하고, `uos.remove()` 및 예외 처리를 철저히 보완.
  - 브라우저 서브에이전트 실사 테스트로 이력 파일 삭제 동작 검증 완료.

### 3) Pico 파일 탐색기 & 웹 에디터 (Web IDE) 구현
- **파일**: [web_server.py](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/web_server.py), [www/index.html](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/www/index.html)
- **주요 기능**:
  - 화면 하단에 2열 구성의 **`📁 Raspberry Pi Pico 파일 탐색기 & 웹 에디터`** 섹션 신설.
  - **좌측 파일 트리**:
    - 루트(`/`) 및 하위 디렉토리(`data/`, `www/` 등)를 폴더 아이콘과 함께 직관적으로 탐색.
    - 파일 크기 및 파일명 표시.
  - **우측 텍스트 뷰어 & 코드 에디터**:
    - `.py`, `.html`, `.css`, `.js`, `.json`, `.csv`, `.txt`, `.md` 등 텍스트 파일 선택 시 웹 상에서 즉각 로드.
    - 소스 코드 및 설정 파일(예: `secrets.py`, 센서 코드 등)을 브라우저에서 직접 수정하고 **`💾 피코에 저장하기`** 버튼으로 실시간 반영.
    - MicroPython 메모리 한계를 고려하여 JSON 응답을 512바이트 청크 스트리밍 방식으로 안정적으로 전송하도록 설계.

### 4) 실기기(COM8) 동기화 및 검증
- 수정된 `sensor_manager.py`, `web_server.py`, `www/index.html` 파일을 `mpremote`를 통해 피코 2W 플래시 메모리에 업로드.
- `main.py` 백그라운드 구동 후 브라우저 서브에이전트로 모달, 센서 테스트 읽기, CSV 삭제, 파일 브라우저 및 에디터 로드 정상 작동 실사 검증 완료.
