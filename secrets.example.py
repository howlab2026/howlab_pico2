# secrets.example.py
# 하우랩교습소 피코2W Wi-Fi AP 및 네트워크 설정 템플릿
#
# 사용 방법:
# 이 파일을 'secrets.py'로 복사하거나 수정하여 사용하세요.
# 피코 2W에 업로드: mpremote connect COM8 cp secrets.py :secrets.py

secrets = {
    'ssid': 'howlab_pico2',          # 피코 2W가 생성할 Wi-Fi AP 이름 (SSID)
    'pw': '12345678',                # Wi-Fi AP 접속 비밀번호 (8자 이상)
    'ip': '192.168.4.1',             # 피코 2W 고정 IP 주소
    'netmask': '255.255.255.0',      # 서브넷 마스크
    'gateway': '192.168.4.1',        # 게이트웨이 주소
    'dns': '8.8.8.8'                 # DNS 주소
}
