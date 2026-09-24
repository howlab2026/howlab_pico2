# Implementation_20260924_2115.md

## 상세 구현 내역

### 1. 디지털 포트 5종(D16~D20) 하드웨어 매핑 확장
- **파일**: [sensor_manager.py](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/sensor_manager.py)
- **GROVE_PORTS 매핑**:
  - `D16`: Pin 16 (보조 17), `GP16/17`
  - `D17`: Pin 17 (보조 16), `GP17/16`
  - `D18`: Pin 18 (보조 19), `GP18/19`
  - `D19`: Pin 19 (보조 18), `GP19/18`
  - `D20`: Pin 20 (보조 21), `GP20/21`
- **센서 드라이버 및 포트 설정 로직 반영**:
  - 초음파 거리센서, DHT11 온습도, DS18B20 방수온도계, 홀센서의 `available_ports`를 `['D16', 'D17', 'D18', 'D19', 'D20']`로 통일.
  - `configure_port()`에 D17, D19 조건문 추가.
  - `add_custom_sensor()`의 `avail_map['digital']` 및 핀 할당 로직에 D17, D19 추가.
  - `test_read()`의 `pin_map`에 `{'D16': 16, 'D17': 17, 'D18': 18, 'D19': 19, 'D20': 20}` 매핑 추가.

### 2. 웹 UI 및 보드 렌더링 업데이트
- **파일**: [www/index.html](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/www/index.html)
- `renderHardwareBoard()`:
  - `leftKeys = ['SPI0', 'UART0', 'UART1', 'D16', 'D17', 'D18', 'D19', 'D20'];` 로 수정하여 왼쪽 보드 포트 카드에 5개 디지털 포트 모두 렌더링.
- `onNewSensorCatChange()`:
  - `availMap.digital = ['D16', 'D17', 'D18', 'D19', 'D20']` 로 수정.

### 3. 프로젝트 지침서 및 문서 동기화
- [AGENTS.md](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/AGENTS.md): Grove Shield 핀/포트 매핑 테이블에 `D16` ~ `D20` 반영.
- [README.md](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/README.md): 왼쪽 포트 군에 `D16, D17, D18, D19, D20` 반영.

### 4. 검증 결과
- `browser_subagent`를 통해 `http://192.168.4.1/` 접속.
- Section 1의 Grove 보드 왼쪽 포트에 `D16, D17, D18, D19, D20` 5개 포트가 모두 시각적으로 나타남을 확인.
- 디지털 센서 카드의 포트 선택 드롭다운에 5개 포트가 정상 출력되어 실시간 리매핑 가능한 상태임을 확인.
- 캡처 이미지: `digital_ports_verified_1790251901101.png`.
