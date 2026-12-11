secrets = {
    # 네트워크 모드 선택:
    # 'ap'   : 피코 2W 단독 Wi-Fi AP 모드 (http://192.168.4.1/) - 기본값
    # 'sta'  : 교실 ipTIME AX3000M 공유기 접속 모드 (PC/스마트폰 인터넷 유지)
    # 'auto' : 교실 공유기(sta) 우선 접속 -> 실패 시 단독 AP 모드로 자동 전환
    'mode': 'ap',

    # 1) 단독 AP 설정 (공유기 SSID와 겹치지 않도록 20대별 고유 이름 권장: _ap001 ~ _ap020)
    'ssid': 'howlab_mbl_ap001',
    'pw': 'asdfqwer11!!',
    'ip': '192.168.4.1',
    'netmask': '255.255.255.0',
    'gateway': '192.168.4.1',
    'dns': '8.8.8.8',

    # 2) 교실 ipTIME AX3000M 공유기 접속 설정 ('mode'가 'sta' 또는 'auto'일 때 사용)
    'sta_ssid': 'howlab_mbl',
    'sta_pw': 'asdfqwer11!!',
    'sta_static_ip': '',           # 비워두면 공유기 DHCP 자동 할당 (예: '192.168.0.101')
    'sta_netmask': '255.255.255.0',
    'sta_gateway': '192.168.0.1',
}
