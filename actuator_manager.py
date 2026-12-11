"""
actuator_manager.py - 출력 장치(액추에이터) 및 TFT LCD 통합 제어 모듈
거래명세서 구매 출력 기자재 4종 완전 지원:
1. 회로내장형 액티브 부저 모듈 [ONE005]        (Digital ON/OFF, 비프음)
2. 아두이노 10mm Green LED Module [KE0146]     (Digital ON/OFF + PWM 밝기 0~100%)
3. Maker Drive H-Bridge 모터 드라이버 [MAKER-DRIVE] (Motor A/B 정·역회전 + PWM 속도 -100~+100%)
4. ILI9341 2.4인치 TFT 컬러 LCD [THL-CD13]      (SPI0 + DC/RST 상태·센서·메시지 출력)

라즈베리파이 피코 2W MicroPython용
"""

from machine import Pin, PWM, SPI
import time
import gc


# Grove 디지털 포트 -> (Pin1, Pin2) 매핑
DIGITAL_PORT_PINS = {
    'D16': (16, 17),
    'D17': (17, 16),
    'D18': (18, 19),
    'D19': (19, 18),
    'D20': (20, 21),
}


class ActuatorManager:
    """구매 액추에이터(부저, LED, Maker Drive 모터, ILI9341 LCD) 통합 제어기"""

    def __init__(self):
        # 1. 액티브 부저 (ONE005)
        self.buzzer_port = 'D19'
        self.buzzer_on = False
        self._buzzer_pin = None

        # 2. 10mm 녹색 LED (KE0146)
        self.led_port = 'D20'
        self.led_on = False
        self.led_brightness = 100  # 0 ~ 100%
        self._led_pwm = None

        # 3. Maker Drive 듀얼 H-Bridge 모터 드라이버
        # Motor A: M1A/M1B (기본 D16 -> GP16, GP17)
        # Motor B: M2A/M2B (기본 D20 -> GP20, GP21)
        self.motor_a_port = 'D16'
        self.motor_b_port = 'D20'
        self.motor_a_speed = 0  # -100 ~ +100
        self.motor_b_speed = 0  # -100 ~ +100
        self._motor_pwms = {}   # {'a': (pwm1, pwm2), 'b': (pwm1, pwm2)}

        # 4. ILI9341 2.4" TFT LCD (SPI0: SCK=18, MOSI=19, MISO=16, CS=17 + DC=20, RST=21)
        self.lcd = None
        self.lcd_ready = False
        self.lcd_auto_update = False
        self.lcd_last_msg = ''
        self.net_info_text = 'AP: 192.168.4.1'

    # ── 내부 리소스 정리 유틸 ──

    def _deinit_pwm(self, pwm_obj):
        if pwm_obj is not None:
            try:
                pwm_obj.duty_u16(0)
                pwm_obj.deinit()
            except Exception:
                pass

    # ── 1. 액티브 부저 (ONE005) ──

    def set_buzzer(self, state=None, port=None, beep_ms=0, repeat=1):
        """부저 제어 (ON/OFF 또는 지정 ms 비프음)"""
        if port and port in DIGITAL_PORT_PINS and port != self.buzzer_port:
            if self._buzzer_pin is not None:
                try:
                    self._buzzer_pin.value(0)
                except Exception:
                    pass
                self._buzzer_pin = None
            self.buzzer_port = port

        pin_num = DIGITAL_PORT_PINS.get(self.buzzer_port, (19, 18))[0]
        if self._buzzer_pin is None:
            self._buzzer_pin = Pin(pin_num, Pin.OUT)

        if beep_ms and beep_ms > 0:
            dur = max(30, min(1000, int(beep_ms)))
            cnt = max(1, min(5, int(repeat)))
            for i in range(cnt):
                self._buzzer_pin.value(1)
                time.sleep_ms(dur)
                self._buzzer_pin.value(0)
                if i < cnt - 1:
                    time.sleep_ms(80)
            self.buzzer_on = False
        elif state is not None:
            self.buzzer_on = bool(state)
            self._buzzer_pin.value(1 if self.buzzer_on else 0)

        return {
            'ok': True,
            'port': self.buzzer_port,
            'pin': pin_num,
            'on': self.buzzer_on
        }

    # ── 2. 10mm 녹색 LED (KE0146) ──

    def set_led(self, on=None, brightness=None, port=None):
        """10mm 녹색 LED 제어 (ON/OFF + PWM 밝기 0~100%)"""
        if port and port in DIGITAL_PORT_PINS and port != self.led_port:
            self._deinit_pwm(self._led_pwm)
            self._led_pwm = None
            self.led_port = port

        pin_num = DIGITAL_PORT_PINS.get(self.led_port, (20, 21))[0]
        if self._led_pwm is None:
            self._led_pwm = PWM(Pin(pin_num))
            self._led_pwm.freq(1000)

        if brightness is not None:
            self.led_brightness = max(0, min(100, int(brightness)))
            if on is None:
                self.led_on = self.led_brightness > 0

        if on is not None:
            self.led_on = bool(on)

        duty = int((self.led_brightness / 100.0) * 65535) if self.led_on else 0
        self._led_pwm.duty_u16(duty)

        return {
            'ok': True,
            'port': self.led_port,
            'pin': pin_num,
            'on': self.led_on,
            'brightness': self.led_brightness
        }

    # ── 3. Maker Drive 듀얼 H-Bridge 모터 드라이버 ──

    def _ensure_motor_pwm(self, channel):
        port = self.motor_a_port if channel == 'a' else self.motor_b_port
        p1, p2 = DIGITAL_PORT_PINS.get(port, (16, 17))
        cur = self._motor_pwms.get(channel)
        if cur and cur[2] == port:
            return cur[0], cur[1]
        if cur:
            self._deinit_pwm(cur[0])
            self._deinit_pwm(cur[1])
        pwm1 = PWM(Pin(p1))
        pwm2 = PWM(Pin(p2))
        pwm1.freq(1000)
        pwm2.freq(1000)
        pwm1.duty_u16(0)
        pwm2.duty_u16(0)
        self._motor_pwms[channel] = (pwm1, pwm2, port)
        return pwm1, pwm2

    def set_motor(self, channel='a', speed=0, port=None):
        """Maker Drive 채널 제어 (channel: 'a'/'b'/'all', speed: -100 ~ +100)"""
        if channel == 'all':
            self.set_motor('a', speed)
            self.set_motor('b', speed)
            return self.get_motor_status()

        ch = 'b' if str(channel).lower() in ('b', '2', 'm2') else 'a'
        if port and port in DIGITAL_PORT_PINS:
            if ch == 'a':
                self.motor_a_port = port
            else:
                self.motor_b_port = port

        spd = max(-100, min(100, int(speed)))
        pwm1, pwm2 = self._ensure_motor_pwm(ch)
        duty = int((abs(spd) / 100.0) * 65535)

        if spd > 0:
            pwm1.duty_u16(duty)
            pwm2.duty_u16(0)
        elif spd < 0:
            pwm1.duty_u16(0)
            pwm2.duty_u16(duty)
        else:
            pwm1.duty_u16(0)
            pwm2.duty_u16(0)

        if ch == 'a':
            self.motor_a_speed = spd
        else:
            self.motor_b_speed = spd

        return self.get_motor_status()

    def stop_all_motors(self):
        """모든 모터 긴급 정지"""
        for ch in ('a', 'b'):
            cur = self._motor_pwms.get(ch)
            if cur:
                try:
                    cur[0].duty_u16(0)
                    cur[1].duty_u16(0)
                except Exception:
                    pass
        self.motor_a_speed = 0
        self.motor_b_speed = 0
        return self.get_motor_status()

    def get_motor_status(self):
        return {
            'ok': True,
            'motor_a': {'port': self.motor_a_port, 'speed': self.motor_a_speed},
            'motor_b': {'port': self.motor_b_port, 'speed': self.motor_b_speed}
        }

    # ── 4. ILI9341 2.4인치 TFT 컬러 LCD (SPI0 + D20) ──

    def set_network_info(self, text):
        self.net_info_text = str(text)

    def init_lcd(self):
        """ILI9341 SPI LCD 초기화 (SPI0: SCK=GP18, MOSI=GP19, MISO=GP16, CS=GP17 / DC=GP20, RST=GP21)"""
        try:
            from drivers import ILI9341Driver
            spi = SPI(0, baudrate=20000000, sck=Pin(18), mosi=Pin(19), miso=Pin(16))
            cs = Pin(17, Pin.OUT, value=1)
            dc = Pin(20, Pin.OUT, value=0)
            rst = Pin(21, Pin.OUT, value=1)
            self.lcd = ILI9341Driver(spi, cs, dc, rst)
            self.lcd_ready = True
            self.show_lcd_network()
            gc.collect()
            return {'ok': True, 'msg': 'ILI9341 TFT LCD 초기화 완료 (SPI0 + D20)'}
        except Exception as e:
            self.lcd_ready = False
            return {'ok': False, 'msg': 'LCD 초기화 실패: {}'.format(e)}

    def show_lcd_network(self):
        if not self.lcd_ready or not self.lcd:
            return {'ok': False, 'msg': 'LCD가 초기화되지 않았습니다'}
        self.lcd.show_dashboard(
            'HOWLAB PICO 2W LAB',
            self.net_info_text,
            [
                'SCIENCE SENSOR PLATFORM',
                'READY FOR EXPERIMENT',
                'SPI0+D20 TFT DISPLAY OK',
                self.net_info_text
            ]
        )
        return {'ok': True}

    def show_lcd_message(self, title='HOWLAB LAB', text=''):
        if not self.lcd_ready or not self.lcd:
            res = self.init_lcd()
            if not res.get('ok'):
                return res
        lines = [ln.strip() for ln in str(text).split('\n') if ln.strip()]
        if not lines:
            lines = ['HELLO PICO 2W!']
        self.lcd_last_msg = text
        self.lcd.show_dashboard(title or 'HOWLAB LAB', self.net_info_text, lines)
        return {'ok': True, 'msg': 'LCD 출력 완료'}

    def show_lcd_sensors(self, sensor_mgr, live_data):
        """실시간 센서 측정값을 LCD 대시보드에 표시 (영문/숫자 포맷)"""
        if not self.lcd_ready or not self.lcd:
            return False
        label_map = {
            'ds18b20': 'WATER T', 'ph_sensor': 'PH', 'tds_water': 'TDS',
            'water_level': 'W-LEVEL', 'soil_moisture': 'MOIST',
            'bh1750_lux': 'LUX', 'bme_pressure': 'PRESS', 'bmp_altitude': 'ALT',
            'bmp_temp': 'BMP T', 'vl53l0x_tof': 'TOF', 'pulse_bpm': 'PULSE',
            'button_sw': 'BTN', 'photo_interrupter': 'GATE', 'temp_internal': 'CPU T',
            'cds': 'CDS', 'ultrasonic': 'DIST', 'dht_temp': 'TEMP', 'dht_hum': 'HUM'
        }
        rows = []
        for sid, val in live_data.items():
            if val is None:
                continue
            cfg = sensor_mgr.SENSORS.get(sid, {})
            lbl = label_map.get(sid, sid[:8].upper())
            unit = cfg.get('unit', '')
            # ASCII 단위 치환 (비트맵 폰트 호환)
            unit = unit.replace('°C', 'C').replace('℃', 'C').replace('㎍/㎥', 'ug')
            if isinstance(val, float):
                rows.append('{:<8}: {:>7.2f} {}'.format(lbl, val, unit))
            else:
                rows.append('{:<8}: {:>7} {}'.format(lbl, val, unit))
        if not rows:
            rows = ['NO ACTIVE SENSORS']
        self.lcd.show_dashboard('LIVE SENSOR DATA', self.net_info_text, rows)
        return True

    def clear_lcd(self):
        if not self.lcd_ready or not self.lcd:
            return {'ok': False, 'msg': 'LCD가 초기화되지 않았습니다'}
        self.lcd.fill(self.lcd.NAVY)
        return {'ok': True}

    def get_status(self):
        return {
            'buzzer': {'port': self.buzzer_port, 'on': self.buzzer_on},
            'led': {'port': self.led_port, 'on': self.led_on, 'brightness': self.led_brightness},
            'motor_a': {'port': self.motor_a_port, 'speed': self.motor_a_speed},
            'motor_b': {'port': self.motor_b_port, 'speed': self.motor_b_speed},
            'lcd': {
                'ready': self.lcd_ready,
                'auto_update': self.lcd_auto_update,
                'last_msg': self.lcd_last_msg,
                'pins': 'SPI0(GP16~19) + D20(DC:20, RST:21)'
            }
        }
