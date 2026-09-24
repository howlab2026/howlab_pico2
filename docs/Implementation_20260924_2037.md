# Implementation_20260924_2037.md

## 상세 구현 내역

### 1. 루트 AGENTS.md 가이드 생성
- **파일 경로**: [AGENTS.md](file:///c:/Work/AntiGravity/%ED%95%98%EC%9A%B0%EB%9E%A9%EA%B5%90%EC%8A%B5%EC%86%8C_%ED%94%BC%EC%BD%942W_20260924/AGENTS.md)
- **주요 항목**:
  1. 프로젝트 개요 & 핵심 철학 (독립형 AP, 저메모리 안정성, 직관적 UX)
  2. 하드웨어 사양 및 Grove Shield 핀/포트 매핑 규격표 (좌측: SPI0, UART0, UART1, D16, D18, D20 / 우측: I2C0, I2C1, A0, A1, A2)
  3. 네트워크 환경 및 주의사항 (Wi-Fi AP `howlab_pico2`, IP `192.168.4.1`, 유선랜 분리 구조 안내)
  4. 모듈별 코드베이스 아키텍처 및 핵심 API 상세
  5. 배포 워크플로우 (COM8 프로세스 점유 해제, `mpremote cp`, 백그라운드 구동)
  6. 에이전트 필수 준수 규칙 (기존 코드 보존, docs/ 4종 문서 생성)
