secrets = {
    # 네트워크 모드 선택: 'ap' (단독 AP) / 'sta' (ipTIME 공유기) / 'auto' (공유기 우선, 실패 시 AP)
    'mode': 'ap',

    # 1) 단독 AP 설정 (공유기 이름과 다르게 설정)
    'ssid': 'howlab_mbl_ap001',
    'pw': 'YOUR_AP_PASSWORD',
    'ip': '192.168.4.1',
    'netmask': '255.255.255.0',
    'gateway': '192.168.4.1',
    'dns': '8.8.8.8',

    # 2) 교실 ipTIME AX3000M 공유기 접속 설정
    'sta_ssid': 'howlab_mbl',
    'sta_pw': 'YOUR_ROUTER_PASSWORD',
    'sta_static_ip': '',
    'sta_netmask': '255.255.255.0',
    'sta_gateway': '192.168.0.1',
}
