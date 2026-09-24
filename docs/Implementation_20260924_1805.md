# Implementation Report - 초기 화면 전체 센서 OFF 설정
> 작성일시: 2026-09-24 18:05 (KST)

## 1. 구현 내용
1. **센서 매니저 초기 활성 세트 변경 ([sensor_manager.py](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/sensor_manager.py))**:
   - `SensorManager.__init__()`에서 기본 선택 세트 `self.selected = set(['cds'])`로 되어 있던 것을 빈 세트 `self.selected = set()`로 수정.
   - 피코 서버가 부팅되거나 웹 클라이언트가 `/api/sensors/config`를 요청할 때 어떤 센서도 기본 선택되지 않도록 조치.
2. **웹 UI 초기 상태 동기화 ([www/index.html](file:///c:/Work/AntiGravity/하우랩교습소_피코2W_20260924/www/index.html))**:
   - 대시보드 상단 배지를 `0개 활성`으로 기본 표시.
   - 첫 렌더링 시 14개 모든 센서 카드의 토글 스위치가 OFF(회색) 상태로 유지되며, 차트 데이터셋도 활성화되지 않은 깔끔한 대기 상태 유지.
3. **피코 2W(COM8) 배포 및 브라우저 검증**:
   - `sensor_manager.py` 및 `www/index.html` 피코 플래시 메모리 업로드 완료.
   - 브라우저 서브에이전트 검증 결과, 전체 센서 14종의 토글이 모두 OFF이고 `0개 활성` 상태임을 실사 확인 (`all_sensors_off_1790240540585.png`).
