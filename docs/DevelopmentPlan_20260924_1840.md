# DevelopmentPlan_20260924_1840.md

## 완료된 계획 (Completed)
- [x] **실험데이터 환경세팅 소수점 자릿수 드롭다운 추가**:
  - `www/index.html`: `decimalSelect` 항목 추가 (자동, 정수, 1자리, 2자리, 3자리, 4자리).
  - `web_server.py`: `/api/start` 파라미터로 `decimals` 수신.
  - `data_logger.py`: CSV 저장 시 각 센서 열에 지정된 소수점 자리수 포맷팅 적용.
  - `www/index.html`: 실시간 센서 카드 수치에도 동일 소수점 포맷팅 적용.
- [x] **측정 간격 스마트 스텝 제어 UI 및 로직 추가**:
  - `www/index.html`: `[-]`, `[+]` 스텝 버튼 및 `0.1s`, `0.5s`, `1.0s`, `5.0s` 프리셋 칩 추가.
  - 1초 이하는 0.1초 단위, 1초 초과는 1초 단위로 증감되도록 `stepInterval` 및 키보드 화살표 이벤트 처리.
- [x] **라즈베리파이 피코 2W 배포 및 검증**:
  - `data_logger.py`, `web_server.py`, `www/index.html` 피코 2W로 전송 완료.
  - `main.py` 백그라운드 구동 후 브라우저 테스트 및 실제 CSV 파일 생성/소수점 포맷 검증 완료.

## 향후 확장 계획 (Future Work)
- 센서별로 소수점 자릿수를 개별 지정할 수 있는 옵션(예: 온도는 1자리, 아날로그 전압은 3자리 등) 추가 검토.
- CSV 헤더에 측정 단위 및 센서 메타데이터를 포함할 수 있는 옵션 제공.
