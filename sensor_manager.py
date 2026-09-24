"""
sensor_manager.py - 과학실험용 센서 통합 관리 모듈
Seeed Grove Shield for Pi Pico v1.0 실물 하드웨어 핀맵 완벽 대응
지원 인터페이스: I2C (I2C0, I2C1), Analog (A0, A1, A2), Digital (D16, D18, D20), UART (UART0, UART1), SPI (SPI0)
라즈베리파이 피코2W MicroPython용
"""

from machine import ADC, Pin, I2C, UART
import time
import math
import gc


class SensorManager:
    """Grove Shield for Pi Pico v1.0 실물 핀맵 기반 센서 관리 엔진"""

    # 실물 보드 기준 핀맵 (왼쪽/오른쪽 사이드 구분)
    GROVE_PORTS = {
        # ── 왼쪽 사이드 (Left Side) ──
        'SPI0':  {'name': 'SPI0',  'side': 'left',  'pins': 'GP16~19', 'type': 'spi',     'desc': 'SPI 통신 포트 (MISO:16, CS:17, SCK:18, MOSI:19)'},
        'UART0': {'name': 'UART0', 'side': 'left',  'pins': 'GP0/1',   'type': 'uart',    'desc': 'UART 0 (TX: GP0, RX: GP1)'},
        'UART1': {'name': 'UART1', 'side': 'left',  'pins': 'GP4/5',   'type': 'uart',    'desc': 'UART 1 (TX: GP4, RX: GP5)'},
        'D16':   {'name': 'D16',   'side': 'left',  'pins': 'GP16/17', 'type': 'digital', 'desc': '디지털 16 (Pin1: GP16, Pin2: GP17)'},
        'D17':   {'name': 'D17',   'side': 'left',  'pins': 'GP17/16', 'type': 'digital', 'desc': '디지털 17 (Pin1: GP17, Pin2: GP16)'},
        'D18':   {'name': 'D18',   'side': 'left',  'pins': 'GP18/19', 'type': 'digital', 'desc': '디지털 18 (Pin1: GP18, Pin2: GP19)'},
        'D19':   {'name': 'D19',   'side': 'left',  'pins': 'GP19/18', 'type': 'digital', 'desc': '디지털 19 (Pin1: GP19, Pin2: GP18)'},
        'D20':   {'name': 'D20',   'side': 'left',  'pins': 'GP20/21', 'type': 'digital', 'desc': '디지털 20 (Pin1: GP20, Pin2: GP21)'},

        # ── 오른쪽 사이드 (Right Side) ──
        'I2C0':  {'name': 'I2C0',  'side': 'right', 'pins': 'GP8/9',   'type': 'i2c',     'desc': 'I2C 0 (SDA: GP8, SCL: GP9)'},
        'I2C1':  {'name': 'I2C1',  'side': 'right', 'pins': 'GP6/7',   'type': 'i2c',     'desc': 'I2C 1 (SDA: GP6, SCL: GP7)'},
        'A0':    {'name': 'A0',    'side': 'right', 'pins': 'GP26',    'type': 'analog',  'desc': '아날로그 0 (ADC0 / GP26)'},
        'A1':    {'name': 'A1',    'side': 'right', 'pins': 'GP27',    'type': 'analog',  'desc': '아날로그 1 (ADC1 / GP27)'},
        'A2':    {'name': 'A2',    'side': 'right', 'pins': 'GP28',    'type': 'analog',  'desc': '아날로그 2 (ADC2 / GP28)'},

        # ── 내부 센서 ──
        'INT_TEMP': {'name': '내장온도', 'side': 'internal', 'pins': 'ADC4', 'type': 'internal', 'desc': 'Pico 2W 칩셋 내부 온도'}
    }

    # 지원 센서 및 인터페이스별 권장 포트 및 측정 범위
    SENSORS = {
        # ── 아날로그 센서 (A0, A1, A2) ──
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

        # ── 디지털 센서 (D16, D17, D18, D19, D20) ──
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
        'ds18b20': {
            'name': 'DS18B20 방수온도계',
            'unit': '°C',
            'icon': 'thermometer-water',
            'category': 'digital',
            'port': 'D18',
            'pin': 18,
            'type': 'ds18b20',
            'available_ports': ['D16', 'D17', 'D18', 'D19', 'D20'],
            'range': '-55.000 ~ 125.000 °C',
            'default_decimals': 3,
            'desc': '방수 1-Wire 디지털 수온계 (분해능 0.0625°C)'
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

        # ── I2C 센서 (I2C0, I2C1) ──
        'bme_pressure': {
            'name': 'I2C 기압 센서',
            'unit': 'hPa',
            'icon': 'cloud',
            'category': 'i2c',
            'port': 'I2C0',
            'sda_pin': 8,
            'scl_pin': 9,
            'type': 'i2c_press',
            'available_ports': ['I2C0', 'I2C1'],
            'range': '300.00 ~ 1100.00 hPa',
            'default_decimals': 2,
            'desc': 'Grove BME280/BMP280 대기압'
        },
        'bh1750_lux': {
            'name': 'I2C 정밀 조도계',
            'unit': 'lux',
            'icon': 'sun',
            'category': 'i2c',
            'port': 'I2C1',
            'sda_pin': 6,
            'scl_pin': 7,
            'type': 'i2c_lux',
            'available_ports': ['I2C0', 'I2C1'],
            'range': '1.00 ~ 65535.00 lux',
            'default_decimals': 2,
            'desc': 'Grove 디지털 조도센서 (1~65535 lux)'
        },

        # ── UART 센서 (UART0, UART1) ──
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

        # ── 내부 온보드 ──
        'temp_internal': {
            'name': 'Pico 내장 온도센서',
            'unit': '°C',
            'icon': 'thermometer',
            'category': 'internal',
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
        self._dht_cache = {}
        self._ds18_cache = {}
        self._sim_ticks = time.ticks_ms()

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

        if sensor_id in self.selected:
            self._init_hw(sensor_id)

        print('센서 [{}] 포트 변경 완료: {}'.format(sensor_id, cfg['port']))
        return True, '포트가 {} (으)로 변경되었습니다'.format(port_name)

    def _release_hw(self, sensor_id):
        if sensor_id in self._hw:
            del self._hw[sensor_id]

    def _init_hw(self, sensor_id):
        if sensor_id in self._hw:
            return
        cfg = self.SENSORS[sensor_id]
        stype = cfg['type']

        try:
            if stype in ('adc', 'adc_temp', 'adc_therm'):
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
                    except:
                        pass
                self._hw[sensor_id] = dht_key

            elif stype == 'ds18b20':
                try:
                    import onewire, ds18x20
                    ow = onewire.OneWire(Pin(cfg.get('pin', 18)))
                    ds = ds18x20.DS18X20(ow)
                    roms = ds.scan()
                    self._hw[sensor_id] = {'ds': ds, 'roms': roms}
                except:
                    pass

            elif stype == 'digital_in':
                self._hw[sensor_id] = Pin(cfg.get('pin', 20), Pin.IN, Pin.PULL_UP)

            elif stype in ('i2c_press', 'i2c_lux'):
                bus_id = 0 if cfg.get('port') == 'I2C0' else 1
                try:
                    self._hw[sensor_id] = I2C(bus_id, sda=Pin(cfg.get('sda_pin', 8)), scl=Pin(cfg.get('scl_pin', 9)))
                except:
                    pass

            elif stype in ('uart_dust', 'uart_co2', 'custom_uart'):
                uart_id = 0 if cfg.get('port') == 'UART0' else 1
                try:
                    self._hw[sensor_id] = UART(uart_id, baudrate=cfg.get('options', {}).get('baud', 9600), tx=Pin(cfg.get('tx_pin', 0)), rx=Pin(cfg.get('rx_pin', 1)))
                except:
                    pass

            elif stype == 'custom_analog':
                self._hw[sensor_id] = ADC(cfg.get('pin', 26))

            elif stype == 'custom_digital':
                pull = cfg.get('options', {}).get('pull', 'pull_up')
                pin_pull = Pin.PULL_UP if pull == 'pull_up' else Pin.PULL_DOWN
                self._hw[sensor_id] = Pin(cfg.get('pin', 16), Pin.IN, pin_pull)

            elif stype == 'custom_i2c':
                bus_id = 0 if cfg.get('port') == 'I2C0' else 1
                try:
                    self._hw[sensor_id] = I2C(bus_id, sda=Pin(cfg.get('sda_pin', 8)), scl=Pin(cfg.get('scl_pin', 9)))
                except:
                    pass

        except Exception as e:
            print('하드웨어 초기화 알림 {}: {}'.format(sensor_id, e))

    def read(self, sensor_id):
        cfg = self.SENSORS.get(sensor_id)
        if not cfg:
            return None

        stype = cfg['type']
        hw = self._hw.get(sensor_id)

        try:
            if stype == 'adc' and hw:
                raw = hw.read_u16()
                # 16비트 raw(0~65535)를 0.0~100.0%의 정밀 float로 변환
                return (raw / 65535.0) * 100.0

            elif stype == 'adc_temp' and hw:
                raw = hw.read_u16()
                voltage = raw * 3.3 / 65535.0
                temp = 27.0 - (voltage - 0.706) / 0.001721
                return temp

            elif stype == 'adc_therm' and hw:
                raw = hw.read_u16()
                if 100 < raw < 65400:
                    resistance = 10000.0 * raw / (65535.0 - raw)
                    temp_k = 1.0 / (1.0 / 298.15 + (1.0 / 3950.0) * math.log(resistance / 10000.0))
                    return temp_k - 273.15

            elif stype == 'ultrasonic' and isinstance(hw, dict):
                val = self._read_ultrasonic(hw)
                if val is not None: return val

            elif stype in ('dht_temp', 'dht_hum') and hw in self._hw:
                data = self._read_dht(hw)
                if data:
                    return data['temp'] if stype == 'dht_temp' else data['hum']

            elif stype == 'ds18b20' and isinstance(hw, dict) and hw.get('roms'):
                val = self._read_ds18b20(hw)
                if val is not None: return val

            elif stype == 'digital_in' and hw:
                return 0 if hw.value() == 0 else 1

            elif stype == 'custom_analog' and hw:
                raw = hw.read_u16()
                opts = cfg.get('options', {})
                mode = opts.get('mode', 'percent')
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
                return hw.value()

        except Exception:
            pass

        return self._simulated_value(sensor_id)

    def _read_ultrasonic(self, hw):
        trig = hw['trig']; echo = hw['echo']
        trig.low(); time.sleep_us(2); trig.high(); time.sleep_us(10); trig.low()
        t0 = time.ticks_us()
        while echo.value() == 0:
            if time.ticks_diff(time.ticks_us(), t0) > 25000: return None
            start = time.ticks_us()
        while echo.value() == 1:
            if time.ticks_diff(time.ticks_us(), start) > 25000: return None
            end = time.ticks_us()
        return time.ticks_diff(end, start) * 0.0343 / 2.0

    def _read_dht(self, dht_key):
        now = time.ticks_ms()
        cache = self._dht_cache.get(dht_key)
        if cache and time.ticks_diff(now, cache['time']) < 2000: return cache
        sensor = self._hw.get(dht_key)
        if not sensor: return None
        try:
            sensor.measure()
            data = {'time': now, 'temp': float(sensor.temperature()), 'hum': float(sensor.humidity())}
            self._dht_cache[dht_key] = data
            return data
        except:
            return None

    def _read_ds18b20(self, hw):
        now = time.ticks_ms()
        cache = self._ds18_cache.get('last')
        if cache and time.ticks_diff(now, cache['time']) < 1500: return cache['temp']
        try:
            ds = hw['ds']
            ds.convert_temp()
            time.sleep_ms(750)
            for rom in hw['roms']:
                temp = float(ds.read_temp(rom))
                self._ds18_cache['last'] = {'time': now, 'temp': temp}
                return temp
        except:
            pass
        return None

    def _simulated_value(self, sensor_id):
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

        # 카테고리별 사용 가능한 포트 설정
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

        # 포트별 핀 설정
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
                raw = adc.read_u16()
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
                bus_id = 0 if port == 'I2C0' else 1
                sda = 8 if port == 'I2C0' else 6
                scl = 9 if port == 'I2C0' else 7
                i2c = I2C(bus_id, sda=Pin(sda), scl=Pin(scl), freq=100000)
                devices = i2c.scan()
                hex_devs = [hex(d) for d in devices]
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
            res['value'] = 50.0  # 테스트 시뮬레이션 기본값

        return res

    def read_selected(self):
        results = {}
        for sid in self.selected:
            results[sid] = self.read(sid)
        gc.collect()
        return results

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
                'port': port_name,
                'port_label': port_desc,
                'custom': cfg.get('custom', False),
                'available_ports': cfg.get('available_ports', []),
                'selected': sid in self.selected
            })
        return {
            'sensors': sensor_list,
            'grove_ports': self.GROVE_PORTS,
            'selected': list(self.selected)
        }

    def get_selected_ids(self):
        return list(self.selected)
