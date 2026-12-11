# 🤖 AGENTS.md - AI 에이전트 작업 및 협업 가이드

> **본 문서는 모든 AI 코딩 어시스턴트(Claude, GPT, Gemini 등)가 프로젝트의 하드웨어 스펙, 시스템 아키텍처, 네트워크 구성, 배포 절차 및 코딩 컨벤션을 즉각 이해하고 오류 없이 일관된 작업을 수행할 수 있도록 작성된 종합 지침서입니다.**

---

## 1. 프로젝트 개요 & 미션

- **프로젝트 명**: 하우랩교습소 라즈베리파이 피코 2W 과학실험 센서 플랫폼
- **목적**: 피코 2W와 Seeed Studio Grove Shield를 결합하여 별도의 PC 소프트웨어 설치 없이 자체 Wi-Fi AP 및 웹 브라우저(`http://192.168.4.1/`)를 통해 수분·수위 포함 24종 과학실험 센서의 실시간 시각화, IF-THEN 자동 제어, CSV 로깅, 파일 편집 및 액추에이터 제어를 수행하는 v3.0 MBL 시스템.
- **핵심 철학**:
  - **자립형(Standalone)**: 공유기나 인터넷 연결 없이 피코 2W 단독으로 AP 및 웹서버 구동.
  - **안정성(Zero-Crash)**: 메모리(RAM ~400KB) 제한적인 MicroPython 환경에서 GC 최적화 및 비동기(asyncio) 처리.
  - **직관적 UX**: 실시간 Canvas 차트, 원터치 스마트 측정간격(0.1s/1.0s), 소수점 자릿수 세팅, 웹 내장 파일 탐색기 & 에디터 제공.

---

## 2. 하드웨어 및 네트워크 환경 규격

### 2.1 하드웨어 사양
- **MCU**: Raspberry Pi Pico 2W (RP2350, 무선 칩 CYW43439)
- **실행 환경**: MicroPython 최신 펌웨어
- **연결 포트**: `COM8` (Windows 호스트 PC와 USB 시리얼 연결)
- **확장 쉴드**: **Seeed Studio Grove Shield for Pi Pico v1.0**

### 2.2 Grove Shield 핀/포트 매핑 규격 (★매우 중요)
새로운 센서를 추가하거나 핀을 변경할 때는 반드시 아래의 Grove Shield 물리 포트 규격을 준수해야 합니다:

| 방향 | Grove 포트명 | 신호 핀 (Pin 1) | 보조 핀 (Pin 2) | 주 용도 |
| :--- | :--- | :--- | :--- | :--- |
| **왼쪽** | `SPI0` | GP19 (MOSI) | GP16 (MISO), GP18 (SCK) | SPI 통신 장치, 디스플레이 |
| **왼쪽** | `UART0` | GP0 (TX) | GP1 (RX) | 시리얼 통신 센서, GPS |
| **왼쪽** | `UART1` | GP4 (TX) | GP5 (RX) | 시리얼 통신 장치 |
| **왼쪽** | `D16` | GP16 | GP17 | 디지털 GPIO (초음파, 버튼, 릴레이) |
| **왼쪽** | `D17` | GP17 | GP16 | 디지털 GPIO (인체감지 PIR, 진동, 터치) |
| **왼쪽** | `D18` | GP18 | GP19 | 디지털 GPIO (DHT11, 부저) |
| **왼쪽** | `D19` | GP19 | GP18 | 디지털 GPIO (DS18B20 수온계) |
| **왼쪽** | `D20` | GP20 | GP21 | 디지털 GPIO (홀센서, 불꽃센서) |
| **오른쪽**| `I2C0` | GP8 (SDA) | GP9 (SCL) | I2C 디지털 센서 (OLED, 온습도) |
| **오른쪽**| `I2C1` | GP6 (SDA) | GP7 (SCL) | I2C 보조 센서 |
| **오른쪽**| `A0` | GP26 (ADC0) | - | 아날로그 센서 (Crowtail pH, CdS 조도) |
| **오른쪽**| `A1` | GP27 (ADC1) | - | 아날로그 센서 (토양 수분, 수질 TDS, 서미스터) |
| **오른쪽**| `A2` | GP28 (ADC2) | - | 아날로그 센서 (수위 감지, 심박 Pulse, 사운드) |

### 2.3 네트워크 및 통신 규격 (★필독)
- **네트워크 모드 (`secrets.py` `'mode'`)**: `'ap'`(단독 AP, 기본값) / `'sta'`(교실 공유기) / `'auto'`(공유기 우선, 실패 시 AP 전환)
- **단독 Wi-Fi AP SSID**: `howlab_mbl_ap001` *(20대 교실 구분: `_ap001` ~ `_ap020`)*
- **단독 Wi-Fi AP 비밀번호**: `asdfqwer11!!`
- **피코 AP IP**: **`192.168.4.1`** (서브넷 마스크: `255.255.255.0`)
- **교실 공유기(STA) SSID / PW**: `howlab_mbl` / `asdfqwer11!!` (게이트웨이: `192.168.0.1`)
- **웹 서버 포트**: `80` (`host='0.0.0.0'` 바인딩)
- **주의사항**:
  - 단독 AP 모드에서는 피코 2W가 클라이언트에게 `192.168.4.x` DHCP IP를 발급하므로, 호스트 기기의 Wi-Fi가 **`howlab_mbl_ap001`**에 연결되어 있어야 `http://192.168.4.1/` 통신이 가능합니다.
  - 공유기(STA) 모드에서는 교실 공유기 **`howlab_mbl`**에 연결된 상태에서 피코에 할당된 `192.168.0.x` IP로 접속합니다.

---

## 3. 소프트웨어 아키텍처 및 파일 구조

```text
├── main.py              # 시스템 엔트리포인트 (AP/STA/AUTO 활성화, LED 점멸, 비동기 웹서버 기동)
├── secrets.py           # 네트워크 설정 (AP SSID/PW, STA 공유기 설정)
├── drivers.py           # 실물 하드웨어 저메모리 드라이버 (BH1750, BMP280, VL53L0X, ILI9341)
├── actuator_manager.py  # 출력 장치 4종 제어 (부저, 10mm LED, Maker Drive 모터, TFT LCD)
├── sensor_manager.py    # 24종 센서 클래스(수분·수위 포함), 2점 보정, Grove 핀 매핑, 시뮬레이션 폴백
├── data_logger.py       # CSV 파일 생성, 실시간 로깅, 소수점 자릿수 포맷팅(self.decimals)
├── web_server.py        # MicroPython asyncio HTTP 서버, IF-THEN 자동화 규칙 엔진 및 IDE 보호
├── index.html           # GitHub Pages 데모용 루트 동기화 본
├── www/
│   └── index.html       # v3.0 반응형 게임화 웹 대시보드 (CSS/JS 내장 원파일 SPA)
├── data/                # 측정된 실험 결과 CSV 파일 저장 디렉토리
└── docs/                # 작업 히스토리 및 개발 문서 (AGENTS, Implementation, Scratchpad, DevelopmentPlan)
```

### 핵심 모듈별 주요 역할 및 주의점:
1. **`sensor_manager.py`**:
   - 실물 센서 미연결 시 시스템이 다운되지 않도록 안전한 기본값/시뮬레이션 값을 반환하는 fallback 루틴 필수 유지.
   - `add_custom_sensor()`: 아날로그, 디지털, I2C, UART 방식 센서 동적 등록.
   - `test_read()`: 모달 창에서 센서 등록 전 즉시 센서값을 읽어보는 API 지원.
2. **`data_logger.py`**:
   - `start(sensor_ids, decimals=None)`: `decimals` 수신 시 인스턴스에 저장(`self.decimals`).
   - `log(data)`: 각 센서 측정값을 `{:.<decimals>f}`로 포맷팅하여 CSV에 기록 (`decimals >= 0`일 때).
   - 타임스탬프 기반 파일명(`YYYYMMDD_HHMMSS.csv`) 자동 생성.
3. **`web_server.py`**:
   - 비동기 소켓 청크 전송 방식을 사용하여 피코의 작은 RAM에서도 파일 전송 가능.
   - 주요 API:
     - `GET /api/sensors/config`: 센서 및 Grove Shield 포트 맵 정보 반환
     - `POST /api/start`: 실험 수집 시작 (`interval`, `decimals` 수신)
     - `POST /api/stop`: 실험 수집 정지
     - `GET /api/data/live`: 실시간 센서 측정값 반환
     - `GET /api/files`: CSV 이력 파일 목록
     - `POST /api/file/delete`: CSV 파일 삭제
     - `GET /api/fs/list`, `GET /api/fs/read`, `POST /api/fs/save`, `POST /api/fs/delete`: Pico 파일 탐색기 및 에디터 API
4. **`www/index.html`**:
   - **스마트 측정간격**: 1초 이하는 0.1초 단위, 1초 초과는 1초 단위로 증감 (`[-]`, `[+]` 및 방향키).
   - **소수점 자릿수 선택**: 드롭다운(`decimalSelect`)을 통해 저장 및 실시간 화면 표시 자릿수 동기화.
   - **CSV 직접 다운로드**: `downloadCsvFile()`에서 피코로부터 텍스트를 받아 Blob 객체를 생성하여 PC 다운로드 폴더로 저장.
   - **Pico IDE 에디터**: 파일 열기, 수정 후 저장, 닫기, PC 다운로드 기능 완비.

---

## 4. 에이전트 작업 및 배포 워크플로우

어떤 에이전트든 코드 수정 후 피코 2W 하드웨어에 반영할 때는 반드시 아래 절차를 따릅니다.

### 4.1 작업 전 실행 중인 프로세스 정리
피코 시리얼 포트(`COM8`)는 한 번에 하나의 프로세스만 점유할 수 있습니다.
```powershell
# 실행 중인 mpremote 또는 백그라운드 태스크 확인 및 종료
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -like "*mpremote*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Start-Sleep -Seconds 1
```

### 4.2 파일 업로드 (`mpremote`)
수정한 파일을 시리얼 포트(`COM8`/`COM9`)를 통해 피코 2W의 플래시 메모리로 복사합니다:
```powershell
mpremote connect COM8 cp secrets.py :secrets.py
mpremote connect COM8 cp drivers.py :drivers.py
mpremote connect COM8 cp actuator_manager.py :actuator_manager.py
mpremote connect COM8 cp sensor_manager.py :sensor_manager.py
mpremote connect COM8 cp data_logger.py :data_logger.py
mpremote connect COM8 cp web_server.py :web_server.py
mpremote connect COM8 cp main.py :main.py
mpremote connect COM8 cp www/index.html :www/index.html
```

### 4.3 서버 백그라운드 구동
```powershell
# 백그라운드 데몬으로 main.py 기동
mpremote connect COM8 exec "import main"
```

### 4.4 구동 상태 확인
```powershell
# HTTP API 상태 응답 검증 (PC가 howlab_mbl_ap001 Wi-Fi에 연결된 상태)
(Invoke-WebRequest -Uri "http://192.168.4.1/api/status" -TimeoutSec 3).Content
```

---

## 5. 필수 작업 규칙 및 문서화 가이드 (Strict Rules)

1. **기존 주석 및 모듈 보존**:
   - 사용자가 명시적으로 삭제를 요청하지 않는 한, 기존 주석과 docstring, 에러 핸들러 및 가상 센서 폴백 로직을 보존해야 합니다.
2. **문서화 4종 세트 작성 규칙**:
   - 모든 유의미한 작업/수정 완료 시, `docs/` 폴더에 작업 시점의 **`YYYYMMDD_HHMM`** 포맷으로 아래 4개 문서를 반드시 생성/최신화합니다:
     1. `docs/AGENTS_YYYYMMDD_HHMM.md`: 작업 개요 및 에이전트 역할 분담
     2. `docs/Implementation_YYYYMMDD_HHMM.md`: 코드 및 UI 변경 상세 내역
     3. `docs/Scratchpad_YYYYMMDD_HHMM.md`: 핵심 아이디어, 트러블슈팅 및 메모
     4. `docs/DevelopmentPlan_YYYYMMDD_HHMM.md`: 완료된 마일스톤 및 향후 계획
3. **사용자 응답 커뮤니케이션 스타일**:
   - 간결하고 명확한 한국어 GitHub 마크다운 형식으로 응답합니다.
   - 코드 파일 및 심볼 언급 시 반드시 clickable 링크(`file:///c:/Work/AntiGravity/비즈니스_모두의%20AI실험실_MBL장치개발_20261211/...`)를 사용합니다.
