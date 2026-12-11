"""
drivers.py - 구매 기자재 실물 하드웨어 전용 MicroPython 드라이버 모음
라즈베리파이 피코 2W (RP2350) 저메모리 최적화 순수 MicroPython 구현

지원 하드웨어:
1. BH1750Driver  : BH1750 디지털 광센서 모듈 [SEN060138] (I2C: 0x23 / 0x5C)
2. BMP280Driver  : BMP280/BME280 대기압·고도·온도 센서 [TYE-BMP29] (I2C: 0x76 / 0x77)
3. VL53L0XDriver : VL53L0X TOF 레이저 거리센서 [215921 / Grove 101020532] (I2C: 0x29)
4. ILI9341Driver : ILI9341 2.4인치 TFT 컬러 LCD [THL-CD13] (SPI0 + DC/RST, 프레임버퍼 미사용 저메모리 렌더링)
"""

import time
import struct
import gc


# ============================================================================
# 1. BH1750 디지털 광센서 드라이버 (I2C 0x23 / 0x5C)
# ============================================================================
class BH1750Driver:
    """BH1750FVI 디지털 조도 센서 (1 ~ 65535 lux)"""

    POWER_DOWN = 0x00
    POWER_ON = 0x01
    RESET = 0x07
    CONT_H_RES_MODE = 0x10  # 1 lux 분해능, 측정시간 약 120ms

    def __init__(self, i2c, addr=None):
        self.i2c = i2c
        if addr is None:
            found = i2c.scan()
            if 0x23 in found:
                addr = 0x23
            elif 0x5C in found:
                addr = 0x5C
            else:
                raise OSError('BH1750 장치를 찾을 수 없습니다 (0x23/0x5C)')
        self.addr = addr
        self._init_sensor()

    def _init_sensor(self):
        self.i2c.writeto(self.addr, bytes([self.POWER_ON]))
        time.sleep_ms(10)
        self.i2c.writeto(self.addr, bytes([self.RESET]))
        time.sleep_ms(10)
        self.i2c.writeto(self.addr, bytes([self.CONT_H_RES_MODE]))
        self._ready_at = time.ticks_add(time.ticks_ms(), 130)

    def read_lux(self):
        """현재 조도(lux) 반환"""
        now = time.ticks_ms()
        if time.ticks_diff(self._ready_at, now) > 0:
            time.sleep_ms(min(130, time.ticks_diff(self._ready_at, now)))
        data = self.i2c.readfrom(self.addr, 2)
        raw = (data[0] << 8) | data[1]
        return raw / 1.2


# ============================================================================
# 2. BMP280 / BME280 대기압·온도·고도 센서 드라이버 (I2C 0x76 / 0x77)
# ============================================================================
class BMP280Driver:
    """Bosch BMP280/BME280 정밀 대기압/온도/고도 센서"""

    def __init__(self, i2c, addr=None, sea_level_hpa=1013.25):
        self.i2c = i2c
        self.sea_level_hpa = sea_level_hpa
        if addr is None:
            found = i2c.scan()
            if 0x76 in found:
                addr = 0x76
            elif 0x77 in found:
                addr = 0x77
            else:
                raise OSError('BMP280 장치를 찾을 수 없습니다 (0x76/0x77)')
        self.addr = addr

        # 칩 ID 확인 (BMP280: 0x58, BME280: 0x60)
        chip_id = self.i2c.readfrom_mem(self.addr, 0xD0, 1)[0]
        if chip_id not in (0x58, 0x60, 0x56, 0x57):
            raise OSError('BMP280 칩 ID 불일치: {}'.format(hex(chip_id)))
        self.chip_id = chip_id

        # 공장 보정 계수 읽기 (0x88 ~ 0x9F, 24바이트)
        cal = self.i2c.readfrom_mem(self.addr, 0x88, 24)
        (
            self.dig_T1, self.dig_T2, self.dig_T3,
            self.dig_P1, self.dig_P2, self.dig_P3,
            self.dig_P4, self.dig_P5, self.dig_P6,
            self.dig_P7, self.dig_P8, self.dig_P9
        ) = struct.unpack('<HhhHhhhhhhhh', cal)

        # Normal 모드, 온도 x2 / 기압 x16 오버샘플링, IIR 필터 x4
        self.i2c.writeto_mem(self.addr, 0xF5, bytes([0x28]))  # t_sb=62.5ms, filter=4
        self.i2c.writeto_mem(self.addr, 0xF4, bytes([0x57]))  # osrs_t=x2, osrs_p=x16, normal
        time.sleep_ms(30)

        self._cache_time = 0
        self._cache_val = None

    def set_sea_level(self, hpa):
        """해면기압 기준값(hPa) 설정 (고도 보정용)"""
        self.sea_level_hpa = max(800.0, min(1200.0, float(hpa)))

    def read_all(self):
        """(temp_c, pressure_hpa, altitude_m) 튜플 반환 (짧은 캐시로 버스 부담 완화)"""
        now = time.ticks_ms()
        if self._cache_val and time.ticks_diff(now, self._cache_time) < 120:
            return self._cache_val

        raw = self.i2c.readfrom_mem(self.addr, 0xF7, 6)
        adc_p = (raw[0] << 12) | (raw[1] << 4) | (raw[2] >> 4)
        adc_t = (raw[3] << 12) | (raw[4] << 4) | (raw[5] >> 4)

        # 온도 보정 (Bosch 데이터시트 공식)
        var1 = (adc_t / 16384.0 - self.dig_T1 / 1024.0) * self.dig_T2
        var2 = ((adc_t / 131072.0 - self.dig_T1 / 8192.0) ** 2) * self.dig_T3
        t_fine = var1 + var2
        temp_c = t_fine / 5120.0

        # 기압 보정 (Bosch 데이터시트 공식)
        var1 = (t_fine / 2.0) - 64000.0
        var2 = var1 * var1 * self.dig_P6 / 32768.0
        var2 = var2 + var1 * self.dig_P5 * 2.0
        var2 = (var2 / 4.0) + (self.dig_P4 * 65536.0)
        var1 = (self.dig_P3 * var1 * var1 / 524288.0 + self.dig_P2 * var1) / 524288.0
        var1 = (1.0 + var1 / 32768.0) * self.dig_P1

        if var1 == 0:
            pressure_hpa = self.sea_level_hpa
        else:
            p = 1048576.0 - adc_p
            p = (p - (var2 / 4096.0)) * 6250.0 / var1
            var1 = self.dig_P9 * p * p / 2147483648.0
            var2 = p * self.dig_P8 / 32768.0
            p = p + (var1 + var2 + self.dig_P7) / 16.0
            pressure_hpa = p / 100.0

        # 표준 기압 고도 계산식
        if pressure_hpa > 0 and self.sea_level_hpa > 0:
            altitude_m = 44330.0 * (1.0 - (pressure_hpa / self.sea_level_hpa) ** 0.1903)
        else:
            altitude_m = 0.0

        self._cache_val = (temp_c, pressure_hpa, altitude_m)
        self._cache_time = now
        return self._cache_val


# ============================================================================
# 3. VL53L0X TOF 레이저 거리센서 드라이버 (I2C 0x29)
# ============================================================================
class VL53L0XDriver:
    """STMicroelectronics VL53L0X Time-of-Flight 레이저 거리 센서 (30 ~ 2000 mm)"""

    def __init__(self, i2c, addr=0x29):
        self.i2c = i2c
        self.addr = addr
        if addr not in i2c.scan():
            raise OSError('VL53L0X 장치를 찾을 수 없습니다 (0x29)')
        # 모델 ID 검증 (0xC0 -> 0xEE)
        if self._r8(0xC0) != 0xEE:
            raise OSError('VL53L0X 모델 ID 불일치')
        self._stop_var = 0
        self._init_sensor()

    def _w8(self, reg, val):
        self.i2c.writeto_mem(self.addr, reg, bytes([val & 0xFF]))

    def _w16(self, reg, val):
        self.i2c.writeto_mem(self.addr, reg, bytes([(val >> 8) & 0xFF, val & 0xFF]))

    def _r8(self, reg):
        return self.i2c.readfrom_mem(self.addr, reg, 1)[0]

    def _r16(self, reg):
        d = self.i2c.readfrom_mem(self.addr, reg, 2)
        return (d[0] << 8) | d[1]

    def _perform_single_ref_cal(self, vhv_init_byte):
        self._w8(0x00, 0x01 | vhv_init_byte)
        t0 = time.ticks_ms()
        while (self._r8(0x13) & 0x07) == 0:
            if time.ticks_diff(time.ticks_ms(), t0) > 200:
                break
            time.sleep_ms(2)
        self._w8(0x0B, 0x01)
        self._w8(0x00, 0x00)

    def _init_sensor(self):
        # 2.8V I/O 모드 활성화 (Pico 3.3V I2C 호환)
        self._w8(0x89, self._r8(0x89) | 0x01)

        # 표준 I2C 모드 및 stop_variable 확보
        self._w8(0x88, 0x00)
        self._w8(0x80, 0x01)
        self._w8(0xFF, 0x01)
        self._w8(0x00, 0x00)
        self._stop_var = self._r8(0x91)
        self._w8(0x00, 0x01)
        self._w8(0xFF, 0x00)
        self._w8(0x80, 0x00)

        # MSRC/Pre-range 신호율 체크 비활성화
        self._w8(0x60, self._r8(0x60) | 0x12)
        # 최종 범위 신호율 하한 0.25 MCPS (9.7 고정소수점)
        self._w16(0x44, int(0.25 * 128))
        # 시퀀스 전체 활성화
        self._w8(0x01, 0xFF)

        # ST 공식 튜닝 설정 시퀀스 (안정적인 실측을 위한 핵심 테이블)
        tuning = (
            (0xFF, 0x01), (0x00, 0x00), (0xFF, 0x00), (0x09, 0x00),
            (0x10, 0x00), (0x11, 0x00), (0x24, 0x01), (0x25, 0xFF),
            (0x75, 0x00), (0xFF, 0x01), (0x4E, 0x2C), (0x48, 0x00),
            (0x30, 0x20), (0xFF, 0x00), (0x30, 0x09), (0x54, 0x00),
            (0x31, 0x04), (0x32, 0x03), (0x40, 0x83), (0x46, 0x25),
            (0x60, 0x00), (0x27, 0x00), (0x50, 0x06), (0x51, 0x00),
            (0x52, 0x96), (0x56, 0x08), (0x57, 0x30), (0x61, 0x00),
            (0x62, 0x00), (0x64, 0x00), (0x65, 0x00), (0x66, 0xA0),
            (0xFF, 0x01), (0x22, 0x32), (0x47, 0x14), (0x49, 0xFF),
            (0x4A, 0x00), (0xFF, 0x00), (0x7A, 0x0A), (0x7B, 0x00),
            (0x78, 0x21), (0xFF, 0x01), (0x23, 0x34), (0x42, 0x00),
            (0x44, 0xFF), (0x45, 0x26), (0x46, 0x05), (0x40, 0x40),
            (0x0E, 0x06), (0x20, 0x1A), (0x43, 0x40), (0xFF, 0x00),
            (0x34, 0x03), (0x35, 0x44), (0xFF, 0x01), (0x31, 0x04),
            (0x4B, 0x09), (0x4C, 0x05), (0x4D, 0x04), (0xFF, 0x00),
            (0x44, 0x00), (0x45, 0x20), (0x47, 0x08), (0x48, 0x28),
            (0x67, 0x00), (0x70, 0x04), (0x71, 0x01), (0x72, 0xFE),
            (0x76, 0x00), (0x77, 0x00), (0xFF, 0x01), (0x0D, 0x01),
            (0xFF, 0x00), (0x80, 0x01), (0x01, 0xF8), (0xFF, 0x01),
            (0x8E, 0x01), (0x00, 0x01), (0xFF, 0x00), (0x80, 0x00),
        )
        for reg, val in tuning:
            self._w8(reg, val)

        # 인터럽트 설정 (New Sample Ready)
        self._w8(0x0A, 0x04)
        self._w8(0x84, self._r8(0x84) & ~0x10)
        self._w8(0x0B, 0x01)

        # VHV 및 Phase 기준 보정
        self._w8(0x01, 0x01)
        self._perform_single_ref_cal(0x40)
        self._w8(0x01, 0x02)
        self._perform_single_ref_cal(0x00)
        # 시퀀스 복원 (TCC + DSS + Pre-range + Final-range)
        self._w8(0x01, 0xE8)

    def read_mm(self):
        """단발 레이저 거리 측정 (mm 단위 반환)"""
        self._w8(0x80, 0x01)
        self._w8(0xFF, 0x01)
        self._w8(0x00, 0x00)
        self._w8(0x91, self._stop_var)
        self._w8(0x00, 0x01)
        self._w8(0xFF, 0x00)
        self._w8(0x80, 0x00)

        # 단발 측정 트리거
        self._w8(0x00, 0x01)

        t0 = time.ticks_ms()
        while (self._r8(0x00) & 0x01) != 0:
            if time.ticks_diff(time.ticks_ms(), t0) > 150:
                return None
            time.sleep_ms(2)

        t0 = time.ticks_ms()
        while (self._r8(0x13) & 0x07) == 0:
            if time.ticks_diff(time.ticks_ms(), t0) > 150:
                return None
            time.sleep_ms(2)

        dist_mm = self._r16(0x14 + 10)
        self._w8(0x0B, 0x01)

        # 8190/8191은 측정 범위 초과(Out of Range) 코드
        if dist_mm >= 8190:
            return 2000.0
        return float(dist_mm)


# ============================================================================
# 4. ILI9341 2.4인치 TFT 컬러 LCD 드라이버 (SPI0 + DC/RST, 저메모리 스트리밍)
# ============================================================================
# 5x7 기본 ASCII 비트맵 폰트 (문자 32~95, 소문자는 대문자로 매핑해 플래시/RAM 절약)
_FONT5X7 = {
    ' ': (0x00, 0x00, 0x00, 0x00, 0x00), '!': (0x00, 0x00, 0x5F, 0x00, 0x00),
    '"': (0x00, 0x07, 0x00, 0x07, 0x00), '#': (0x14, 0x7F, 0x14, 0x7F, 0x14),
    '%': (0x23, 0x13, 0x08, 0x64, 0x62), '(': (0x00, 0x1C, 0x22, 0x41, 0x00),
    ')': (0x00, 0x41, 0x22, 0x1C, 0x00), '*': (0x14, 0x08, 0x3E, 0x08, 0x14),
    '+': (0x08, 0x08, 0x3E, 0x08, 0x08), ',': (0x00, 0x50, 0x30, 0x00, 0x00),
    '-': (0x08, 0x08, 0x08, 0x08, 0x08), '.': (0x00, 0x60, 0x60, 0x00, 0x00),
    '/': (0x20, 0x10, 0x08, 0x04, 0x02), '0': (0x3E, 0x51, 0x49, 0x45, 0x3E),
    '1': (0x00, 0x42, 0x7F, 0x40, 0x00), '2': (0x42, 0x61, 0x51, 0x49, 0x46),
    '3': (0x21, 0x41, 0x45, 0x4B, 0x31), '4': (0x18, 0x14, 0x12, 0x7F, 0x10),
    '5': (0x27, 0x45, 0x45, 0x45, 0x39), '6': (0x3C, 0x4A, 0x49, 0x49, 0x30),
    '7': (0x01, 0x71, 0x09, 0x05, 0x03), '8': (0x36, 0x49, 0x49, 0x49, 0x36),
    '9': (0x06, 0x49, 0x49, 0x29, 0x1E), ':': (0x00, 0x36, 0x36, 0x00, 0x00),
    ';': (0x00, 0x56, 0x36, 0x00, 0x00), '<': (0x08, 0x14, 0x22, 0x41, 0x00),
    '=': (0x14, 0x14, 0x14, 0x14, 0x14), '>': (0x00, 0x41, 0x22, 0x14, 0x08),
    '?': (0x02, 0x01, 0x51, 0x09, 0x06), '@': (0x32, 0x49, 0x79, 0x41, 0x3E),
    'A': (0x7E, 0x11, 0x11, 0x11, 0x7E), 'B': (0x7F, 0x49, 0x49, 0x49, 0x36),
    'C': (0x3E, 0x41, 0x41, 0x41, 0x22), 'D': (0x7F, 0x41, 0x41, 0x22, 0x1C),
    'E': (0x7F, 0x49, 0x49, 0x49, 0x41), 'F': (0x7F, 0x09, 0x09, 0x09, 0x01),
    'G': (0x3E, 0x41, 0x49, 0x49, 0x7A), 'H': (0x7F, 0x08, 0x08, 0x08, 0x7F),
    'I': (0x00, 0x41, 0x7F, 0x41, 0x00), 'J': (0x20, 0x40, 0x41, 0x3F, 0x01),
    'K': (0x7F, 0x08, 0x14, 0x22, 0x41), 'L': (0x7F, 0x40, 0x40, 0x40, 0x40),
    'M': (0x7F, 0x02, 0x0C, 0x02, 0x7F), 'N': (0x7F, 0x04, 0x08, 0x10, 0x7F),
    'O': (0x3E, 0x41, 0x41, 0x41, 0x3E), 'P': (0x7F, 0x09, 0x09, 0x09, 0x06),
    'Q': (0x3E, 0x41, 0x51, 0x21, 0x5E), 'R': (0x7F, 0x09, 0x19, 0x29, 0x46),
    'S': (0x46, 0x49, 0x49, 0x49, 0x31), 'T': (0x01, 0x01, 0x7F, 0x01, 0x01),
    'U': (0x3F, 0x40, 0x40, 0x40, 0x3F), 'V': (0x1F, 0x20, 0x40, 0x20, 0x1F),
    'W': (0x3F, 0x40, 0x38, 0x40, 0x3F), 'X': (0x63, 0x14, 0x08, 0x14, 0x63),
    'Y': (0x07, 0x08, 0x70, 0x08, 0x07), 'Z': (0x61, 0x51, 0x49, 0x45, 0x43),
    '[': (0x00, 0x7F, 0x41, 0x41, 0x00), ']': (0x00, 0x41, 0x41, 0x7F, 0x00),
    '_': (0x40, 0x40, 0x40, 0x40, 0x40), '|': (0x00, 0x00, 0x7F, 0x00, 0x00),
}


def rgb565(r, g, b):
    """RGB888 -> RGB565 (16비트 색상)"""
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


class ILI9341Driver:
    """ILI9341 2.4인치 SPI TFT 컬러 LCD 드라이버 (가로 320x240, 저메모리)"""

    WIDTH = 320
    HEIGHT = 240

    # 자주 쓰는 RGB565 팔레트
    BLACK = 0x0000
    WHITE = 0xFFFF
    NAVY = rgb565(12, 16, 40)
    PANEL = rgb565(22, 28, 62)
    CYAN = rgb565(0, 210, 255)
    GREEN = rgb565(0, 230, 118)
    ORANGE = rgb565(255, 171, 64)
    RED = rgb565(255, 82, 82)
    GRAY = rgb565(145, 152, 190)

    def __init__(self, spi, cs, dc, rst=None):
        self.spi = spi
        self.cs = cs
        self.dc = dc
        self.rst = rst
        self.cs.value(1)
        self.dc.value(0)
        self._init_display()

    def _cmd(self, c, data=None):
        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(bytes([c]))
        if data is not None:
            self.dc.value(1)
            self.spi.write(data)
        self.cs.value(1)

    def _init_display(self):
        if self.rst is not None:
            self.rst.value(1)
            time.sleep_ms(20)
            self.rst.value(0)
            time.sleep_ms(50)
            self.rst.value(1)
            time.sleep_ms(120)
        else:
            self._cmd(0x01)  # SWRESET
            time.sleep_ms(120)

        self._cmd(0xEF, b'\x03\x80\x02')
        self._cmd(0xCF, b'\x00\xC1\x30')
        self._cmd(0xED, b'\x64\x03\x12\x81')
        self._cmd(0xE8, b'\x85\x00\x78')
        self._cmd(0xCB, b'\x39\x2C\x00\x34\x02')
        self._cmd(0xF7, b'\x20')
        self._cmd(0xEA, b'\x00\x00')
        self._cmd(0xC0, b'\x23')          # Power control 1
        self._cmd(0xC1, b'\x10')          # Power control 2
        self._cmd(0xC5, b'\x3E\x28')      # VCM control
        self._cmd(0xC7, b'\x86')          # VCM control 2
        self._cmd(0x36, b'\x28')          # MADCTL: 가로(320x240) + BGR
        self._cmd(0x3A, b'\x55')          # Pixel format: 16bit RGB565
        self._cmd(0xB1, b'\x00\x18')      # Frame rate
        self._cmd(0xB6, b'\x08\x82\x27')  # Display function
        self._cmd(0xF2, b'\x00')          # 3Gamma disable
        self._cmd(0x26, b'\x01')          # Gamma curve
        self._cmd(0x11)                   # Sleep Out
        time.sleep_ms(120)
        self._cmd(0x29)                   # Display ON
        time.sleep_ms(20)
        self.fill(self.NAVY)

    def _set_window(self, x0, y0, x1, y1):
        self._cmd(0x2A, struct.pack('>HH', x0, x1))
        self._cmd(0x2B, struct.pack('>HH', y0, y1))
        self._cmd(0x2C)

    def fill_rect(self, x, y, w, h, color):
        """사각형 영역 단색 채우기 (저메모리 청크 스트리밍)"""
        if x >= self.WIDTH or y >= self.HEIGHT or w <= 0 or h <= 0:
            return
        if x + w > self.WIDTH:
            w = self.WIDTH - x
        if y + h > self.HEIGHT:
            h = self.HEIGHT - y

        self._set_window(x, y, x + w - 1, y + h - 1)
        px = struct.pack('>H', color)
        chunk_pixels = min(w * h, 256)
        buf = px * chunk_pixels
        total = w * h

        self.cs.value(0)
        self.dc.value(1)
        while total > 0:
            n = min(total, chunk_pixels)
            if n == chunk_pixels:
                self.spi.write(buf)
            else:
                self.spi.write(px * n)
            total -= n
        self.cs.value(1)

    def fill(self, color):
        self.fill_rect(0, 0, self.WIDTH, self.HEIGHT, color)

    def draw_char(self, x, y, ch, color, bg=None, scale=2):
        """내장 5x7 비트맵 문자 출력 (ASCII)"""
        glyph = _FONT5X7.get(ch.upper(), _FONT5X7[' '])
        cw = 6 * scale
        ch_h = 8 * scale
        if x + cw > self.WIDTH or y + ch_h > self.HEIGHT:
            return
        bg_c = self.NAVY if bg is None else bg
        fg_b = struct.pack('>H', color)
        bg_b = struct.pack('>H', bg_c)

        self._set_window(x, y, x + cw - 1, y + ch_h - 1)
        self.cs.value(0)
        self.dc.value(1)
        # 행 단위 버퍼 전송 (메모리 극소화)
        for row in range(8):
            line = bytearray()
            for col in range(6):
                bit = 0
                if col < 5 and row < 7:
                    bit = (glyph[col] >> row) & 1
                px = fg_b if bit else bg_b
                for _ in range(scale):
                    line.extend(px)
            for _ in range(scale):
                self.spi.write(line)
        self.cs.value(1)

    def draw_text(self, x, y, text, color=WHITE, bg=NAVY, scale=2):
        """문자열 출력 (영문/숫자/기호 지원)"""
        cx = x
        step = 6 * scale
        for ch in str(text):
            if cx + step > self.WIDTH:
                break
            self.draw_char(cx, y, ch, color, bg, scale)
            cx += step

    def show_dashboard(self, title, net_line, rows):
        """과학실험 상태 대시보드 출력"""
        self.fill(self.NAVY)
        # 상단 헤더 바
        self.fill_rect(0, 0, self.WIDTH, 34, self.PANEL)
        self.draw_text(10, 9, title[:24], self.CYAN, self.PANEL, 2)
        # 네트워크 상태 바
        self.fill_rect(0, 36, self.WIDTH, 24, self.BLACK)
        self.draw_text(10, 42, net_line[:48], self.GREEN, self.BLACK, 1)
        # 본문 행 출력 (최대 6줄)
        y = 70
        for idx, row in enumerate(rows[:6]):
            bg = self.PANEL if idx % 2 == 0 else self.NAVY
            self.fill_rect(6, y - 3, self.WIDTH - 12, 24, bg)
            self.draw_text(12, y, str(row)[:24], self.WHITE, bg, 2)
            y += 28
        gc.collect()
