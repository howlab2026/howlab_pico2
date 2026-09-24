# 🧪 하우랩교습소 피코2W 과학실험 센서 플랫폼

<div align="center">

![MicroPython](https://img.shields.io/badge/MicroPython-RP2350-2B5B84?style=flat&logo=python&logoColor=white)
![Hardware](https://img.shields.io/badge/Board-Raspberry%20Pi%20Pico%202W-C51A4A?style=flat&logo=raspberrypi&logoColor=white)
![Shield](https://img.shields.io/badge/Shield-Seeed%20Grove%20Shield%20v1.0-00C08B?style=flat)
![License](https://img.shields.io/badge/License-MIT-blue.svg?style=flat)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-00d2ff?style=flat&logo=github&logoColor=white)](https://howlab2026.github.io/howlab_pico2/)

**라즈베리파이 피코 2W & Seeed Grove Shield 기반 실시간 과학실험 데이터 수집, 시각화, CSV 로깅 및 내장 IDE 대시보드**

</div>

---

> 🚀 **웹 브라우저 인터랙티브 라이브 데모 (Live Demo)**:  
> 실물 피코 보드가 없어도 웹 브라우저에서 14종 센서 측정, 실시간 Canvas 차트, CSV 로깅 및 IDE 기능을 즉시 체험할 수 있습니다:  
> **👉 [https://howlab2026.github.io/howlab_pico2/](https://howlab2026.github.io/howlab_pico2/)**

---

## 📌 프로젝트 소개 (Overview)

본 프로젝트는 **라즈베리파이 피코 2W (Raspberry Pi Pico 2W)**와 **Seeed Studio Grove Shield**를 결합하여, 다양한 과학실험 센서를 별도의 납땜이나 브레드보드 없이 직관적으로 연결하고, 실시간으로 측정값을 시각화·저장·분석할 수 있는 **완전 독립형(Standalone) 과학실험 플랫폼**입니다.

PC나 태블릿에 별도의 소프트웨어나 드라이버를 설치할 필요 없이, 피코 2W가 자체 생성하는 Wi-Fi(**`howlab_pico2`**)에 연결한 후 웹 브라우저(`http://192.168.4.1/`)를 열기만 하면 즉시 모든 센서 제어와 데이터 다운로드가 가능합니다.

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
        subgraph Network["자체 Wi-Fi AP (CYW43439)"]
            AP["SSID: howlab_pico2\nIP: 192.168.4.1"]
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

### 2. 🎛️ 14종 센서 기본 내장 및 커스텀 센서 동적 등록
- **내장 센서**: 피코 온보드 내부 온도 센서
- **아날로그 센서 (ADC0 ~ ADC2)**: CdS 조도 센서, 서미스터 온도 센서, 사운드 센서, 토양 수분 센서, 가스(MQ) 센서, 수위 센서, 슬라이드 가변저항
- **디지털/원와이어 센서 (D16 ~ D20)**: DHT11 온습도 센서, 초음파 거리 센서(HC-SR04), PIR 인체감지 센서, 불꽃(Flame) 감지 센서, 방수형 DS18B20 수온계
- **안전한 가상 폴백(Fallback)**: 실물 센서가 꽂혀 있지 않아도 시스템이 다운되지 않고 시뮬레이션 데이터를 안전하게 제공
- **새로운 센서 추가 모달**: 아날로그/디지털/I2C/UART 방식을 선택하여 새로운 센서를 등록하기 전 **[⚡ 값 읽어보기]**로 즉시 핀 입력 테스트 지원

### 3. 📈 고성능 실시간 Canvas 차트 & 스마트 컨트롤
- 외부 대용량 라이브러리 없이 자체 경량 Canvas 라인 차트로 다채널 센서 데이터를 부드럽게 플로팅
- **스마트 측정 간격 (Interval)**:
  - 1초 이하: **0.1초 단위**로 세밀 조절 (`[-]`, `[+]` 및 키보드 화살표 연동)
  - 1초 초과: **1초 단위**로 시원하게 조절
  - 원터치 프리셋 칩(`0.1s`, `0.5s`, `1.0s`, `5.0s`) 제공
- **저장 소수점 자릿수 환경설정 (Decimals)**:
  - `자동`, `정수 (0자리)`, `소수점 1~4자리` 설정 지원
  - 웹 화면 표시값 및 저장되는 CSV 파일 데이터 모두에 실시간 동기화 적용

### 4. 💾 CSV 데이터 로깅 및 원클릭 PC 다운로드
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
| **오른쪽**| `A0` | GP26 (ADC0) | - | 아날로그 센서 (CdS 조도, 사운드) |
| **오른쪽**| `A1` | GP27 (ADC1) | - | 아날로그 센서 (서미스터 온도, 토양수분) |
| **오른쪽**| `A2` | GP28 (ADC2) | - | 아날로그 센서 (MQ 가스, 슬라이드 가변저항, 수위) |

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
    'ssid': 'howlab_pico2',
    'pw': '12345678',
    'ip': '192.168.4.1',
    'netmask': '255.255.255.0',
    'gateway': '192.168.4.1',
    'dns': '8.8.8.8'
}
```
*설정을 변경하려면 `secrets.py`를 직접 수정하거나 `secrets.example.py`를 참고하세요.*

### Step 4. 피코 2W로 코드 배포
피코 2W를 USB로 PC에 연결(예: `COM8` 포트)한 후 파일을 업로드합니다:

```powershell
# Windows PowerShell 기준
mpremote connect COM8 cp secrets.py :secrets.py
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
*피코의 온보드 LED가 3회 점멸한 뒤 1초 주기로 깜빡이며 서버 가동을 알립니다.*

### Step 6. 웹 대시보드 접속
1. PC, 노트북, 태블릿의 Wi-Fi 목록에서 **`howlab_pico2`**를 찾아 연결합니다.
   - 비밀번호: **`12345678`**
2. 브라우저 주소창에 아래 주소를 입력합니다:
   - **`http://192.168.4.1/`**

---

## 📡 REST API 엔드포인트 규격 (API Reference)

| Method | Endpoint | 설명 |
| :--- | :--- | :--- |
| `GET` | `/` 또는 `/index.html` | 웹 대시보드 SPA 단일 페이지 반환 |
| `GET` | `/api/status` | 피코 2W 상태(로깅 여부, 가동 시간 등) 반환 |
| `GET` | `/api/sensors/config` | 전체 센서 목록 및 Grove Shield 포트 맵 반환 |
| `POST` | `/api/sensors/custom` | 사용자 정의 신규 센서 동적 등록 |
| `DELETE` | `/api/sensors/custom` | 등록된 사용자 정의 센서 제거 |
| `GET` | `/api/sensors/test` | 포트/센서값 즉시 읽기(테스트용) |
| `POST` | `/api/start` | 데이터 수집 및 로깅 시작 (`interval`, `decimals` 수신) |
| `POST` | `/api/stop` | 데이터 수집 및 로깅 중지 |
| `GET` | `/api/data/live` | 활성 센서의 실시간 최신 측정값 반환 |
| `GET` | `/api/files` | 저장된 CSV 파일 목록 조회 |
| `POST` | `/api/file/delete` | 저장된 특정 CSV 파일 삭제 |
| `GET` | `/api/fs/list` | 피코 플래시 파일 시스템 디렉토리 목록 조회 |
| `GET` | `/api/fs/read` | 피코 내부 파일 내용 읽기 |
| `POST` | `/api/fs/save` | 피코 내부 파일 내용 수정/저장 |
| `POST` | `/api/fs/delete` | 피코 내부 파일 삭제 |

---

## 🛠️ 트러블슈팅 (Troubleshooting)

### Q1. 브라우저에서 `http://192.168.4.1/` 접속이 되지 않아요.
- PC 또는 모바일 기기가 피코의 Wi-Fi AP인 **`howlab_pico2`**에 올바르게 연결되어 있는지 확인하세요.
- PC에 유선 이더넷(LAN)이 함께 꽂혀 있는 경우, 유선 네트워크 우선순위로 인해 로컬 IP 접속이 차단될 수 있습니다. 유선 LAN을 잠시 분리하거나 Wi-Fi 어댑터의 메트릭을 확인하세요.

### Q2. `mpremote connect COM8 ...` 명령 시 포트 접근 오류(Permission Denied)가 납니다.
- 다른 프로그램(Thonny, 시리얼 터미널 프로그램, 기존 백그라운드 Python 프로세스 등)이 `COM8` 포트를 이미 열고 있는지 확인하고 해당 프로그램을 종료하세요.

---

## 📂 파일 구조 (File Tree)

```text
하우랩교습소_피코2W_20260924/
├── main.py              # 엔트리포인트 (Wi-Fi AP 가동, LED 점멸, 비동기 서버 구동)
├── secrets.py           # Wi-Fi SSID, 비밀번호 및 네트워크 고정 IP 설정
├── secrets.example.py   # 외부 사용자를 위한 네트워크 설정 예시 템플릿
├── sensor_manager.py    # 14종 센서 드라이버, Grove Shield 포트 맵 및 커스텀 센서 엔진
├── data_logger.py       # CSV 파일 생성, 실시간 로깅 및 소수점 포맷팅 모듈
├── web_server.py        # MicroPython asyncio 기반 비동기 HTTP 서버 및 REST API
├── www/
│   └── index.html       # 프리미엄 반응형 웹 대시보드 (CSS/JS 내장 올인원 SPA)
├── data/
│   └── .gitkeep         # 실험 결과 CSV가 저장되는 디렉토리
├── docs/                # 프로젝트 작업 내역 및 AI 협업 문서화 세트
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
