# Implementation_20260924_1840.md

## 상세 구현 내역

### 1. 측정 간격 스마트 스텝 제어 UI & 로직
- **파일**: [index.html](file:///c:/Work/AntiGravity/%ED%95%98%EC%9A%B0%EB%9E%A9%EA%B5%90%EC%8A%B5%EC%86%8C_%ED%94%BC%EC%BD%942W_20260924/www/index.html)
- **UI 구현**:
  - `[-]`, `[+]` 스텝 버튼 추가: Section 4 내 `intervalInput` 양옆 배치.
  - 프리셋 칩 추가: `0.1s`, `0.5s`, `1.0s`, `5.0s` 바로가기 칩 제공.
- **JavaScript 로직**:
  - `stepInterval(delta)`:
    - 증가 시: 현재 값이 1.0초 미만이면 `+0.1s`, 1.0초 이상이면 `+1.0s`.
    - 감소 시: 현재 값이 1.0초 이하이면 `-0.1s` (최소 0.1s), 1.0초 초과이면 `-1.0s` (최소 1.0s).
    - `Math.round(val * 10) / 10` 부동소수점 오차 방지 처리.
  - `onIntervalKeyDown(e)`: 키보드 위/아래 화살표 키(`ArrowUp`, `ArrowDown`) 입력 시 동일하게 스마트 스텝 적용.
  - `onIntervalInputChange()`: 현재 입력값에 따라 `step` 속성을 `0.1` 또는 `1.0`으로 자동 전환.

### 2. 저장 데이터 소수점 자리수 환경 세팅
- **파일**:
  - [index.html](file:///c:/Work/AntiGravity/%ED%95%98%EC%9A%B0%EB%9E%A9%EA%B5%90%EC%8A%B5%EC%86%8C_%ED%94%BC%EC%BD%942W_20260924/www/index.html)
  - [web_server.py](file:///c:/Work/AntiGravity/%ED%95%98%EC%9A%B0%EB%9E%A9%EA%B5%90%EC%8A%B5%EC%86%8C_%ED%94%BC%EC%BD%942W_20260924/web_server.py)
  - [data_logger.py](file:///c:/Work/AntiGravity/%ED%95%98%EC%9A%B0%EB%9E%A9%EA%B5%90%EC%8A%B5%EC%86%8C_%ED%94%BC%EC%BD%942W_20260924/data_logger.py)
- **프론트엔드 연동**:
  - `decimalSelect` 드롭다운 제공:
    - `자동 (기본값, -1)`
    - `정수 (0자리, 0)`
    - `소수점 1자리 (0.1, 1)`
    - `소수점 2자리 (0.01, 2)` (기본 선택)
    - `소수점 3자리 (0.001, 3)`
    - `소수점 4자리 (0.0001, 4)`
  - `startCollect()` 실행 시 `/api/start`의 Body에 `{interval, decimals}` 전송.
  - `startPolling()`에서 실시간 센서 카드 수치에도 선택된 `decimals`를 `val.toFixed(dec)`로 화면 일치화.
- **백엔드 로깅**:
  - `web_server.py`의 `_api_start`에서 `decimals` 수신 후 `data_logger.start(selected, decimals=decimals)` 전달.
  - `data_logger.py`:
    - `self.decimals` 인스턴스 변수 관리.
    - `log(data)` 호출 시 각 센서 측정값을 `fval = float(val); fmt = '{:.' + str(self.decimals) + 'f}'; row += ',' + fmt.format(fval)`로 변환하여 CSV 저장.

### 3. 검증 결과
- 간격 스텝: `0.1s -> 0.2s -> ... -> 0.9s -> 1.0s -> 2.0s -> 3.0s` 및 역방향 감소 정상 동작 확인.
- 소수점 포맷: 1자리 설정 후 `0.5s` 간격으로 수집 테스트 결과, 생성된 CSV(`data/20260924_183647.csv`)에 `33.6`, `36.9`, `37.3` 형태로 완벽하게 기록됨을 HTTP API로 확인.
