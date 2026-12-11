# 📜 HISTORY.md - 하우랩 피코 2W MBL 플랫폼 개발 및 배포 이력 관리

> 본 문서는 프로젝트의 주요 버전 릴리스, 하드웨어 확장, 기능 고도화 및 배포 이력을 시간순으로 추적 관리하는 마스터 변경 이력서입니다.

---

## 🔖 버전별 변경 이력 (Release & Change Ledger)

| 버전 | 일시 (KST) | 커밋 SHA | 주요 변경 사항 | 배포 대상 | 상세 문서 |
| :---: | :--- | :---: | :--- | :--- | :--- |
| **v3.3.2** | `2026-12-11 14:46` | *(최신)* | **실시간 그래프 렌더링 전면 수정**: 일정값/100 초과 센서값(TDS·조도·기압 등) Y축 이탈 버그 수정, 1샘플 즉시 표시·원형 포인트 마커·동적 X축 스케일링, 캔버스 자동 재측정 및 수집 시작 시 그래프 자동 펼침·즉시 첫 폴링 | Pico 2W (`COM15`) · GitHub · Vercel | [HISTORY.md](HISTORY.md) |
| **v3.3.1** | `2026-12-11 14:32` | `7bed422` | **긴급 핫픽스**: `SciChart.draw()` 격자선 루프 내 추세선 중복 삽입으로 인한 `ReferenceError: ds is not defined`(스크립트 부팅 중단·센서 선택 불가) 수정 및 E2E DOM 런타임 전체 검증 통과 | Pico 2W (`COM15`) · GitHub · Vercel | [HISTORY.md](HISTORY.md) |
| **v3.3.0** | `2026-12-11 14:22` | `f4c87fd` | **구조화된 통계 요약 JSON 기반 클라우드 LLM 연동**, 교과 이론값 대비 오차 원인 추론, **`[실험 목적–가설 검증–데이터 요약–오차 분석–결론]` 5단 탐구 보고서** 구조화, 표준 샘플(온도 변화·거리 이동) 테스트 버튼 및 인접 보간 스파이크 탐지 정밀화 | Pico 2W · GitHub · Vercel | [Implementation_20261211_1422.md](Implementation_20261211_1422.md) |
| **v3.2.0** | `2026-12-11 14:18` | `2e39dc0` | **실시간 핵심 통계(최고·최저·변화율·추세선 기울기·$R^2$) 자동 연산 & 차트 추세선 오버레이**, **AI 실시간 코칭 엔진**(`#sec-coach`: 실시간 결과 해석·오차 원인 진단·5대 루브릭 탐구 보고서 초안 피드백 & 추천 문장 원클릭 삽입) 구현 | Pico 2W · GitHub · Vercel | [Implementation_20261211_1418.md](Implementation_20261211_1418.md) |
| **v3.1.1** | `2026-12-11 13:50` | `e322e59` | 전체 작업·질의응답 세션 로그(`SessionLog_20261211_1350.md`) 및 마스터 이력 관리(`HISTORY.md`) 구축 | GitHub · Vercel | [SessionLog_20261211_1350.md](SessionLog_20261211_1350.md) |
| **v3.1.0** | `2026-12-11 13:45` | `73bafa0` | `.vercel.app` 자동 데모 감지 추가, Vercel 프로젝트(`howlab-pico2`) 신규 연동 및 프로덕션 배포(`READY`), GitHub Pages `gh-pages` 최신화 | GitHub · GitHub Pages · **Vercel** | [Implementation_20261211_1350.md](Implementation_20261211_1350.md) |
| **v3.1.0** | `2026-12-11 12:57` | `004a49f` / `5f93f79` | **24종 센서 특성 기반 `🤖 AI 자료분석` 엔진** 개발 (IQR·Z-Score·스파이크 이상치, 선형회귀 $R^2$, 피어슨 상관계수, 실험보고서 초안 복사/마크다운/인쇄/선택적 Gemini 심화 고찰) 및 `COM15` 배포·수질센서(`A0`, `0.748V` ≈ `277 ppm`) 진단 | Pico 2W (`COM15`) · GitHub | [Implementation_20261211_1257.md](Implementation_20261211_1257.md) |
| **v3.0.0** | `2026-12-11 12:48` | `004a49f` | **수위(`water_level`)·토양수분(`soil_moisture`) 센서 2종 추가(총 24종)**, 2점 건조/침수 보정, **IF-THEN 스마트 자동 제어 규칙 엔진**, 실시간 과학 통계 바·정규화 차트·PNG 저장·수업 프리셋 4종, `_send_error()` UTF-8 길이 버그 수정, 웹 IDE 핵심 파일 삭제 보호 | Pico 2W (`COM14`) · GitHub | [Implementation_20261211_1248.md](Implementation_20261211_1248.md) |
| **v2.1.0** | `2026-12-02 11:26` | `004a49f` | 종이질감(Paper Craft) + 게임화(레벨·XP·퀘스트 스탬프) 대시보드 리디자인, 7개 STAGE 보이기/숨기기 및 🎯 집중 모드 | Pico 2W · GitHub | [Implementation_20261202_1126.md](Implementation_20261202_1126.md) |
| **v2.0.0** | `2026-12-02 04:14` | `004a49f` | 구매 기자재 실물 드라이버(`drivers.py`: BH1750/BMP280/VL53L0X/ILI9341), 액추에이터 4종(`actuator_manager.py`), AP/STA/AUTO 네트워크 모드, I2C 스캔 및 실시간 보정 | Pico 2W · GitHub | [Implementation_20261202_0414.md](Implementation_20261202_0414.md) |
| **v1.0.1** | `2026-09-25 00:25` | `28f1f3e` | GitHub Pages 웹 데모 모드(`mockApi`) 및 루트 `index.html` 추가 | GitHub Pages | [Implementation_20260925_0025.md](Implementation_20260925_0025.md) |
| **v1.0.0** | `2026-09-24 23:50` | `601d1ae` | 하우랩 피코 2W 과학실험 센서 플랫폼 최초 릴리스 (14종 센서, Canvas 차트, CSV 로깅, 웹 IDE) | Pico 2W · GitHub | [Implementation_20260924_2350.md](Implementation_20260924_2350.md) |

---

## 🌐 운영 배포 엔드포인트 현황

- **실물 피코 2W 단독 AP**: SSID `howlab_mbl_ap001` → `http://192.168.4.1/` (`COM14` / `COM15` 배포 완료)
- **Vercel Production (자동 배포)**: https://howlab-pico2.vercel.app *(Project ID: `prj_GMaGYzo0izUKb6SMFVDbwE5ddXs7`)*
- **GitHub Pages (웹 데모)**: https://howlab2026.github.io/howlab_pico2/
- **GitHub Repository**: https://github.com/howlab2026/howlab_pico2

---

## 📌 이력 관리 규칙
1. 모든 유의미한 기능 개발·수정·배포 시 `docs/` 아래에 **`YYYYMMDD_HHMM`** 포맷의 4종 문서(`AGENTS`, `Implementation`, `Scratchpad`, `DevelopmentPlan`)를 생성합니다.
2. 주요 마일스톤 완료 시 본 [HISTORY.md](HISTORY.md) 상단에 새 행을 추가하고 `main` 및 `gh-pages` 브랜치에 커밋·푸시합니다.
