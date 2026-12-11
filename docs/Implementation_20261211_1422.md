# Implementation_20261211_1422 - v3.3 구조화 JSON LLM 연동 및 표준 샘플 품질 검증 상세

## 1. 핵심 통계 요약 JSON 페이로드 (`buildStructuredLlmPayload`)
- 원시(Raw) 시계열 전체를 전송하지 않고 `experiment_topic`, `hypothesis`, `curriculum_theory_reference`, `sensor_statistics`(최고·최저·평균·중앙값·표준편차·평균 변화율·추세선 기울기·$R^2$·이론값 대비 오차율·이상치 목록), `correlations`만 약 `850B` 내외 JSON으로 구조화.
- `{ } AI 전송 통계 JSON 보기` 버튼으로 실제 LLM 전송 페이로드를 대시보드에서 투명하게 확인 가능.

## 2. 5단 과학 탐구 보고서 구조 & 교과 이론값 대비 오차 분석
- `[1. 실험 목적] – [2. 가설 검증] – [3. 데이터 요약] – [4. 오차 분석] – [5. 결론]` 5단 템플릿으로 오프라인 자동 초안 생성 및 클라우드 LLM(Gemini) 심화 피드백 프롬프트 통일.
- 교과 이론값 입력(`#coachTheoryVal`) 시 평균 측정값과의 편차 및 상대오차(%)를 자동 계산해 오차 분석 항목에 반영.

## 3. 표준 실험 샘플 품질 테스트 & 스파이크 탐지 정밀화
- `loadStandardSample('temp' | 'distance')`: 온수 냉각 곡선(`ds18b20`) 및 등속 직선 이동(`vl53l0x_tof`) 표준 샘플 원클릭 로드.
- `analyzeDataset`의 스파이크 탐지를 인접 보간 편차(`localDev`) 기반으로 보완하여 단조 선형 추세 속 순간 스파이크(`640mm`, `31.2°C`)를 100% 정밀 탐지.
