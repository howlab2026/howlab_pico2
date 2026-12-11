# Implementation_20261211_1248 - v3.0 수분·수위 센서 및 차세대 MBL 업그레이드 상세

## 1. 수분·수위 센서 2종 추가 (`sensor_manager.py`, `actuator_manager.py`)
- **`water_level` (수위 감지 센서, `WATER-LVL-A`, 기본 포트 `A2`)**:
  - 9샘플 중앙값 필터(`_median_adc`) + 건조(`water_dry_raw=3500`, 0%) / 만수(`water_wet_raw=52000`, 100%) 2점 선형 보정.
  - `calibrate('water_level', {'point': 'dry' | 'wet' | 'reset'})` 지원.
- **`soil_moisture` (토양 수분 센서, `MOIST-SEN-A`, 기본 포트 `A1`)**:
  - 9샘플 중앙값 필터 + 건조(`soil_dry_raw=52000`, 0%) / 수중(`soil_wet_raw=18000`, 100%) 2점 보정으로 저항식(양의 기울기) 및 정전식(음의 기울기) 센서 모두 자동 반전 대응.
- **총 지원 센서**: 기존 22종 → **24종** (보유 기자재 14종 + 기존 호환 10종).
- `actuator_manager.py`: ILI9341 LCD 라벨 매핑에 `water_level: 'W-LEVEL'`, `soil_moisture: 'MOIST'` 추가.

## 2. 백엔드 자동화 엔진 및 안정화 (`web_server.py`, `main.py`)
- **IF-THEN 스마트 자동 제어 규칙 엔진**:
  - 기본 내장 규칙 2종: `만수/침수 경보 (수위 > 80% → 부저 경보)`, `자동 관수 펌프 (토양수분 < 30% → 모터A 70% 가동, 회복 시 자동 정지)`.
  - API 추가: `GET /api/rules`, `POST /api/rules/add`, `POST /api/rules/toggle`, `POST /api/rules/delete`, `POST /api/rules/preset`.
  - `_collect_loop()`에서 수집 주기마다 `evaluate_rules(data)` 실시간 평가, 쿨다운 및 조건 해제 시 자동 복귀(`auto_revert`) 지원.
  - `/api/data/live`에 최근 트리거 이벤트(`rule_events`) 포함.
- **버그 수정 및 보안 강화**:
  - `_send_error()`: `len(body)` 문자 길이 대신 `len(body_bytes)` UTF-8 바이트 길이 및 `charset=utf-8` 헤더 적용(한글 에러 JSON 잘림 해결).
  - `_sanitize_fs_path()` 및 `PROTECTED_FILES`: 웹 IDE에서 `..` 경로 탐색 차단 및 핵심 시스템 파일(`main.py`, `web_server.py`, `sensor_manager.py` 등 8개) 실수 삭제 방지.
  - `/api/status`: `version: '3.0'`, `sensor_count`, `rules_count`, `active_rules`, `uptime_s` 추가.

## 3. 웹 대시보드 v3.0 업그레이드 (`www/index.html`, `index.html`)
- **STAGE 3 실시간 과학 분석 강화**:
  - `SciChart` v3.0: 0~100% 다중 단위 정규화 비교(`toggleNormalizeChart`), 샘플 창 조절(40/80/150점), 마우스 호버 크로스헤어 & 툴팁, `exportPNG()` 그래프 PNG 다운로드.
  - 실시간 통계 요약 바(`#liveStatsBar`): 활성 센서별 현재값/최소/평균/최대/직전 변화량(Δ) 표시.
- **원클릭 수업 실험 프리셋 바**: `🌱 수분·수위 스마트팜`, `🧪 수질 분석`, `📏 물리 운동`, `🌤️ 기상·빛 관측` 원클릭 센서+섹션+규칙 자동 세팅.
- **STAGE 6 스마트 자동 제어 패널 (`#sec-rules`)**: 규칙 생성/토글/삭제 UI, 발동 중 하이라이트, 실시간 이벤트 로그, 퀘스트 `⑤ 자동 제어` 추가.
- **헤더 헬스 모니터 & 효과음**: 실시간 RAM/센서수/규칙수 배지(`#healthBadge`) 및 Web Audio API 경량 효과음 토글(`#soundToggleBtn`).
- **웹 데모 모드(`mockApi`) 완전 동기화**: 수분·수위 2종, 2점 보정, IF-THEN 규칙 실시간 평가, `/api/status` 모두 실물 보드 없이 브라우저에서 동일하게 동작.
