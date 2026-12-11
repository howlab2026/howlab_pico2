"""
main.py - 과학실험 센서 & 액추에이터 통합 플랫폼 메인 엔트리포인트
라즈베리파이 피코2W (RP2350) MicroPython용

시작 순서:
1. 네트워크 설정 (단독 Wi-Fi AP 모드 / 교실 ipTIME AX3000M 공유기 STA 모드 / AUTO 폴백)
2. 센서 매니저 초기화 (구매 기자재 11종 실물 드라이버 + 기존 센서 + 폴백)
3. 액추에이터 매니저 초기화 (부저, 10mm 녹색 LED, Maker Drive 모터, ILI9341 TFT LCD)
4. 데이터 로거 초기화
5. 비동기 웹 서버 시작
"""

import network
import time
import asyncio
import gc
from machine import Pin
from secrets import secrets
from sensor_manager import SensorManager
from data_logger import DataLogger
from actuator_manager import ActuatorManager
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


def setup_sta(timeout_sec=10):
    """교실 유무선공유기(ipTIME AX3000M 등) STA 모드 연결"""
    sta_ssid = secrets.get('sta_ssid', 'howlab_mbl')
    sta_pw = secrets.get('sta_pw', 'asdfqwer11!!')
    if not sta_ssid:
        print('STA SSID가 비어 있어 공유기 연결을 건너뜁니다.')
        return None, None

    # AP 인터페이스 비활성화 후 STA 활성화 (CYW43 충돌 방지)
    try:
        network.WLAN(network.AP_IF).active(False)
    except Exception:
        pass

    sta = network.WLAN(network.STA_IF)
    sta.active(False)
    time.sleep(0.3)
    sta.active(True)

    # 선택적 고정 IP 설정
    static_ip = secrets.get('sta_static_ip', '').strip()
    if static_ip:
        try:
            sta.ifconfig((
                static_ip,
                secrets.get('sta_netmask', '255.255.255.0'),
                secrets.get('sta_gateway', '192.168.0.1'),
                secrets.get('dns', '8.8.8.8')
            ))
        except Exception as e:
            print('고정 IP 설정 알림:', e)

    print('공유기(STA) 연결 시도 중... (SSID: {})'.format(sta_ssid))
    sta.connect(sta_ssid, sta_pw)

    elapsed = 0.0
    while not sta.isconnected() and elapsed < timeout_sec:
        time.sleep(0.5)
        elapsed += 0.5
        blink_led(1, 0.08)

    if not sta.isconnected():
        print('공유기 연결 실패 (타임아웃 {}초)'.format(timeout_sec))
        sta.active(False)
        return None, None

    cfg = sta.ifconfig()
    net_info = {
        'mode': 'sta',
        'ssid': sta_ssid,
        'ip': cfg[0],
        'mask': cfg[1],
        'gateway': cfg[2]
    }
    print('공유기(STA) 연결 완료!')
    print('  SSID: {}'.format(sta_ssid))
    print('  IP:   {}'.format(cfg[0]))
    blink_led(4, 0.08)
    return sta, net_info


def setup_ap():
    """WiFi Access Point 설정 (단독 자립형 모드)"""
    # STA 인터페이스 비활성화 후 AP 활성화 (CYW43 충돌 방지)
    try:
        network.WLAN(network.STA_IF).active(False)
    except Exception:
        pass

    ap = network.WLAN(network.AP_IF)

    # 기존 활성화 해제
    ap.active(False)
    time.sleep(0.5)

    ssid = secrets.get('ssid', 'howlab_mbl_ap001')
    pw = secrets.get('pw', 'asdfqwer11!!')

    # AP 설정 (security 파라미터를 생략해야 기본 호환 WPA2-PSK가 자동 적용되어 스마트폰 접속 오류 방지)
    print('WiFi AP 구성 설정 중... (SSID: {})'.format(ssid))
    try:
        ap.config(ssid=ssid, password=pw)
    except Exception:
        # 구버전 MicroPython 호환 폴백
        ap.config(essid=ssid, key=pw)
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
        return None, None

    # 고정 IP 설정
    try:
        ap.ifconfig((
            secrets.get('ip', '192.168.4.1'),
            secrets.get('netmask', '255.255.255.0'),
            secrets.get('gateway', '192.168.4.1'),
            secrets.get('dns', '8.8.8.8')
        ))
    except Exception as e:
        print('IP 설정 알림:', e)

    config = ap.ifconfig()
    net_info = {
        'mode': 'ap',
        'ssid': ssid,
        'ip': config[0],
        'mask': config[1],
        'gateway': config[2]
    }
    print('WiFi AP 활성화 완료')
    print('  SSID: {}'.format(ssid))
    print('  PW:   {}'.format(pw))
    print('  IP:   {}'.format(config[0]))
    print('  Mask: {}'.format(config[1]))

    blink_led(3, 0.1)
    return ap, net_info


def setup_network():
    """secrets['mode']에 따라 AP / STA / AUTO 네트워크 초기화"""
    print('=' * 44)
    print('  하우랩교습소 과학실험 플랫폼 v3.0')
    print('  Raspberry Pi Pico 2W + Grove Shield')
    print('=' * 44)

    mode = str(secrets.get('mode', 'ap')).lower()
    if mode == 'sta':
        iface, info = setup_sta(timeout_sec=12)
        if iface:
            return iface, info
        print('STA 연결 실패 -> 안전 폴백으로 AP 모드를 시작합니다.')
        return setup_ap()
    elif mode == 'auto':
        iface, info = setup_sta(timeout_sec=8)
        if iface:
            return iface, info
        print('공유기 미연결 -> 자립형 AP 모드로 자동 전환합니다.')
        return setup_ap()
    else:
        return setup_ap()


async def status_led_task():
    """상태 LED 점멸 태스크 (서버 동작 중 표시)"""
    while True:
        led.on()
        await asyncio.sleep(0.05)
        led.off()
        await asyncio.sleep(2.95)


async def main_async(sensor_mgr, data_logger, actuator_mgr, net_info):
    """비동기 메인 루프"""
    # 웹 서버 생성 (0.0.0.0으로 바인딩하여 모든 IP에서 접속 허용)
    server = WebServer(
        sensor_mgr,
        data_logger,
        host='0.0.0.0',
        port=80,
        actuator_mgr=actuator_mgr,
        net_info=net_info
    )

    print('')
    print('▶ 접속 방법:')
    if net_info.get('mode') == 'sta':
        print('  1. 교실 공유기 WiFi "{}" 에 연결'.format(net_info['ssid']))
        print('  2. 브라우저에서 http://{}/ 접속'.format(net_info['ip']))
    else:
        print('  1. WiFi "{}" 에 연결 (비밀번호: {})'.format(
            net_info['ssid'], secrets.get('pw', 'asdfqwer11!!')
        ))
        print('  2. 브라우저에서 http://{}/ 접속'.format(net_info['ip']))
    print('')
    print('서버 실행 중... (Ctrl+C로 종료)')
    print('-' * 44)

    # LED 상태 표시 + 웹 서버 동시 실행
    led_task = asyncio.create_task(status_led_task())

    try:
        await server.start()
    except KeyboardInterrupt:
        print('\n서버 종료 중...')
    finally:
        led_task.cancel()
        actuator_mgr.stop_all_motors()
        led.off()


def main():
    """메인 함수"""
    gc.collect()
    print('가용 메모리: {:.1f} KB'.format(gc.mem_free() / 1024))

    # 1. 네트워크 설정 (AP / STA / AUTO)
    iface, net_info = setup_network()
    if not iface or not net_info:
        return

    # 2. 센서 매니저 초기화
    sensor_mgr = SensorManager()
    print('센서 매니저 초기화 완료 ({}종 센서 지원)'.format(
        len(sensor_mgr.SENSORS)
    ))

    # 3. 액추에이터 매니저 초기화
    actuator_mgr = ActuatorManager()
    mode_tag = 'STA' if net_info['mode'] == 'sta' else 'AP'
    actuator_mgr.set_network_info('{}:{} http://{}'.format(
        mode_tag, net_info['ssid'], net_info['ip']
    ))
    print('액추에이터 매니저 초기화 완료 (부저/LED/MakerDrive/ILI9341)')

    # 4. 데이터 로거 초기화
    data_logger = DataLogger()
    print('데이터 로거 초기화 완료')

    gc.collect()
    print('초기화 후 가용 메모리: {:.1f} KB'.format(gc.mem_free() / 1024))

    # 5. 비동기 서버 실행
    try:
        asyncio.run(main_async(sensor_mgr, data_logger, actuator_mgr, net_info))
    except KeyboardInterrupt:
        print('\n프로그램 종료')
    finally:
        actuator_mgr.stop_all_motors()
        led.off()
        print('종료 완료')


# 실행
main()
