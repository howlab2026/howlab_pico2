# Implementation_20261202_0414 - 코드 및 UI 변경 상세 내역

## 1. 신규 모듈 생성
### 1.1 `drivers.py`
- **`BH1750Driver`**: I2C `0x23`/`0x5C` 자동 탐지, Continuous High-Res Mode(`0x10`) 실측 조도(lux).
- **`BMP280Driver`**: I2C `0x76`/`0x77` 자동 탐지, 칩 ID(`0x58`/`0x60`) 검증, Bosch 공식 보정 계수(`0x88~0x9F`) 기반 온도(°C)·대기압(hPa)·상대고도(m) 산출.
- **`VL53L0XDriver`**: I2C `0x29`, ST 표준 초기화(`stop_variable`, 튜닝 테이블, VHV/Phase 보정) 기반 레이저 거리(mm) 측정.
- **`ILI9341Driver`**: `SPI0(GP16~19)` + `D20(DC:20, RST:21)` 기반 320×240 가로 TFT 컬러 LCD, 프레임버퍼 미사용 청크 스트리밍 렌더링 + 5×7 ASCII 비트맵 폰트.

### 1.2 `actuator_manager.py`
- **액티브 부저 (`ONE005`)**: ON/OFF, 비프음(ms/횟수), Grove 포트 변경(`D16`~`D20`).
- **10mm 녹색 LED (`KE0146`)**: ON/OFF + 1kHz PWM 밝기 조절(`0~100%`).
- **Maker Drive 듀얼 모터 (`MAKER-DRIVE`)**: Motor A(`D16`) / Motor B(`D20`) 양방향 PWM 속도 제어(`-100% ~ +100%`) + 긴급 전체 정지(`stop_all_motors`).
- **ILI9341 TFT LCD (`THL-CD13`)**: 초기화, Wi-Fi 접속 정보 출력, 실시간 센서 대시보드 자동 갱신, 커스텀 메시지 출력.

## 2. 기존 모듈 고도화
### 2.1 `sensor_manager.py`
- 구매 센서 11종 + 내장온도(`purchased: True`) 및 기존 14종/시뮬레이션 폴백 100% 유지:
  - Crowtail 방수온도계(`ds18b20`, 논블로킹 750ms 비동기 변환 + 핫플러그 ROM 재스캔)
  - Crowtail pH 센서(`ph_sensor`, 중앙값 필터 + pH 7.0 기준 영점 보정)
  - 수질측정 TDS(`tds_water`, 중앙값 필터 + DS18B20 수온 자동 보정 + 3차 다항식)
  - 심박 측정(`pulse_bpm`, 고속 샘플링 피크 검출 BPM)
  - BH1750(`bh1750_lux`), BMP280(`bme_pressure`/`bmp_altitude`/`bmp_temp`), VL53L0X(`vl53l0x_tof`) 실물 I2C 드라이버 연동 및 공유 I2C 버스 캐싱
  - 버튼 스위치(`button_sw`), 포토 인터럽터(`photo_interrupter`, `Pin.irq` 하드웨어 카운터 + 리셋)
- `scan_i2c_all()`, `calibrate()`, `get_hw_live_map()` 추가.

### 2.2 `secrets.py`, `secrets.example.py`, `main.py`
- `mode`: `'ap'`(단독 AP), `'sta'`(ipTIME AX3000M 공유기), `'auto'`(공유기 우선, 실패 시 AP 자동 전환) 지원.
- AP SSID 기본값을 공유기와 겹치지 않는 `howlab_pico2_ap01`로 변경.
- STA/AP 전환 시 반대 인터페이스 명시적 비활성화(CYW43 충돌 방지) 및 종료 시 모터 안전 정지.

### 2.3 `web_server.py`
- 신규 API 추가:
  - `GET /api/i2c/scan`, `POST /api/sensor/calibrate`
  - `GET /api/actuators/status`, `POST /api/actuator/buzzer`, `POST /api/actuator/led`, `POST /api/actuator/motor`, `POST /api/actuator/lcd`
- `/api/data/live`에 `hw_live` 실물 감지 맵 추가 및 수집 루프에서 ILI9341 LCD 자동 갱신(1.5초 스로틀링).

### 2.4 `www/index.html` & `index.html`
- `isPicoHardware` 판별을 개선하여 `192.168.4.1` 외 공유기 IP(`192.168.0.x` 등)에서도 실물 모드 정상 작동.
- `★ 보유 기자재` 기본 탭, 실물/시뮬 상태 뱃지, 원클릭 보정 버튼, `🔍 I2C 스캔`, `📋 배선 가이드` 모달, `🎛️ 출력 장치 & 액추에이터 제어` 패널 추가.
