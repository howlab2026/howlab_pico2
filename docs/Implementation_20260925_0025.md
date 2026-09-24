# 🛠️ Implementation_20260925_0025.md - GitHub Pages 세팅 상세 구현 내역

## 1. 코드 변경 사항

### 1.1 GitHub Pages 배포 방식 (Deploy from a branch)
- 토큰 scope 제약 없이 즉각 배포 가능한 `Deploy from a branch` 방식 채택
- 리포지토리 루트의 `index.html` 및 `gh-pages` 브랜치를 제공하여 즉시 호스팅 가능

### 1.2 `www/index.html` & `index.html`
- **상단 데모 배너 UI**:
  - `#demoBanner`: `linear-gradient` 테마 바탕의 상단 안내 바
  - 피코 실물 AP 주소(`http://192.168.4.1/`)와 데모 모드 안내 문구 제공
- **가상 백엔드 시뮬레이터 (`mockApi`)**:
  - `isPicoHardware = (window.location.hostname === '192.168.4.1')` 판정
  - 실물 피코 하드웨어 환경에서는 기존 REST API 비동기 fetch 호출
  - GitHub Pages 또는 기타 호스트에서는 자동으로 `mockApi`를 호출하여 14종 센서 측정값, 포트 설정, 차트 데이터 플로팅, CSV 파일 생성, 피코 파일 시스템 탐색기 및 코드 에디터 완전 동작 지원
- **가상 CSV 다운로드 (`downloadCsvFile`)**:
  - 데모 모드에서 Blob 생성기를 통해 로컬 PC의 다운로드 폴더로 가상 CSV 파일이 즉시 저장되도록 구현

### 1.3 `README.md`
- 상단 배지에 GitHub Pages 라이브 데모 배지 추가
- 빠른 시작 섹션 상단에 라이브 데모 바로가기(`https://howlab2026.github.io/howlab_pico2/`) 추가

## 2. 브랜치 및 저장소 구조
- `main` 브랜치: 전체 소스코드, 문서, GitHub Actions 워크플로우 포함
- `gh-pages` 브랜치: 정적 배포용 `index.html` 배포 브랜치
