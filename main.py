"""
main.py - 과학실험 센서 플랫폼 메인 엔트리포인트
라즈베리파이 피코2W MicroPython용

시작 순서:
1. WiFi AP 모드 설정
2. 센서 매니저 초기화
3. 데이터 로거 초기화
4. 웹 서버 시작
"""

import network
import time
import asyncio
import gc
from machine import Pin
from secrets import secrets
from sensor_manager import SensorManager
from data_logger import DataLogger
from web_server import WebServer


# 상태 LED
led = Pin('LED', Pin.OUT)


def blink_led(count=3, delay=0.15):
    """LED 점멸 (상태 표시)"""
    for _ in range(count):
        led.on()
        time.sleep(delay)
        led.off()
        time.sleep(delay)


def setup_ap():
    """WiFi Access Point 설정"""
    print('=' * 40)
    print('  과학실험 센서 플랫폼 v1.0')
    print('  Raspberry Pi Pico 2W')
    print('=' * 40)

    ap = network.WLAN(network.AP_IF)

    # 기존 활성화 해제
    ap.active(False)
    time.sleep(0.5)

    # AP 설정 (security 파라미터를 생략해야 기본 호환 WPA2-PSK가 자동 적용되어 스마트폰 접속 오류 방지)
    print('WiFi AP 구성 설정 중... (SSID: {})'.format(secrets['ssid']))
    ap.config(
        ssid=secrets['ssid'],
        password=secrets['pw']
    )
    ap.active(True)

    # AP 활성화 대기
    print('WiFi AP 활성화 대기 중...')
    timeout = 10
    while not ap.active() and timeout > 0:
        time.sleep(0.5)
        timeout -= 0.5
        blink_led(1, 0.1)

    if not ap.active():
        print('오류: WiFi AP 활성화 실패!')
        blink_led(10, 0.05)
        return None

    # 고정 IP 설정
    try:
        ap.ifconfig((
            secrets['ip'],
            secrets['netmask'],
            secrets['gateway'],
            secrets['dns']
        ))
    except Exception as e:
        print('IP 설정 알림:', e)

    config = ap.ifconfig()
    print('WiFi AP 활성화 완료')
    print('  SSID: {}'.format(secrets['ssid']))
    print('  PW:   {}'.format(secrets['pw']))
    print('  IP:   {}'.format(config[0]))
    print('  Mask: {}'.format(config[1]))

    blink_led(3, 0.1)
    return ap


async def status_led_task():
    """상태 LED 점멸 태스크 (서버 동작 중 표시)"""
    while True:
        led.on()
        await asyncio.sleep(0.05)
        led.off()
        await asyncio.sleep(2.95)


async def main_async(sensor_mgr, data_logger):
    """비동기 메인 루프"""
    # 웹 서버 생성 (0.0.0.0으로 바인딩하여 모든 IP에서 접속 허용)
    server = WebServer(
        sensor_mgr,
        data_logger,
        host='0.0.0.0',
        port=80
    )

    print('')
    print('▶ 접속 방법:')
    print('  1. WiFi "{}" 에 연결'.format(secrets['ssid']))
    print('  2. 비밀번호: {}'.format(secrets['pw']))
    print('  3. 브라우저에서 http://{} 접속'.format(secrets['ip']))
    print('')
    print('서버 실행 중... (Ctrl+C로 종료)')
    print('-' * 40)

    # LED 상태 표시 + 웹 서버 동시 실행
    led_task = asyncio.create_task(status_led_task())

    try:
        await server.start()
    except KeyboardInterrupt:
        print('\n서버 종료 중...')
    finally:
        led_task.cancel()
        led.off()


def main():
    """메인 함수"""
    gc.collect()
    print('가용 메모리: {:.1f} KB'.format(gc.mem_free() / 1024))

    # 1. WiFi AP 설정
    ap = setup_ap()
    if not ap:
        return

    # 2. 센서 매니저 초기화
    sensor_mgr = SensorManager()
    print('센서 매니저 초기화 완료 ({} 센서 지원)'.format(
        len(sensor_mgr.SENSORS)
    ))

    # 3. 데이터 로거 초기화
    data_logger = DataLogger()
    print('데이터 로거 초기화 완료')

    gc.collect()
    print('초기화 후 가용 메모리: {:.1f} KB'.format(gc.mem_free() / 1024))

    # 4. 비동기 서버 실행
    try:
        asyncio.run(main_async(sensor_mgr, data_logger))
    except KeyboardInterrupt:
        print('\n프로그램 종료')
    finally:
        led.off()
        print('종료 완료')


# 실행
main()
