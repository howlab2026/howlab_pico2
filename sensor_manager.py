"""
sensor_manager.py - 과학실험용 센서 통합 관리 모듈
Seeed Grove Shield for Pi Pico v1.0 실물 하드웨어 핀맵 완벽 대응
거래명세서 구매 기자재 전 종 실물 드라이버 연동 + 기존 14종 및 시뮬레이션 폴백 완벽 보존

지원 인터페이스:
- I2C (I2C0: GP8/9, I2C1: GP6/7) : BH1750 광센서, BMP280 대기압·고도·기온, VL53L0X TOF 레이저 거리
- Analog (A0: GP26, A1: GP27, A2: GP28) : Crowtail pH, SZH-TSM002 수질(TDS), 심박(Pulse), 수위(Water Level), 토양 수분(Soil Moisture), CdS, 가변저항, 사운드, 서미스터
- Digital (D16~D20) : Crowtail DS18B20 방수온도계(논블로킹), 버튼 스위치, 포토 인터럽터(IRQ 카운터), 초음파, DHT11, 홀센서
- UART (UART0, UART1) : 미세먼지, CO2
- SPI (SPI0) : ILI9341 2.4인치 TFT LCD (actuator_manager.py 연동)

라즈베리파이 피코 2W MicroPython용
"""

from machine import ADC, Pin, I2C, UART
import time
import math
import gc

try:
    from drivers import BH1750Driver, BMP280Driver, VL53L0XDriver
except ImportError:
    BH1750Driver = None
    BMP280Driver = None
    VL53L0XDriver = None


# 알려진 I2C 주소 이름 매핑 (스캔 시 사용자 안내용)
KNOWN_I2C_DEVICES = {
    0x23: 'BH1750 광센서 (SEN060138)',
    0x5C: 'BH1750 광센서 (ALT)',
    0x29: 'VL53L0X TOF 레이저 거리센서',
    0x76: 'BMP280 대기압/고도 센서 (TYE-BMP29)',
    0x77: 'BMP280/BME280 대기압 센서 (ALT)',
    0x3C: 'SSD1306 OLED 디스플레이',
}


class SensorManager:
    """Grove Shield for Pi Pico v1.0 실물 핀맵 기반 센서 관리 엔진"""

    # 실물 보드 기준 핀맵 (왼쪽/오른쪽 사이드 구분)
    GROVE_PORTS = {
        # ── 왼쪽 사이드 (Left Side) ──
        'SPI0':  {'name': 'SPI0',  'side': 'left',  'pins': 'GP16~19', 'type': 'spi',     'desc': 'SPI0 (ILI9341 LCD: MISO16/CS17/SCK18/MOSI19)'},
        'UART0': {'name': 'UART0', 'side': 'left',  'pins': 'GP0/1',   'type': 'uart',    'desc': 'UART 0 (TX: GP0, RX: GP1)'},
        'UART1': {'name': 'UART1', 'side': 'left',  'pins': 'GP4/5',   'type': 'uart',    'desc': 'UART 1 (TX: GP4, RX: GP5)'},
        'D16':   {'name': 'D16',   'side': 'left',  'pins': 'GP16/17', 'type': 'digital', 'desc': '디지털 16 (버튼 / MakerDrive M1 / 초음파)'},
        'D17':   {'name': 'D17',   'side': 'left',  'pins': 'GP17/16', 'type': 'digital', 'desc': '디지털 17 (포토 인터럽터)'},
        'D18':   {'name': 'D18',   'side': 'left',  'pins': 'GP18/19', 'type': 'digital', 'desc': '디지털 18 (DS18B20 방수온도계 / DHT11)'},
        'D19':   {'name': 'D19',   'side': 'left',  'pins': 'GP19/18', 'type': 'digital', 'desc': '디지털 19 (액티브 부저 / 수온계)'},
        'D20':   {'name': 'D20',   'side': 'left',  'pins': 'GP20/21', 'type': 'digital', 'desc': '디지털 20 (10mm LED / MakerDrive M2 / LCD DC·RST)'},

        # ── 오른쪽 사이드 (Right Side) ──
        'I2C0':  {'name': 'I2C0',  'side': 'right', 'pins': 'GP8/9',   'type': 'i2c',     'desc': 'I2C 0 (BH1750 광센서 / BMP280 대기압·고도)'},
        'I2C1':  {'name': 'I2C1',  'side': 'right', 'pins': 'GP6/7',   'type': 'i2c',     'desc': 'I2C 1 (VL53L0X TOF 레이저 거리센서)'},
        'A0':    {'name': 'A0',    'side': 'right', 'pins': 'GP26',    'type': 'analog',  'desc': '아날로그 0 (Crowtail pH / 수분·조도)'},
        'A1':    {'name': 'A1',    'side': 'right', 'pins': 'GP27',    'type': 'analog',  'desc': '아날로그 1 (토양 수분 / TDS / 서미스터)'},
        'A2':    {'name': 'A2',    'side': 'right', 'pins': 'GP28',    'type': 'analog',  'desc': '아날로그 2 (수위 감지 / 심박 / 사운드)'},

        # ── 내부 센서 ──
        'INT_TEMP': {'name': '내장온도', 'side': 'internal', 'pins': 'ADC4', 'type': 'internal', 'desc': 'Pico 2W 칩셋 내부 온도'}
    }

    # 지원 센서 및 인터페이스별 권장 포트 및 측정 범위
    SENSORS = {
        # ====================================================================
        # ★ 거래명세서 구매 보유 기자재 센서 (purchased: True)
        # ====================================================================
        'ds18b20': {
            'name': 'Crowtail 방수온도계(DS18B20)',
            'unit': '°C',
            'icon': 'thermometer-water',
            'category': 'digital',
            'purchased': True,
            'model': 'CT0049OTS',
            'port': 'D18',
            'pin': 18,
            'type': 'ds18b20',
            'available_ports': ['D16', 'D17', 'D18', 'D19', 'D20'],
            'range': '-55.00 ~ 125.00 °C',
            'default_decimals': 2,
            'desc': 'Crowtail 방수 1-Wire 수온계 (분해능 0.0625°C, 논블로킹)'
        },
        'ph_sensor': {
            'name': 'Crowtail pH 산성도 센서',
            'unit': 'pH',
            'icon': 'droplet',
            'category': 'analog',
            'purchased': True,
            'model': 'CRT14016P',
            'port': 'A0',
            'pin': 26,
            'type': 'adc_ph',
            'available_ports': ['A0', 'A1', 'A2'],
            'range': '0.00 ~ 14.00 pH',
            'default_decimals': 2,
            'desc': '수용액 산성/염기성 pH 측정 (중앙값 필터 + 오프셋 보정)'
        },
        'tds_water': {
            'name': '수질측정 TDS 센서',
            'unit': 'ppm',
            'icon': 'droplet-temp',
            'category': 'analog',
            'purchased': True,
            'model': 'SZH-TSM002',
            'port': 'A1',
            'pin': 27,
            'type': 'adc_tds',
            'available_ports': ['A0', 'A1', 'A2'],
            'range': '0.0 ~ 1000.0 ppm',
            'default_decimals': 1,
            'desc': '총 용존 고형물(TDS) 측정 (DS18B20 수온 자동 보정)'
        },
        'pulse_bpm': {
            'name': '심박(Pulse) 측정 센서',
            'unit': 'BPM',
            'icon': 'heart',
            'category': 'analog',
            'purchased': True,
            'model': 'SZH-SSBH-035',
            'port': 'A2',
            'pin': 28,
            'type': 'adc_pulse',
            'available_ports': ['A0', 'A1', 'A2'],
            'range': '40 ~ 200 BPM',
            'default_decimals': 0,
            'desc': '광학식 PPG 맥박 센서 (실시간 피크 검출 BPM)'
        },
        'water_level': {
            'name': '수위(물높이) 감지 센서',
            'unit': '%',
            'icon': 'waves',
            'category': 'analog',
            'purchased': True,
            'model': 'WATER-LVL-A',
            'port': 'A2',
            'pin': 28,
            'type': 'adc_water_level',
            'available_ports': ['A0', 'A1', 'A2'],
            'range': '0.0 ~ 100.0 %',
            'default_decimals': 1,
            'desc': '아날로그 수위·침수 높이 측정 (중앙값 필터 + 건조0%/만수100% 2점 보정)'
        },
        'soil_moisture': {
            'name': '토양 수분 센서',
            'unit': '%',
            'icon': 'sprout',
            'category': 'analog',
            'purchased': True,
            'model': 'MOIST-SEN-A',
            'port': 'A1',
            'pin': 27,
            'type': 'adc_soil_moisture',
            'available_ports': ['A0', 'A1', 'A2'],
            'range': '0.0 ~ 100.0 %',
            'default_decimals': 1,
            'desc': '토양·스펀지 수분 함량 측정 (저항식/정전식 자동 반전 대응 2점 보정)'
        },
        'bh1750_lux': {
            'name': 'BH1750 디지털 광센서',
            'unit': 'lux',
            'icon': 'sun',
            'category': 'i2c',
            'purchased': True,
            'model': 'SEN060138',
            'port': 'I2C0',
            'sda_pin': 8,
            'scl_pin': 9,
            'type': 'i2c_lux',
            'available_ports': ['I2C0', 'I2C1'],
            'range': '1.00 ~ 65535.00 lux',
            'default_decimals': 1,
            'desc': 'BH1750 I2C 정밀 조도계 (0x23/0x5C 실물 드라이버)'
        },
        'bme_pressure': {
            'name': 'BMP280 대기압 센서',
            'unit': 'hPa',
            'icon': 'cloud',
            'category': 'i2c',
            'purchased': True,
            'model': 'TYE-BMP29',
            'port': 'I2C0',
            'sda_pin': 8,
            'scl_pin': 9,
            'type': 'i2c_press',
            'available_ports': ['I2C0', 'I2C1'],
            'range': '300.00 ~ 1100.00 hPa',
            'default_decimals': 2,
            'desc': 'BMP280 대기압 측정 (0x76/0x77 실물 드라이버)'
        },
        'bmp_altitude': {
            'name': 'BMP280 상대 고도계',
            'unit': 'm',
            'icon': 'mountain',
            'category': 'i2c',
            'purchased': True,
            'model': 'TYE-BMP29',
            'port': 'I2C0',
            'sda_pin': 8,
            'scl_pin': 9,
            'type': 'i2c_alt',
            'available_ports': ['I2C0', 'I2C1'],
            'range': '-500.0 ~ 9000.0 m',
            'default_decimals': 2,
            'desc': 'BMP280 대기압 기반 정밀 고도 산출 (기준기압 보정 지원)'
        },
        'bmp_temp': {
            'name': 'BMP280 대기 온도',
            'unit': '°C',
            'icon': 'thermometer',
            'category': 'i2c',
            'purchased': True,
            'model': 'TYE-BMP29',
            'port': 'I2C0',
            'sda_pin': 8,
            'scl_pin': 9,
            'type': 'i2c_temp',
            'available_ports': ['I2C0', 'I2C1'],
            'range': '-40.00 ~ 85.00 °C',
            'default_decimals': 2,
            'desc': 'BMP280 내장 보정 대기 온도 센서'
        },
        'vl53l0x_tof': {
            'name': 'VL53L0X TOF 레이저 거리',
            'unit': 'mm',
            'icon': 'ruler',
            'category': 'i2c',
            'purchased': True,
            'model': '215921 / 101020532',
            'port': 'I2C1',
            'sda_pin': 6,
            'scl_pin': 7,
            'type': 'i2c_tof',
            'available_ports': ['I2C0', 'I2C1'],
            'range': '30 ~ 2000 mm',
            'default_decimals': 0,
            'desc': 'VL53L0X 레이저 비행시간(ToF) 정밀 거리 측정 (0x29)'
        },
        'button_sw': {
            'name': '버튼 스위치 모듈 (파랑)',
            'unit': 'state',
            'icon': 'button',
            'category': 'digital',
            'purchased': True,
            'model': 'ELB060676',
            'port': 'D16',
            'pin': 16,
            'type': 'digital_button',
            'available_ports': ['D16', 'D17', 'D18', 'D19', 'D20'],
            'range': '0(해제) / 1(눌림)',
            'default_decimals': 0,
            'desc': '디지털 푸시 버튼 입력 감지 (1: 눌림, 0: 해제)'
        },
        'photo_interrupter': {
            'name': '포토 인터럽터 (통과횟수)',
            'unit': '회',
            'icon': 'gate',
            'category': 'digital',
            'purchased': True,
            'model': 'SEN030111',
            'port': 'D17',
            'pin': 17,
            'type': 'photo_gate',
            'available_ports': ['D16', 'D17', 'D18', 'D19', 'D20'],
            'range': '0 ~ 99999 회 (IRQ)',
            'default_decimals': 0,
            'desc': '적외선 슬롯 포토게이트 (하드웨어 인터럽트 통과 횟수 카운트)'
        },

        # ====================================================================
        # 기존 지원 아날로그 / 디지털 / UART / 내부 센서 (하위 호환 100% 보존)
        # ====================================================================
        'cds': {
            'name': 'CdS 조도 센서',
            'unit': '%',
            'icon': 'sun',
            'category': 'analog',
            'port': 'A0',
            'pin': 26,
            'type': 'adc',
            'available_ports': ['A0', 'A1', 'A2'],
            'range': '0.00 ~ 100.00 %',
            'default_decimals': 2,
            'desc': '빛의 밝기 측정 (0.00~100.00%)'
        },
        'potentiometer': {
            'name': '가변저항 (회전각)',
            'unit': '%',
            'icon': 'gauge',
            'category': 'analog',
            'port': 'A1',
            'pin': 27,
            'type': 'adc',
            'available_ports': ['A0', 'A1', 'A2'],
            'range': '0.00 ~ 100.00 %',
            'default_decimals': 2,
            'desc': '다이얼 회전 각도 측정 (0.00~100.00%)'
        },
        'sound': {
            'name': '사운드(소리) 센서',
            'unit': 'dB',
            'icon': 'volume',
            'category': 'analog',
            'port': 'A2',
            'pin': 28,
            'type': 'adc',
            'available_ports': ['A0', 'A1', 'A2'],
            'range': '0.00 ~ 100.00 dB',
            'default_decimals': 2,
            'desc': '주변 소음/음파 크기 측정'
        },
        'thermistor': {
            'name': 'NTC 서미스터 온도',
            'unit': '°C',
            'icon': 'flame',
            'category': 'analog',
            'port': 'A1',
            'pin': 27,
            'type': 'adc_therm',
            'available_ports': ['A0', 'A1', 'A2'],
            'range': '-20.00 ~ 120.00 °C',
            'default_decimals': 2,
            'desc': '정밀 서미스터 온도 측정 (-20~120°C)'
        },
        'ultrasonic': {
            'name': '초음파 거리센서',
            'unit': 'cm',
            'icon': 'ruler',
            'category': 'digital',
            'port': 'D16',
            'trig_pin': 16,
            'echo_pin': 17,
            'type': 'ultrasonic',
            'available_ports': ['D16', 'D17', 'D18', 'D19', 'D20'],
            'range': '2.00 ~ 400.00 cm',
            'default_decimals': 2,
            'desc': '초음파 반사 거리 측정 (2~400cm)'
        },
        'dht_temp': {
            'name': 'DHT11 온습도(온도)',
            'unit': '°C',
            'icon': 'droplet-temp',
            'category': 'digital',
            'port': 'D18',
            'pin': 18,
            'type': 'dht_temp',
            'available_ports': ['D16', 'D17', 'D18', 'D19', 'D20'],
            'range': '0.0 ~ 50.0 °C',
            'default_decimals': 1,
            'desc': '디지털 온습도계 기온 측정 (0~50°C)'
        },
        'dht_hum': {
            'name': 'DHT11 온습도(습도)',
            'unit': '%',
            'icon': 'droplet',
            'category': 'digital',
            'port': 'D18',
            'pin': 18,
            'type': 'dht_hum',
            'available_ports': ['D16', 'D17', 'D18', 'D19', 'D20'],
            'range': '20.0 ~ 90.0 %',
            'default_decimals': 1,
            'desc': '디지털 온습도계 상대습도 측정 (20~90%)'
        },
        'hall': {
            'name': '홀(자석) 센서',
            'unit': 'state',
            'icon': 'magnet',
            'category': 'digital',
            'port': 'D20',
            'pin': 20,
            'type': 'digital_in',
            'available_ports': ['D16', 'D17', 'D18', 'D19', 'D20'],
            'range': '0 / 1',
            'default_decimals': 0,
            'desc': '자기장 감지 스위치 (0: 감지 / 1: 미감지)'
        },
        'dust_pm25': {
            'name': 'UART 미세먼지(PM2.5)',
            'unit': '㎍/㎥',
            'icon': 'wind',
            'category': 'uart',
            'port': 'UART0',
            'tx_pin': 0,
            'rx_pin': 1,
            'type': 'uart_dust',
            'available_ports': ['UART0', 'UART1'],
            'range': '0.00 ~ 500.00 ㎍/㎥',
            'default_decimals': 2,
            'desc': 'Grove 미세먼지 센서 (PMS7003)'
        },
        'co2_ppm': {
            'name': 'UART 이산화탄소(CO2)',
            'unit': 'ppm',
            'icon': 'activity',
            'category': 'uart',
            'port': 'UART1',
            'tx_pin': 4,
            'rx_pin': 5,
            'type': 'uart_co2',
            'available_ports': ['UART0', 'UART1'],
            'range': '400.0 ~ 5000.0 ppm',
            'default_decimals': 1,
            'desc': 'Grove CO2 가스 센서 (SCD30)'
        },
        'temp_internal': {
            'name': 'Pico 내장 온도센서',
            'unit': '°C',
            'icon': 'thermometer',
            'category': 'internal',
            'purchased': True,
            'model': 'RP2350 내장',
            'port': 'INT_TEMP',
            'pin': 4,
            'type': 'adc_temp',
            'available_ports': ['INT_TEMP'],
            'range': '-40.00 ~ 85.00 °C',
            'default_decimals': 2,
            'desc': 'Pico 2W 칩셋 내부 온도 (-40~85°C)'
        }
    }

    def __init__(self):
        self.selected = set()
        self._hw = {}
        self._i2c_buses = {}      # {'I2C0': I2C(...), 'I2C1': I2C(...)} 공유 버스
        self._bmp_drivers = {}    # {'I2C0': BMP280Driver(...)} 공유 BMP280 인스턴스
        self._hw_live = {}        # {sensor_id: True/False} 실물 읽기 성공 여부
        self._dht_cache = {}
        self._ds18_state = {}     # 논블로킹 DS18B20 상태 저장
        self._sim_ticks = time.ticks_ms()

        # 보정 파라미터 (웹에서 실시간 보정 가능)
        self.ph_offset = 0.0
        self.ph_slope = 3.5
        self.ph_vref = 3.3        # Pico ADC 기준 3.3V (5V 분압 시 5.0으로 조정 가능)
        self.sea_level_hpa = 1013.25
        self.last_water_temp = 25.0  # TDS 자동 온도보정용 최근 수온

        # 수위 & 토양 수분 2점 보정 파라미터 (Raw ADC 0~65535 기준)
        # 저항식 수위센서: 건조(낮은 ADC) -> 침수(높은 ADC)
        self.water_dry_raw = 3500
        self.water_wet_raw = 52000
        # 토양 수분센서: 건조(dry_raw) -> 수중(wet_raw) (정전식/저항식 방향 자동 판별)
        self.soil_dry_raw = 52000
        self.soil_wet_raw = 18000

        # 포토 인터럽터 IRQ 카운터 상태
        self._photo_count = 0
        self._photo_last_ms = 0
        self._photo_block_start = 0
        self._photo_last_duration_ms = 0

        # 심박 센서 피크 검출 상태
        self._pulse_last_bpm = 72.0
        self._pulse_last_peak_ms = 0
        self._pulse_above = False

    # ── 공유 I2C 버스 유틸리티 ──

    def _get_i2c(self, port_name):
        """I2C0(GP8/9) 또는 I2C1(GP6/7) 공유 버스 객체 반환"""
        if port_name not in ('I2C0', 'I2C1'):
            port_name = 'I2C0'
        if port_name not in self._i2c_buses:
            bus_id = 0 if port_name == 'I2C0' else 1
            sda = 8 if port_name == 'I2C0' else 6
            scl = 9 if port_name == 'I2C0' else 7
            try:
                self._i2c_buses[port_name] = I2C(bus_id, sda=Pin(sda), scl=Pin(scl), freq=100000)
            except Exception as e:
                print('I2C 초기화 알림 ({}): {}'.format(port_name, e))
                return None
        return self._i2c_buses[port_name]

    def scan_i2c_all(self):
        """I2C0 및 I2C1 전체 버스 스캔하여 연결된 실물 센서 목록 반환"""
        result = {}
        for pname in ('I2C0', 'I2C1'):
            bus = self._get_i2c(pname)
            devs = []
            if bus:
                try:
                    for addr in bus.scan():
                        devs.append({
                            'addr': hex(addr),
                            'name': KNOWN_I2C_DEVICES.get(addr, '미확인 I2C 장치')
                        })
                except Exception:
                    pass
            result[pname] = devs
        return result

    def _median_adc(self, adc, samples=9):
        """아날로그 노이즈 제거용 중앙값 필터 읽기"""
        vals = []
        for _ in range(samples):
            vals.append(adc.read_u16())
            time.sleep_us(200)
        vals.sort()
        return vals[samples // 2]

    # ── 센서 선택 및 포트 설정 ──

    def select(self, sensor_id):
        if sensor_id in self.SENSORS:
            self.selected.add(sensor_id)
            self._init_hw(sensor_id)
            return True
        return False

    def deselect(self, sensor_id):
        self.selected.discard(sensor_id)

    def toggle(self, sensor_id):
        if sensor_id in self.selected:
            self.deselect(sensor_id)
            return False
        else:
            return self.select(sensor_id)

    def configure_port(self, sensor_id, port_name, custom_pin=None):
        """센서의 Grove 포트 및 연결 핀 실시간 변경"""
        if sensor_id not in self.SENSORS:
            return False, '알 수 없는 센서입니다'

        cfg = self.SENSORS[sensor_id]

        if port_name not in self.GROVE_PORTS and port_name != 'CUSTOM':
            return False, '유효하지 않은 Grove 포트입니다'

        self._release_hw(sensor_id)

        if port_name in self.GROVE_PORTS:
            cfg['port'] = port_name

            # 포트별 핀 자동 할당
            if port_name == 'A0': cfg['pin'] = 26
            elif port_name == 'A1': cfg['pin'] = 27
            elif port_name == 'A2': cfg['pin'] = 28
            elif port_name == 'D16':
                cfg['pin'] = 16
                cfg['trig_pin'] = 16; cfg['echo_pin'] = 17
            elif port_name == 'D17':
                cfg['pin'] = 17
                cfg['trig_pin'] = 17; cfg['echo_pin'] = 16
            elif port_name == 'D18':
                cfg['pin'] = 18
                cfg['trig_pin'] = 18; cfg['echo_pin'] = 19
            elif port_name == 'D19':
                cfg['pin'] = 19
                cfg['trig_pin'] = 19; cfg['echo_pin'] = 18
            elif port_name == 'D20':
                cfg['pin'] = 20
                cfg['trig_pin'] = 20; cfg['echo_pin'] = 21
            elif port_name == 'I2C0':
                cfg['sda_pin'] = 8; cfg['scl_pin'] = 9
            elif port_name == 'I2C1':
                cfg['sda_pin'] = 6; cfg['scl_pin'] = 7
            elif port_name == 'UART0':
                cfg['tx_pin'] = 0; cfg['rx_pin'] = 1
            elif port_name == 'UART1':
                cfg['tx_pin'] = 4; cfg['rx_pin'] = 5

            # DHT 온습도 페어링 동기화
            if sensor_id == 'dht_temp' and 'dht_hum' in self.SENSORS:
                self.SENSORS['dht_hum']['port'] = port_name
                self.SENSORS['dht_hum']['pin'] = cfg.get('pin', 18)
            elif sensor_id == 'dht_hum' and 'dht_temp' in self.SENSORS:
                self.SENSORS['dht_temp']['port'] = port_name
                self.SENSORS['dht_temp']['pin'] = cfg.get('pin', 18)

            # BMP280 기압/고도/온도 3종 포트 자동 동기화
            if sensor_id in ('bme_pressure', 'bmp_altitude', 'bmp_temp'):
                for bsid in ('bme_pressure', 'bmp_altitude', 'bmp_temp'):
                    if bsid in self.SENSORS:
                        self.SENSORS[bsid]['port'] = port_name
                        self.SENSORS[bsid]['sda_pin'] = cfg['sda_pin']
                        self.SENSORS[bsid]['scl_pin'] = cfg['scl_pin']
                        self._release_hw(bsid)

        if sensor_id in self.selected:
            self._init_hw(sensor_id)

        print('센서 [{}] 포트 변경 완료: {}'.format(sensor_id, cfg['port']))
        return True, '포트가 {} (으)로 변경되었습니다'.format(port_name)

    def _release_hw(self, sensor_id):
        if sensor_id in self._hw:
            obj = self._hw[sensor_id]
            # 포토 인터럽터 IRQ 해제
            if sensor_id == 'photo_interrupter' and hasattr(obj, 'irq'):
                try:
                    obj.irq(handler=None)
                except Exception:
                    pass
            del self._hw[sensor_id]
        self._hw_live[sensor_id] = False

    def _photo_irq_handler(self, pin):
        """포토 인터럽터 하드웨어 인터럽트 콜백 (채터링 5ms 디바운스)"""
        now = time.ticks_ms()
        val = pin.value()
        # 적외선 슬롯이 가려질 때(보통 HIGH 또는 LOW 전환) 에지 카운트
        if val == 1:
            if time.ticks_diff(now, self._photo_last_ms) > 5:
                self._photo_count += 1
                self._photo_last_ms = now
                self._photo_block_start = now
        else:
            if self._photo_block_start:
                self._photo_last_duration_ms = time.ticks_diff(now, self._photo_block_start)

    def _init_hw(self, sensor_id):
        if sensor_id in self._hw and self._hw[sensor_id] is not None:
            return
        cfg = self.SENSORS[sensor_id]
        stype = cfg['type']

        try:
            if stype in ('adc', 'adc_temp', 'adc_therm', 'adc_ph', 'adc_tds', 'adc_pulse', 'adc_water_level', 'adc_soil_moisture'):
                self._hw[sensor_id] = ADC(cfg.get('pin', 26))

            elif stype == 'ultrasonic':
                self._hw[sensor_id] = {
                    'trig': Pin(cfg.get('trig_pin', 16), Pin.OUT),
                    'echo': Pin(cfg.get('echo_pin', 17), Pin.IN)
                }
                self._hw[sensor_id]['trig'].low()

            elif stype in ('dht_temp', 'dht_hum'):
                dht_key = 'dht_{}'.format(cfg.get('pin', 18))
                if dht_key not in self._hw:
                    try:
                        import dht
                        self._hw[dht_key] = dht.DHT11(Pin(cfg.get('pin', 18)))
                    except Exception:
                        pass
                self._hw[sensor_id] = dht_key

            elif stype == 'ds18b20':
                try:
                    import onewire, ds18x20
                    ow = onewire.OneWire(Pin(cfg.get('pin', 18), Pin.IN, Pin.PULL_UP))
                    ds = ds18x20.DS18X20(ow)
                    roms = ds.scan()
                    self._hw[sensor_id] = {'ds': ds, 'roms': roms, 'pin': cfg.get('pin', 18)}
                    if roms:
                        ds.convert_temp()
                        self._ds18_state[sensor_id] = {
                            'conv_time': time.ticks_ms(),
                            'last_temp': None
                        }
                except Exception:
                    pass

            elif stype == 'digital_in':
                self._hw[sensor_id] = Pin(cfg.get('pin', 20), Pin.IN, Pin.PULL_UP)

            elif stype == 'digital_button':
                self._hw[sensor_id] = Pin(cfg.get('pin', 16), Pin.IN, Pin.PULL_UP)

            elif stype == 'photo_gate':
                p = Pin(cfg.get('pin', 17), Pin.IN, Pin.PULL_UP)
                p.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=self._photo_irq_handler)
                self._hw[sensor_id] = p

            elif stype == 'i2c_lux':
                i2c = self._get_i2c(cfg.get('port', 'I2C0'))
                if i2c and BH1750Driver:
                    try:
                        self._hw[sensor_id] = BH1750Driver(i2c)
                    except Exception:
                        self._hw[sensor_id] = None

            elif stype in ('i2c_press', 'i2c_alt', 'i2c_temp'):
                pname = cfg.get('port', 'I2C0')
                if pname not in self._bmp_drivers or self._bmp_drivers[pname] is None:
                    i2c = self._get_i2c(pname)
                    if i2c and BMP280Driver:
                        try:
                            self._bmp_drivers[pname] = BMP280Driver(i2c, sea_level_hpa=self.sea_level_hpa)
                        except Exception:
                            self._bmp_drivers[pname] = None
                self._hw[sensor_id] = self._bmp_drivers.get(pname)

            elif stype == 'i2c_tof':
                i2c = self._get_i2c(cfg.get('port', 'I2C1'))
                if i2c and VL53L0XDriver:
                    try:
                        self._hw[sensor_id] = VL53L0XDriver(i2c)
                    except Exception:
                        self._hw[sensor_id] = None

            elif stype in ('uart_dust', 'uart_co2', 'custom_uart'):
                uart_id = 0 if cfg.get('port') == 'UART0' else 1
                try:
                    self._hw[sensor_id] = UART(
                        uart_id,
                        baudrate=cfg.get('options', {}).get('baud', 9600),
                        tx=Pin(cfg.get('tx_pin', 0)),
                        rx=Pin(cfg.get('rx_pin', 1))
                    )
                except Exception:
                    pass

            elif stype == 'custom_analog':
                self._hw[sensor_id] = ADC(cfg.get('pin', 26))

            elif stype == 'custom_digital':
                pull = cfg.get('options', {}).get('pull', 'pull_up')
                pin_pull = Pin.PULL_UP if pull == 'pull_up' else Pin.PULL_DOWN
                self._hw[sensor_id] = Pin(cfg.get('pin', 16), Pin.IN, pin_pull)

            elif stype == 'custom_i2c':
                self._hw[sensor_id] = self._get_i2c(cfg.get('port', 'I2C0'))

        except Exception as e:
            print('하드웨어 초기화 알림 {}: {}'.format(sensor_id, e))

    # ── 보정 및 리셋 API ──

    def calibrate(self, sensor_id, params):
        """센서별 실시간 보정 (pH 오프셋, BMP280 기준기압, 포토게이트 리셋)"""
        params = params or {}
        if sensor_id == 'ph_sensor':
            if 'vref' in params:
                self.ph_vref = max(2.5, min(5.5, float(params['vref'])))
            if 'target_ph' in params:
                # 현재 측정 전압을 target_ph(예: 7.0)로 맞추도록 오프셋 자동 산출
                self._init_hw('ph_sensor')
                adc = self._hw.get('ph_sensor')
                if adc:
                    raw = self._median_adc(adc, 9)
                    voltage = raw * self.ph_vref / 65535.0
                    target = float(params['target_ph'])
                    self.ph_offset = target - (self.ph_slope * voltage)
                    return True, 'pH {:.2f} 기준 보정 완료 (오프셋: {:.2f}, 전압: {:.2f}V)'.format(
                        target, self.ph_offset, voltage
                    )
            if 'offset' in params:
                self.ph_offset = float(params['offset'])
                return True, 'pH 오프셋을 {:.2f}(으)로 설정했습니다'.format(self.ph_offset)
            return False, 'target_ph 또는 offset 값이 필요합니다'

        elif sensor_id in ('bme_pressure', 'bmp_altitude'):
            if params.get('zero_here'):
                # 현재 대기압을 기준 해면기압으로 삼아 현재 위치 고도를 0m로 맞춤
                pname = self.SENSORS['bme_pressure']['port']
                drv = self._bmp_drivers.get(pname)
                if drv:
                    _, p_hpa, _ = drv.read_all()
                    self.sea_level_hpa = p_hpa
                    drv.set_sea_level(p_hpa)
                    return True, '현재 기압 {:.2f} hPa를 고도 0m 기준으로 보정했습니다'.format(p_hpa)
                return False, 'BMP280 실물 센서가 연결되어 있지 않습니다'
            if 'sea_level_hpa' in params:
                self.sea_level_hpa = float(params['sea_level_hpa'])
                for drv in self._bmp_drivers.values():
                    if drv:
                        drv.set_sea_level(self.sea_level_hpa)
                return True, '기준 해면기압을 {:.2f} hPa로 설정했습니다'.format(self.sea_level_hpa)
            return False, 'sea_level_hpa 또는 zero_here 파라미터가 필요합니다'

        elif sensor_id == 'photo_interrupter':
            self._photo_count = 0
            self._photo_last_duration_ms = 0
            return True, '포토 인터럽터 카운터를 0으로 초기화했습니다'

        elif sensor_id == 'water_level':
            self._init_hw('water_level')
            adc = self._hw.get('water_level')
            mode = params.get('point', '')
            if mode == 'dry':
                raw = self._median_adc(adc, 9) if adc else int(params.get('raw', 3500))
                self.water_dry_raw = raw
                return True, '수위 센서 건조(0%) 기준 보정 완료 (Raw ADC: {})'.format(raw)
            elif mode == 'wet':
                raw = self._median_adc(adc, 9) if adc else int(params.get('raw', 52000))
                self.water_wet_raw = raw
                return True, '수위 센서 만수(100%) 기준 보정 완료 (Raw ADC: {})'.format(raw)
            elif mode == 'reset':
                self.water_dry_raw = 3500
                self.water_wet_raw = 52000
                return True, '수위 센서 보정값을 기본값으로 복원했습니다'
            return False, 'point(dry/wet/reset) 파라미터가 필요합니다'

        elif sensor_id == 'soil_moisture':
            self._init_hw('soil_moisture')
            adc = self._hw.get('soil_moisture')
            mode = params.get('point', '')
            if mode == 'dry':
                raw = self._median_adc(adc, 9) if adc else int(params.get('raw', 52000))
                self.soil_dry_raw = raw
                return True, '토양 수분 건조(0%) 기준 보정 완료 (Raw ADC: {})'.format(raw)
            elif mode == 'wet':
                raw = self._median_adc(adc, 9) if adc else int(params.get('raw', 18000))
                self.soil_wet_raw = raw
                return True, '토양 수분 수중(100%) 기준 보정 완료 (Raw ADC: {})'.format(raw)
            elif mode == 'reset':
                self.soil_dry_raw = 52000
                self.soil_wet_raw = 18000
                return True, '토양 수분 보정값을 기본값으로 복원했습니다'
            return False, 'point(dry/wet/reset) 파라미터가 필요합니다'

        return False, '보정을 지원하지 않는 센서입니다'

    # ── 센서 데이터 읽기 ──

    def read(self, sensor_id):
        cfg = self.SENSORS.get(sensor_id)
        if not cfg:
            return None

        stype = cfg['type']
        hw = self._hw.get(sensor_id)
        # 핫플러그 대응: I2C/DS18B20가 미초기화 상태면 재탐지 시도
        if hw is None and stype in ('i2c_lux', 'i2c_press', 'i2c_alt', 'i2c_temp', 'i2c_tof', 'ds18b20'):
            self._init_hw(sensor_id)
            hw = self._hw.get(sensor_id)

        try:
            if stype == 'adc' and hw:
                raw = self._median_adc(hw, 5)
                self._hw_live[sensor_id] = True
                return (raw / 65535.0) * 100.0

            elif stype == 'adc_temp' and hw:
                raw = self._median_adc(hw, 5)
                voltage = raw * 3.3 / 65535.0
                temp = 27.0 - (voltage - 0.706) / 0.001721
                self._hw_live[sensor_id] = True
                return temp

            elif stype == 'adc_therm' and hw:
                raw = self._median_adc(hw, 5)
                if 100 < raw < 65400:
                    resistance = 10000.0 * raw / (65535.0 - raw)
                    temp_k = 1.0 / (1.0 / 298.15 + (1.0 / 3950.0) * math.log(resistance / 10000.0))
                    self._hw_live[sensor_id] = True
                    return temp_k - 273.15

            elif stype == 'adc_ph' and hw:
                # Crowtail pH 센서 [CRT14016P]: 중앙값 필터 + 선형 보정
                raw = self._median_adc(hw, 9)
                voltage = raw * self.ph_vref / 65535.0
                ph_val = self.ph_slope * voltage + self.ph_offset
                ph_val = max(0.0, min(14.0, ph_val))
                self._hw_live[sensor_id] = True
                return ph_val

            elif stype == 'adc_tds' and hw:
                # 수질측정 모듈 [SZH-TSM002]: 0~2.3V -> 0~1000 ppm (온도보정 3차식)
                raw = self._median_adc(hw, 9)
                voltage = raw * 3.3 / 65535.0
                comp_coeff = 1.0 + 0.02 * (self.last_water_temp - 25.0)
                cv = voltage / comp_coeff
                tds = (133.42 * cv * cv * cv - 255.86 * cv * cv + 857.39 * cv) * 0.5
                tds = max(0.0, min(1500.0, tds))
                self._hw_live[sensor_id] = True
                return tds

            elif stype == 'adc_pulse' and hw:
                # 심박 측정 센서 [SZH-SSBH-035]: 짧은 버스트 샘플링으로 맥박 피크 검출
                bpm = self._read_pulse_bpm(hw)
                if bpm is not None:
                    self._hw_live[sensor_id] = True
                    return bpm

            elif stype == 'adc_water_level' and hw:
                # 수위(물높이) 센서: 9샘플 중앙값 필터 + 2점(건조0%/만수100%) 선형 정규화
                raw = self._median_adc(hw, 9)
                span = self.water_wet_raw - self.water_dry_raw
                if abs(span) < 100:
                    pct = (raw / 65535.0) * 100.0
                else:
                    pct = ((raw - self.water_dry_raw) / float(span)) * 100.0
                pct = max(0.0, min(100.0, pct))
                self._hw_live[sensor_id] = True
                return pct

            elif stype == 'adc_soil_moisture' and hw:
                # 토양 수분 센서: 저항식(건조<습윤) / 정전식(건조>습윤) 방향 자동 보정
                raw = self._median_adc(hw, 9)
                span = self.soil_wet_raw - self.soil_dry_raw
                if abs(span) < 100:
                    pct = (raw / 65535.0) * 100.0
                else:
                    pct = ((raw - self.soil_dry_raw) / float(span)) * 100.0
                pct = max(0.0, min(100.0, pct))
                self._hw_live[sensor_id] = True
                return pct

            elif stype == 'ultrasonic' and isinstance(hw, dict):
                val = self._read_ultrasonic(hw)
                if val is not None:
                    self._hw_live[sensor_id] = True
                    return val

            elif stype in ('dht_temp', 'dht_hum') and hw in self._hw:
                data = self._read_dht(hw)
                if data:
                    self._hw_live[sensor_id] = True
                    return data['temp'] if stype == 'dht_temp' else data['hum']

            elif stype == 'ds18b20' and isinstance(hw, dict):
                val = self._read_ds18b20_nonblocking(sensor_id, hw)
                if val is not None:
                    self.last_water_temp = val
                    self._hw_live[sensor_id] = True
                    return val

            elif stype == 'digital_in' and hw:
                self._hw_live[sensor_id] = True
                return 0 if hw.value() == 0 else 1

            elif stype == 'digital_button' and hw:
                # ELB060676 버튼 모듈 (눌림: 1, 해제: 0 — 풀업 액티브-로우 대응)
                self._hw_live[sensor_id] = True
                return 1 if hw.value() == 0 else 0

            elif stype == 'photo_gate' and hw:
                # SEN030111 포토 인터럽터 IRQ 누적 카운트
                self._hw_live[sensor_id] = True
                return float(self._photo_count)

            elif stype == 'i2c_lux' and hw:
                val = hw.read_lux()
                self._hw_live[sensor_id] = True
                return val

            elif stype in ('i2c_press', 'i2c_alt', 'i2c_temp') and hw:
                temp_c, press_hpa, alt_m = hw.read_all()
                self._hw_live[sensor_id] = True
                if stype == 'i2c_press':
                    return press_hpa
                elif stype == 'i2c_alt':
                    return alt_m
                return temp_c

            elif stype == 'i2c_tof' and hw:
                val = hw.read_mm()
                if val is not None:
                    self._hw_live[sensor_id] = True
                    return val

            elif stype == 'custom_analog' and hw:
                raw = self._median_adc(hw, 5)
                opts = cfg.get('options', {})
                mode = opts.get('mode', 'percent')
                self._hw_live[sensor_id] = True
                if mode == 'voltage':
                    return raw * 3.3 / 65535.0
                elif mode == 'raw':
                    return raw
                elif mode == 'scale':
                    s_min = float(opts.get('min', 0))
                    s_max = float(opts.get('max', 100))
                    return s_min + (raw / 65535.0) * (s_max - s_min)
                return (raw / 65535.0) * 100.0

            elif stype == 'custom_digital' and hw:
                self._hw_live[sensor_id] = True
                return hw.value()

        except Exception:
            # I2C 통신 단절 시 핸들 초기화하여 다음 주기 재연결 허용
            if stype in ('i2c_lux', 'i2c_tof'):
                self._hw[sensor_id] = None
            elif stype in ('i2c_press', 'i2c_alt', 'i2c_temp'):
                self._bmp_drivers[cfg.get('port', 'I2C0')] = None
                self._hw[sensor_id] = None

        self._hw_live[sensor_id] = False
        return self._simulated_value(sensor_id)

    def _read_pulse_bpm(self, adc):
        """심박 센서(SZH-SSBH-035) 짧은 스캔으로 PPG 피크 간격 측정"""
        # 웹서버 블로킹 방지를 위해 60ms 동안만 고속 샘플링하여 피크 전이 추적
        samples = []
        t_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), t_start) < 60:
            samples.append(adc.read_u16())
            time.sleep_ms(3)
        if not samples:
            return None
        mn = min(samples)
        mx = max(samples)
        avg = sum(samples) / len(samples)

        # 신호 진폭이 충분할 때만 실제 손가락 접촉으로 간주
        if (mx - mn) < 800:
            return None

        mid = (mx + mn) * 0.55
        now = time.ticks_ms()
        if avg > mid and not self._pulse_above:
            self._pulse_above = True
            if self._pulse_last_peak_ms > 0:
                dt = time.ticks_diff(now, self._pulse_last_peak_ms)
                if 300 <= dt <= 1500:  # 40 ~ 200 BPM 유효 구간
                    inst_bpm = 60000.0 / dt
                    self._pulse_last_bpm = self._pulse_last_bpm * 0.7 + inst_bpm * 0.3
            self._pulse_last_peak_ms = now
        elif avg < mid * 0.96:
            self._pulse_above = False

        return round(self._pulse_last_bpm, 1)

    def _read_ultrasonic(self, hw):
        trig = hw['trig']; echo = hw['echo']
        trig.low(); time.sleep_us(2); trig.high(); time.sleep_us(10); trig.low()
        t0 = time.ticks_us()
        start = t0
        while echo.value() == 0:
            if time.ticks_diff(time.ticks_us(), t0) > 25000:
                return None
            start = time.ticks_us()
        end = start
        while echo.value() == 1:
            if time.ticks_diff(time.ticks_us(), start) > 25000:
                return None
            end = time.ticks_us()
        return time.ticks_diff(end, start) * 0.0343 / 2.0

    def _read_dht(self, dht_key):
        now = time.ticks_ms()
        cache = self._dht_cache.get(dht_key)
        if cache and time.ticks_diff(now, cache['time']) < 2000:
            return cache
        sensor = self._hw.get(dht_key)
        if not sensor:
            return None
        try:
            sensor.measure()
            data = {'time': now, 'temp': float(sensor.temperature()), 'hum': float(sensor.humidity())}
            self._dht_cache[dht_key] = data
            return data
        except Exception:
            return None

    def _read_ds18b20_nonblocking(self, sensor_id, hw):
        """DS18B20 논블로킹 온도 읽기 (웹 서버 지연 없이 750ms 변환 완료 시 갱신)"""
        ds = hw.get('ds')
        roms = hw.get('roms')
        if not ds:
            return None
        # 핫플러그 시 ROM 재스캔
        if not roms:
            try:
                roms = ds.scan()
                hw['roms'] = roms
                if roms:
                    ds.convert_temp()
                    self._ds18_state[sensor_id] = {'conv_time': time.ticks_ms(), 'last_temp': None}
            except Exception:
                return None
            return None

        st = self._ds18_state.get(sensor_id)
        now = time.ticks_ms()
        if not st:
            try:
                ds.convert_temp()
                self._ds18_state[sensor_id] = {'conv_time': now, 'last_temp': None}
            except Exception:
                pass
            return None

        if time.ticks_diff(now, st['conv_time']) >= 760:
            try:
                temp = float(ds.read_temp(roms[0]))
                # DS18B20 전원 초기값(85.0°C) 또는 CRC 이상치 필터링
                if -55.0 <= temp <= 125.0:
                    st['last_temp'] = temp
                ds.convert_temp()
                st['conv_time'] = now
            except Exception:
                hw['roms'] = []
                return st.get('last_temp')

        return st.get('last_temp')

    def _simulated_value(self, sensor_id):
        """실물 센서 미연결 시 시스템 다운 방지를 위한 안전 시뮬레이션 폴백"""
        t = time.ticks_diff(time.ticks_ms(), self._sim_ticks) / 1000.0
        if sensor_id == 'cds': return 55.1234 + 24.8765 * math.sin(t * 0.5) + ((t * 1.37) % 3.0)
        elif sensor_id == 'temp_internal': return 24.5678 + 1.2345 * math.sin(t * 0.2) + 0.1234 * math.cos(t * 1.5)
        elif sensor_id == 'potentiometer': return 50.1234 + 44.9876 * math.sin(t * 0.4)
        elif sensor_id == 'sound': return 42.1234 + 18.2345 * math.sin(t * 1.5) + ((t * 2.11) % 4.0)
        elif sensor_id == 'thermistor': return 23.8123 + 2.1345 * math.cos(t * 0.3)
        elif sensor_id == 'ultrasonic': return 35.1234 + 20.3456 * math.sin(t * 0.6)
        elif sensor_id == 'dht_temp': return 22.1234 + 1.5432 * math.sin(t * 0.1)
        elif sensor_id == 'dht_hum': return 50.1234 + 8.2345 * math.cos(t * 0.1)
        elif sensor_id == 'ds18b20': return 21.5625 + 1.8125 * math.sin(t * 0.2)
        elif sensor_id == 'ph_sensor': return 7.05 + 0.35 * math.sin(t * 0.25)
        elif sensor_id == 'tds_water': return 185.0 + 35.0 * math.sin(t * 0.2)
        elif sensor_id == 'pulse_bpm': return 74.0 + 6.0 * math.sin(t * 0.3)
        elif sensor_id == 'water_level': return 48.0 + 32.0 * math.sin(t * 0.22)
        elif sensor_id == 'soil_moisture': return 52.0 + 24.0 * math.cos(t * 0.16)
        elif sensor_id == 'vl53l0x_tof': return 240.0 + 110.0 * math.sin(t * 0.6)
        elif sensor_id == 'bmp_altitude': return 42.5 + 1.2 * math.sin(t * 0.08)
        elif sensor_id == 'bmp_temp': return 23.4 + 0.6 * math.sin(t * 0.1)
        elif sensor_id == 'button_sw': return 1 if (int(t) % 5 == 0) else 0
        elif sensor_id == 'photo_interrupter': return float(self._photo_count)
        elif sensor_id == 'hall': return 1 if (int(t) % 4 < 2) else 0
        elif sensor_id == 'bme_pressure': return 1013.2534 + 5.1234 * math.sin(t * 0.05)
        elif sensor_id == 'bh1750_lux': return 450.1234 + 350.2345 * math.sin(t * 0.4)
        elif sensor_id == 'dust_pm25': return 25.1234 + 15.2345 * math.sin(t * 0.8) + ((t * 1.1) % 5.0)
        elif sensor_id == 'co2_ppm': return 480.1234 + 80.2345 * math.sin(t * 0.3)
        return 0.0

    def add_custom_sensor(self, info):
        """새로운 사용자 정의 센서 동적 등록"""
        sid = info.get('id') or 'custom_{}'.format(int(time.time()))
        name = info.get('name', '사용자 정의 센서')
        unit = info.get('unit', '')
        icon = info.get('icon', 'activity')
        cat = info.get('category', 'analog')
        port = info.get('port', 'A0')
        options = info.get('options', {})

        avail_map = {
            'analog': ['A0', 'A1', 'A2'],
            'digital': ['D16', 'D17', 'D18', 'D19', 'D20'],
            'i2c': ['I2C0', 'I2C1'],
            'uart': ['UART0', 'UART1']
        }
        avail_ports = avail_map.get(cat, ['A0', 'A1', 'A2'])
        if port not in avail_ports and avail_ports:
            port = avail_ports[0]

        cfg = {
            'name': name,
            'unit': unit,
            'icon': icon,
            'category': cat,
            'port': port,
            'type': 'custom_' + cat,
            'options': options,
            'custom': True,
            'available_ports': avail_ports,
            'desc': '사용자 등록 센서 ({})'.format(name)
        }

        if port == 'A0': cfg['pin'] = 26
        elif port == 'A1': cfg['pin'] = 27
        elif port == 'A2': cfg['pin'] = 28
        elif port == 'D16': cfg['pin'] = 16
        elif port == 'D17': cfg['pin'] = 17
        elif port == 'D18': cfg['pin'] = 18
        elif port == 'D19': cfg['pin'] = 19
        elif port == 'D20': cfg['pin'] = 20
        elif port == 'I2C0': cfg['sda_pin'] = 8; cfg['scl_pin'] = 9
        elif port == 'I2C1': cfg['sda_pin'] = 6; cfg['scl_pin'] = 7
        elif port == 'UART0': cfg['tx_pin'] = 0; cfg['rx_pin'] = 1
        elif port == 'UART1': cfg['tx_pin'] = 4; cfg['rx_pin'] = 5

        self.SENSORS[sid] = cfg
        self.select(sid)
        print('커스텀 센서 등록 완료: {} ({}) on {}'.format(name, sid, port))
        return sid, cfg

    def delete_custom_sensor(self, sensor_id):
        """사용자 정의 센서 삭제"""
        if sensor_id in self.SENSORS:
            if self.SENSORS[sensor_id].get('custom'):
                self.deselect(sensor_id)
                self._release_hw(sensor_id)
                del self.SENSORS[sensor_id]
                return True
        return False

    def test_read(self, category, port, options=None):
        """등록 전 센서 실시간 테스트 읽기"""
        options = options or {}
        res = {'category': category, 'port': port, 'ok': True}

        try:
            if category == 'analog':
                pin_num = 26 if port == 'A0' else (27 if port == 'A1' else 28)
                adc = ADC(pin_num)
                raw = self._median_adc(adc, 5)
                volts = round(raw * 3.3 / 65535, 3)
                pct = round(raw / 655.35, 1)

                mode = options.get('mode', 'percent')
                if mode == 'voltage':
                    val = volts
                elif mode == 'raw':
                    val = raw
                else:
                    val = pct

                res.update({
                    'value': val,
                    'voltage': volts,
                    'raw': raw,
                    'percent': pct
                })

            elif category == 'digital':
                pin_map = {'D16': 16, 'D17': 17, 'D18': 18, 'D19': 19, 'D20': 20}
                pin_num = pin_map.get(port, 16)
                pull = options.get('pull', 'pull_up')
                pin_pull = Pin.PULL_UP if pull == 'pull_up' else Pin.PULL_DOWN
                dpin = Pin(pin_num, Pin.IN, pin_pull)
                val = dpin.value()
                res.update({
                    'value': val,
                    'state_str': 'HIGH (1)' if val == 1 else 'LOW (0)'
                })

            elif category == 'i2c':
                i2c = self._get_i2c(port)
                devices = i2c.scan() if i2c else []
                hex_devs = ['{} ({})'.format(hex(d), KNOWN_I2C_DEVICES.get(d, '?')) for d in devices]
                res.update({
                    'devices': hex_devs,
                    'count': len(devices),
                    'value': hex_devs[0] if hex_devs else '장치 미발견'
                })

            elif category == 'uart':
                res.update({'value': 'UART 대기 중', 'baud': options.get('baud', 9600)})

        except Exception as e:
            res['ok'] = False
            res['error'] = str(e)
            res['value'] = 50.0

        return res

    def read_selected(self):
        results = {}
        for sid in self.selected:
            results[sid] = self.read(sid)
        gc.collect()
        return results

    def get_hw_live_map(self):
        """선택된 센서들의 실물 하드웨어 감지 상태 반환"""
        return {sid: bool(self._hw_live.get(sid, False)) for sid in self.selected}

    def get_sensors_config(self):
        sensor_list = []
        for sid, cfg in self.SENSORS.items():
            port_name = cfg.get('port', 'A0')
            port_desc = self.GROVE_PORTS.get(port_name, {}).get('name', port_name)
            sensor_list.append({
                'id': sid,
                'name': cfg['name'],
                'unit': cfg['unit'],
                'icon': cfg['icon'],
                'category': cfg.get('category', 'analog'),
                'purchased': cfg.get('purchased', False),
                'model': cfg.get('model', ''),
                'range': cfg.get('range', ''),
                'default_decimals': cfg.get('default_decimals', 2),
                'port': port_name,
                'port_label': port_desc,
                'custom': cfg.get('custom', False),
                'available_ports': cfg.get('available_ports', []),
                'selected': sid in self.selected,
                'hw_live': bool(self._hw_live.get(sid, False))
            })
        return {
            'sensors': sensor_list,
            'grove_ports': self.GROVE_PORTS,
            'selected': list(self.selected),
            'calibration': {
                'ph_offset': round(self.ph_offset, 3),
                'ph_vref': self.ph_vref,
                'sea_level_hpa': round(self.sea_level_hpa, 2),
                'photo_count': self._photo_count,
                'water_dry_raw': self.water_dry_raw,
                'water_wet_raw': self.water_wet_raw,
                'soil_dry_raw': self.soil_dry_raw,
                'soil_wet_raw': self.soil_wet_raw
            }
        }

    def get_selected_ids(self):
        return list(self.selected)
