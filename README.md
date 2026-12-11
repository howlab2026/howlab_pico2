# 🧪 하우랩 피코2W 과학실험 센서 플랫폼

<div align="center">

![MicroPython](https://img.shields.io/badge/MicroPython-RP2350-2B5B84?style=flat&logo=python&logoColor=white)
![Hardware](https://img.shields.io/badge/Board-Raspberry%20Pi%20Pico%202W-C51A4A?style=flat&logo=raspberrypi&logoColor=white)
![Shield](https://img.shields.io/badge/Shield-Seeed%20Grove%20Shield%20v1.0-00C08B?style=flat)
![License](https://img.shields.io/badge/License-MIT-blue.svg?style=flat)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-00d2ff?style=flat&logo=github&logoColor=white)](https://howlab2026.github.io/howlab_pico2/)

**라즈베리파이 피코 2W & Seeed Grove Shield 기반 실시간 과학실험 데이터 수집, 시각화, CSV 로깅 및 내장 IDE 대시보드**

</div>

---

> 🚀 **웹 브라우저 인터랙티브 라이브 데모 (Live Demo v3.0)**:  
> 실물 피코 보드가 없어도 웹 브라우저에서 수분·수위 포함 **24종 센서** 측정, IF-THEN 자동 제어 규칙, 실시간 통계/정규화 Canvas 차트, CSV 로깅 및 IDE 기능을 즉시 체험할 수 있습니다:  
> **👉 [https://howlab2026.github.io/howlab_pico2/](https://howlab2026.github.io/howlab_pico2/)**

---

## 📌 프로젝트 소개 (Overview)

본 프로젝트는 **라즈베리파이 피코 2W (Raspberry Pi Pico 2W)**와 **Seeed Studio Grove Shield**를 결합하여, 다양한 과학실험 센서를 별도의 납땜이나 브레드보드 없이 직관적으로 연결하고, 실시간으로 측정값을 시각화·저장·분석할 수 있는 **완전 독립형(Standalone) 과학실험 플랫폼**입니다.

PC나 태블릿에 별도의 소프트웨어나 드라이버를 설치할 필요 없이, 피코 2W가 자체 생성하는 Wi-Fi(**`howlab_mbl_ap001`**)에 연결하거나 교실 공유기(**`howlab_mbl`**)를 통해 웹 브라우저(`http://192.168.4.1/`)를 열기만 하면 즉시 모든 센서·액추에이터 제어와 데이터 다운로드가 가능합니다.

---

## 🏛️ 시스템 아키텍처 (Architecture)

```mermaid
flowchart TB
    subgraph Client["📱 사용자 기기 (PC / 태블릿 / 스마트폰)"]
        Browser["🌐 웹 브라우저 (Chrome, Safari, Edge 등)"]
        Dashboard["📊 실시간 Canvas 차트 & 컨트롤 대시보드"]
        Explorer["📁 피코 파일 탐색기 & IDE 에디터"]
        Browser --> Dashboard
        Browser --> Explorer
    end

    subgraph Pico2W["⚡ Raspberry Pi Pico 2W (MicroPython)"]
        subgraph Network["Wi-Fi AP / STA (CYW43439)"]
            AP["AP: howlab_mbl_ap001 (192.168.4.1)\nSTA: howlab_mbl (공유기 모드)"]
        end
        
        subgraph Server["비동기 코어 (asyncio)"]
            WebServer["web_server.py\n(비동기 REST API & 청크 파일 서빙)"]
            DataLogger["data_logger.py\n(CSV 실시간 로깅 & 소수점 포맷)"]
            SensorMgr["sensor_manager.py\n(14종 센서 + 가상 센서 폴백 + 커스텀 센서)"]
        end

        subgraph Storage["플래시 메모리 (LittleFS)"]
            HTML["www/index.html\n(올인원 반응형 SPA)"]
            CSV["data/*.csv\n(실험 측정 이력)"]
            Codes["*.py 코드 파일"]
        end
    end

    subgraph Hardware["🔌 Seeed Grove Shield for Pico"]
        LeftPorts["왼쪽 포트군: SPI0, UART0, UART1, D16~D20"]
        RightPorts["오른쪽 포트군: I2C0, I2C1, A0, A1, A2"]
    end

    Client <== "Wi-Fi (HTTP:80) 192.168.4.1" ==> Network
    Network --> WebServer
    WebServer <--> DataLogger
    WebServer <--> SensorMgr
    WebServer <--> Storage
    SensorMgr <--> Hardware
```

---

## 🌟 주요 핵심 기능 (Key Features)

### 1. 🔌 Seeed Grove Shield 완벽 지원 & 포트 맵 시각화
- 웹 대시보드 상단에 실물 Grove Shield 포트 배치도가 그래픽으로 렌더링됩니다.
- 현재 어떤 포트에 어떤 센서가 연결되어 있는지 한눈에 상태를 확인하고 제어할 수 있습니다.

### 2. 🎛️ 24종 센서 기본 내장(수분·수위 포함) 및 커스텀 센서 동적 등록
- **보유 구매 기자재 (14개 채널)**:
  - **수분·수위**: 수위(물높이) 감지 센서(`water_level`, `A2`), 토양 수분 센서(`soil_moisture`, `A1`) — 건조(0%)/침수(100%) 2점 실시간 보정 지원
  - **수질·생체**: Crowtail 방수온도계(DS18B20, 논블로킹), Crowtail pH 센서(영점 보정), 수질 TDS 센서(수온 자동보정), 심박(Pulse BPM) 센서
  - **I2C 정밀 센서**: BH1750 광센서, BMP280 대기압·상대고도·기온, VL53L0X ToF 레이저 거리센서
  - **디지털·내장**: 버튼 스위치, 포토 인터럽터(IRQ 카운터), Pico RP2350 내장 온도센서
- **기존 호환 센서 (10개 채널)**: CdS 조도, 가변저항, 사운드, NTC 서미스터, 초음파(HC-SR04), DHT11(온도/습도), 홀(자석) 센서, UART 미세먼지(PM2.5)/CO2
- **안전한 가상 폴백(Fallback)**: 실물 센서가 꽂혀 있지 않아도 시스템이 다운되지 않고 시뮬레이션 데이터를 안전하게 제공
- **새로운 센서 추가 모달**: 아날로그/디지털/I2C/UART 방식을 선택하여 새로운 센서를 등록하기 전 **[⚡ 값 읽어보기]**로 즉시 핀 입력 테스트 지원

### 3. 🤖 스마트 자동 제어(IF-THEN 규칙 엔진) & 액추에이터 4종 제어 (v3.0 신규)
- **IF-THEN 자동 제어**: 예) `수위 > 80% → 부저 경보`, `토양 수분 < 30% → 모터A(워터펌프) 70% 자동 가동 (회복 시 자동 정지)`
- **출력 장치 4종**: 액티브 부저(ONE005), 10mm 녹색 LED(PWM 밝기), Maker Drive 듀얼 모터(-100~+100% + 긴급 정지), ILI9341 2.4인치 TFT LCD
- **원클릭 수업 프리셋**: 스마트팜(수분·수위), 수질 분석, 물리 운동, 기상·빛 관측 원클릭 구성

### 4. 📈 고성능 실시간 모눈종이 차트 & 과학 통계 분석
- 외부 대용량 라이브러리 없이 자체 경량 Canvas 라인 차트로 다채널 센서 데이터를 부드럽게 플로팅
- **v3.0 과학 분석 도구**: 실시간 **최소/평균/최대/변화율(Δ)** 통계 바, **0~100% 다중 단위 정규화 비교**, 마우스 호버 크로스헤어 툴팁, **PNG 그래프 이미지 저장**, 샘플 창 조절(40/80/150점)
- **스마트 측정 간격 (Interval)**:
  - 1초 이하: **0.1초 단위**로 세밀 조절 (`[-]`, `[+]` 및 키보드 화살표 연동)
  - 1초 초과: **1초 단위**로 시원하게 조절
  - 원터치 프리셋 칩(`0.1s`, `0.5s`, `1.0s`, `5.0s`) 제공
- **저장 소수점 자릿수 환경설정 (Decimals)**:
  - `자동`, `정수 (0자리)`, `소수점 1~4자리` 설정 지원
  - 웹 화면 표시값 및 저장되는 CSV 파일 데이터 모두에 실시간 동기화 적용

### 5. 🧠 AI 실시간 코칭 엔진 & 탐구 보고서 초안 피드백 (v3.3)
- **핵심 통계 요약 JSON 기반 클라우드 LLM(Gemini) 연동**: 원시(Raw) 센서 스트림 전체를 전송하지 않고, 프론트엔드에서 먼저 핵심 통계 요약치(최고·최저·평균·평균 변화율·추세선 기울기·$R^2$·이상치)를 산출해 실험 주제·교과 이론값과 함께 구조화된 JSON 프롬프트(`~850B`)로 전달하여 응답 속도를 높이고 수치 왜곡(할루시네이션)을 최소화
- **5단 과학 탐구 보고서 구조 자동 피드백**: **`[1. 실험 목적 – 2. 가설 검증 – 3. 데이터 요약 – 4. 오차 분석 – 5. 결론]`** 구조로 실험 데이터 해석, 교과 이론값 대비 오차 원인 추론, 5대 루브릭(100점) 채점 및 원클릭 보강 문장 삽입 제공 (오프라인 단독 AP 기본 코칭 + 온라인 클라우드 LLM 심화 첨삭 하이브리드)
- **품질 검증용 표준 실험 샘플 내장**: **온도 변화 샘플(냉각 곡선)** 및 **거리 이동 샘플(등속 직선 운동)** 원클릭 테스트 버튼과 `{ } AI 전송 통계 JSON 보기` 기능으로 교과과정 부합 여부와 보고서 일관성을 즉시 확인 가능

### 6. 💾 CSV 데이터 로깅 및 원클릭 PC 다운로드
- 실험 시작 시 타임스탬프 기반 CSV 파일(`YYYYMMDD_HHMMSS.csv`) 자동 생성
- 브라우저의 Blob API를 통해 피코 내부의 CSV를 사용자 PC 다운로드 폴더로 1초 만에 저장
- 불필요한 과거 실험 파일을 안전하게 삭제할 수 있는 관리 모달 완비

### 5. 💻 웹 기반 Pico 파일 탐색기 & IDE 에디터
- 피코 플래시 내부 디렉토리/파일 계층 구조 탐색
- 텍스트/스크립트 파일(`.py`, `.html`, `.csv`, `.txt`)을 웹 상에서 직접 열람, 편집 및 즉시 저장
- 에디터 상단 **[닫기]** 및 **[📥 PC 다운로드]** 기능 지원

---

## 🗺️ Grove Shield 핀 & 포트 규격 매핑 (Pinout)

| 방향 | Grove 포트명 | 신호 핀 (Pin 1) | 보조 핀 (Pin 2) | 주 용도 및 지원 센서 |
| :---: | :---: | :---: | :---: | :--- |
| **왼쪽** | `SPI0` | GP19 (MOSI) | GP16 (MISO), GP18 (SCK) | SPI 통신 장치, OLED 디스플레이 |
| **왼쪽** | `UART0` | GP0 (TX) | GP1 (RX) | 시리얼 통신 센서, GPS 모듈 |
| **왼쪽** | `UART1` | GP4 (TX) | GP5 (RX) | 시리얼 보조 장치 |
| **왼쪽** | `D16` | GP16 | GP17 | 디지털 GPIO (초음파 센서 HC-SR04) |
| **왼쪽** | `D17` | GP17 | GP16 | 디지털 GPIO (PIR 인체감지 센서) |
| **왼쪽** | `D18` | GP18 | GP19 | 디지털 GPIO (DHT11 온습도 센서) |
| **왼쪽** | `D19` | GP19 | GP18 | 원와이어 디지털 (DS18B20 방수 온도센서) |
| **왼쪽** | `D20` | GP20 | GP21 | 디지털 GPIO (불꽃 감지 Flame 센서) |
| **오른쪽**| `I2C0` | GP8 (SDA) | GP9 (SCL) | I2C 디지털 센서 (OLED, 환경센서) |
| **오른쪽**| `I2C1` | GP6 (SDA) | GP7 (SCL) | I2C 보조 확장 포트 |
| **오른쪽**| `A0` | GP26 (ADC0) | - | 아날로그 센서 (Crowtail pH, CdS 조도) |
| **오른쪽**| `A1` | GP27 (ADC1) | - | 아날로그 센서 (토양 수분, 수질 TDS, 서미스터) |
| **오른쪽**| `A2` | GP28 (ADC2) | - | 아날로그 센서 (수위 감지, 심박 Pulse, 사운드) |

---

## 🚀 빠른 시작 가이드 (Quick Start)

### Step 1. 개발 환경 준비
- PC에 [Python 3.10+](https://www.python.org/) 설치
- 피코 원격 제어 도구 `mpremote` 설치:
  ```bash
  pip install mpremote
  ```

### Step 2. 저장소 복제 (Clone)
```bash
git clone https://github.com/howlab2026/howlab_pico2.git
cd howlab_pico2
```

### Step 3. Wi-Fi 설정 (선택 사항)
기본 설정은 `secrets.py`에 다음과 같이 정의되어 있습니다:
```python
secrets = {
    'mode': 'ap',                   # 'ap' (단독 AP) / 'sta' (공유기) / 'auto' (공유기 우선, 실패 시 AP)
    'ssid': 'howlab_mbl_ap001',     # 단독 AP SSID (20대 구분: _ap001 ~ _ap020)
    'pw': 'asdfqwer11!!',
    'ip': '192.168.4.1',
    'netmask': '255.255.255.0',
    'gateway': '192.168.4.1',
    'dns': '8.8.8.8',
    'sta_ssid': 'howlab_mbl',       # 교실 ipTIME AX3000M 공유기 SSID
    'sta_pw': 'asdfqwer11!!',
    'sta_static_ip': '',
    'sta_netmask': '255.255.255.0',
    'sta_gateway': '192.168.0.1',
}
```
*설정을 변경하려면 `secrets.py`를 직접 수정하거나 `secrets.example.py`를 참고하세요.*

### Step 4. 피코 2W로 코드 배포
피코 2W를 USB로 PC에 연결(예: `COM8`/`COM9` 포트)한 후 필수 8개 파일을 업로드합니다:

```powershell
# Windows PowerShell 기준 (최초 1회 www 폴더 생성)
mpremote connect COM8 mkdir :www
mpremote connect COM8 cp secrets.py :secrets.py
mpremote connect COM8 cp drivers.py :drivers.py
mpremote connect COM8 cp actuator_manager.py :actuator_manager.py
mpremote connect COM8 cp sensor_manager.py :sensor_manager.py
mpremote connect COM8 cp data_logger.py :data_logger.py
mpremote connect COM8 cp web_server.py :web_server.py
mpremote connect COM8 cp main.py :main.py
mpremote connect COM8 cp www/index.html :www/index.html
```

### Step 5. 서버 실행
```powershell
mpremote connect COM8 exec "import main"
```
*피코의 온보드 LED가 3회 점멸한 뒤 3초 주기로 깜빡이며 서버 가동을 알립니다.*

### Step 6. 웹 대시보드 접속
1. 단독 AP 모드(`'mode': 'ap'`):
   - PC, 노트북, 태블릿, 스마트폰의 Wi-Fi 목록에서 **`howlab_mbl_ap001`**을 찾아 연결합니다.
   - 비밀번호: **`asdfqwer11!!`**
   - 브라우저 주소창에 **`http://192.168.4.1/`** 입력
2. 교실 공유기 모드(`'mode': 'sta'` 또는 `'auto'`):
   - 기기를 교실 공유기 **`howlab_mbl`**에 연결한 뒤 피코에 할당된 `http://192.168.0.x/` 주소로 접속합니다.

---

## 📡 REST API 엔드포인트 규격 (API Reference)

| Method | Endpoint | 설명 |
| :--- | :--- | :--- |
| `GET` | `/` 또는 `/index.html` | 웹 대시보드 SPA 단일 페이지 반환 |
| `GET` | `/api/status` | 피코 2W v3.0 상태(메모리, 센서수, 규칙수, 가동시간, 네트워크) 반환 |
| `GET` | `/api/sensors/config` | 전체 24종 센서 목록, 보정값 및 Grove Shield 포트 맵 반환 |
| `POST` | `/api/sensor/select` | 센서 선택/해제 |
| `POST` | `/api/sensor/configure` | 센서 Grove 포트/핀 동적 변경 |
| `POST` | `/api/sensor/calibrate` | 실시간 센서 보정 (pH 7.0, BMP280 고도 0m, 수위/토양수분 건조·침수 2점 보정, 포토게이트 리셋) |
| `POST` | `/api/sensor/custom/add` | 사용자 정의 신규 센서 동적 등록 |
| `POST` | `/api/sensor/custom/delete` | 등록된 사용자 정의 센서 제거 |
| `POST` | `/api/sensor/test` | 포트/센서값 즉시 읽기(테스트용) |
| `GET` | `/api/i2c/scan` | I2C0 / I2C1 버스 연결 장치 실시간 스캔 |
| `GET` | `/api/actuators/status` | 액추에이터(부저/LED/모터/LCD) 상태 조회 |
| `POST` | `/api/actuator/buzzer`, `/led`, `/motor`, `/lcd` | 출력 장치 4종 개별 실시간 제어 |
| `GET` | `/api/rules` | IF-THEN 자동 제어 규칙 목록 및 최근 발동 이벤트 조회 |
| `POST` | `/api/rules/add`, `/toggle`, `/delete`, `/preset` | IF-THEN 자동 제어 규칙 추가/전환/삭제/프리셋 적용 |
| `POST` | `/api/start` | 데이터 수집 및 로깅 시작 (`interval`, `decimals` 수신) |
| `POST` | `/api/stop` | 데이터 수집 및 로깅 중지 |
| `GET` | `/api/data/live` | 활성 센서의 실시간 최신 측정값, `hw_live`, 자동 제어 이벤트 반환 |
| `GET` | `/api/files` | 저장된 CSV 파일 목록 조회 |
| `POST` | `/api/file/delete`, `/api/files/delete_all` | 저장된 CSV 파일 개별/일괄 삭제 |
| `GET` | `/api/fs/list`, `/api/fs/read` | 피코 플래시 파일 탐색 및 읽기 (경로 탐색 차단) |
| `POST` | `/api/fs/save`, `/api/fs/delete` | 피코 내부 파일 저장 및 삭제 (핵심 시스템 파일 보호) |

---

## 🛠️ 트러블슈팅 (Troubleshooting)

### Q1. 브라우저에서 `http://192.168.4.1/` 접속이 되지 않아요.
- PC 또는 모바일 기기가 피코의 Wi-Fi AP인 **`howlab_mbl_ap001`**(비밀번호: `asdfqwer11!!`)에 올바르게 연결되어 있는지 확인하세요.
- 교실 공유기(**`howlab_mbl`**) 모드(`sta`/`auto`)로 실행한 경우에는 `192.168.4.1` 대신 Shell/LCD에 표시된 `192.168.0.x` 주소로 접속하세요.
- PC에 유선 이더넷(LAN)이 함께 꽂혀 있는 경우, 유선 네트워크 우선순위로 인해 로컬 IP 접속이 차단될 수 있습니다. 유선 LAN을 잠시 분리하거나 Wi-Fi 어댑터의 메트릭을 확인하세요.

### Q2. `mpremote connect COM8 ...` 명령 시 포트 접근 오류(Permission Denied)가 납니다.
- 다른 프로그램(Thonny, 시리얼 터미널 프로그램, 기존 백그라운드 Python 프로세스 등)이 `COM8` 포트를 이미 열고 있는지 확인하고 해당 프로그램을 종료하세요.

---

## 📂 파일 구조 (File Tree)

```text
비즈니스_모두의 AI실험실_MBL장치개발_20261211/
├── main.py              # 엔트리포인트 (AP/STA/AUTO 네트워크, LED 점멸, 비동기 서버 구동)
├── secrets.py           # Wi-Fi SSID, 비밀번호 및 네트워크 설정
├── secrets.example.py   # 외부 사용자를 위한 네트워크 설정 예시 템플릿
├── drivers.py           # 실물 하드웨어 저메모리 드라이버 (BH1750, BMP280, VL53L0X, ILI9341)
├── actuator_manager.py  # 액추에이터 4종 통합 제어 (부저, 10mm LED, Maker Drive 모터, TFT LCD)
├── sensor_manager.py    # 24종 센서(수분·수위 포함) 엔진, Grove 포트 맵, 2점 보정 및 커스텀 센서
├── data_logger.py       # CSV 파일 생성, 실시간 로깅 및 소수점 포맷팅 모듈
├── web_server.py        # MicroPython asyncio HTTP 서버, IF-THEN 자동화 규칙 엔진 및 IDE 보호
├── index.html           # GitHub Pages 웹 데모용 루트 동기화 본
├── www/
│   └── index.html       # v3.0 게임화 종이질감 반응형 웹 대시보드 (올인원 SPA)
├── data/
│   └── .gitkeep         # 실험 결과 CSV가 저장되는 디렉토리
├── docs/                # 프로젝트 작업 내역 및 AI 협업 문서화 4종 세트
├── .gitignore           # Git 제외 규칙 설정
├── LICENSE              # MIT 라이선스
└── README.md            # 종합 프로젝트 안내 문서
```

---

## 📄 라이선스 (License)

이 프로젝트는 [MIT License](LICENSE)에 따라 자유롭게 사용, 수정 및 배포할 수 있습니다.

---

<div align="center">
  <b>하우랩교습소 과학실험 센서 플랫폼 개발팀</b><br>
  Copyright © 2026 howlab2026. All Rights Reserved.
</div>
