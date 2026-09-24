# Implementation_20260924_2102.md

## 상세 구현 내역

### 1. 원인 분석
- `sensor_manager.py`의 `read()`, `_read_ultrasonic()`, `_simulated_value()` 내부에서 센서 측정값을 계산한 직후 `round(..., 1)`로 무조건 소수점 1자리로 잘라버리는 하드코딩이 존재했음.
- 이로 인해 `data_logger.py`에서 사용자가 소수점 4자리(`{:.4f}`)를 요청해도 이미 1자리로 뭉개진 float(예: 37.3)가 넘어와 `37.3` 또는 `37.3000` 형태로 기록되는 문제 발생.

### 2. 코드 수정 내역

#### (1) [sensor_manager.py](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/sensor_manager.py)
- **센서별 측정범위 및 권장 소수점 자릿수 정의**:
  - `cds`: `range: '0.00 ~ 100.00 %'`, `default_decimals: 2`
  - `potentiometer`: `range: '0.00 ~ 100.00 %'`, `default_decimals: 2`
  - `sound`: `range: '0.00 ~ 100.00 dB'`, `default_decimals: 2`
  - `thermistor`: `range: '-20.00 ~ 120.00 °C'`, `default_decimals: 2`
  - `ultrasonic`: `range: '2.00 ~ 400.00 cm'`, `default_decimals: 2`
  - `dht_temp`: `range: '0.0 ~ 50.0 °C'`, `default_decimals: 1`
  - `dht_hum`: `range: '20.0 ~ 90.0 %'`, `default_decimals: 1`
  - `ds18b20`: `range: '-55.000 ~ 125.000 °C'`, `default_decimals: 3` (분해능 0.0625°C)
  - `hall`: `range: '0 / 1'`, `default_decimals: 0`
  - `bme_pressure`: `range: '300.00 ~ 1100.00 hPa'`, `default_decimals: 2`
  - `bh1750_lux`: `range: '1.00 ~ 65535.00 lux'`, `default_decimals: 2`
  - `dust_pm25`: `range: '0.00 ~ 500.00 ㎍/㎥'`, `default_decimals: 2`
  - `co2_ppm`: `range: '400.0 ~ 5000.0 ppm'`, `default_decimals: 1`
  - `temp_internal`: `range: '-40.00 ~ 85.00 °C'`, `default_decimals: 2`
- **전체 정밀도 float 보존**:
  - `read()` 메서드 내의 `round(..., 1)` 제거.
  - `(raw / 65535.0) * 100.0`, `temp = 27.0 - (voltage - 0.706) / 0.001721`, `_read_ultrasonic()` 및 `_simulated_value()`에서 float 값 그대로 반환.

#### (2) [data_logger.py](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/data_logger.py)
- `log(data)` 메서드에서:
  - `self.decimals >= 0`일 때: `fmt = '{:.' + str(self.decimals) + 'f}'`를 적용하여 4자리 설정 시 정확히 `37.3436` 등으로 기록.
  - 홀센서(`hall`) 등 디지털 상태 센서는 정수형 `0`/`1`로 포맷팅.
  - 자동(-1) 선택 시 기본 2자리 포맷팅.

#### (3) [www/index.html](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/www/index.html)
- `renderSensors()`: 센서 카드에 센서별 측정범위(`범위: ...`)를 작게 표기.
- `startPolling()`: 화면에 실시간 표시 시에도 설정된 자릿수로 정밀 포맷팅.

### 3. 검증 결과
- 생성된 실제 CSV 파일 ([data/20210101_010400.csv](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/data/20210101_010400.csv)):
  ```csv
  time_s,temp_internal
  0.01,37.3436
  0.57,37.3436
  ...
  18.22,37.8117
  ...
  45.98,36.8755
  ```
  설정된 소수점 4자리(`0.0001`)로 정확하게 기록됨을 HTTP API로 확인 완료.
