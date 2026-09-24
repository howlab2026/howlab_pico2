# DevelopmentPlan_20260924_2102.md

## 완료된 계획 (Completed)
- [x] `sensor_manager.py`의 `round(..., 1)` 하드코딩 제거 및 원본 정밀도 float 보존
- [x] 센서 14종에 대한 측정범위(`range`) 및 기본 권장 소수점 자릿수(`default_decimals`) 정의
- [x] `data_logger.py`에서 사용자 지정 소수점 자릿수(`self.decimals`)에 따른 정확한 CSV 포맷팅 반영
- [x] `www/index.html` 센서 카드에 측정범위 표시 및 실시간 화면 소수점 동기화
- [x] 피코 2W 업로드 및 실시간 수집 검증: 소수점 4자리 CSV 파일(`data/20210101_010400.csv`) 기록 확인 완료

## 향후 확장 계획
- 신규 커스텀 센서 등록 모달에서도 사용자가 측정범위(최소/최대)와 소수점 자릿수를 직접 입력할 수 있도록 옵션 확장.
