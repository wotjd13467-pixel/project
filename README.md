# 메이플스토리 2026 겨울 챌린저스 월드 시즌5 플래너

- **웹 플래너 (GitHub Pages)**: https://wotjd13467-pixel.github.io/project/
- **기준 쇼케이스**: 2026 겨울 쇼케이스 '셀렉션(SELECTION)' (2026-12-12 발표)
- **연동 캐릭터 (엘리시움 / 여캐)**: `설아델루`, `레테의잔`, `큔랄`, `른웽`

## 디렉토리 구성

- `index.html` — 크롬 단독 실행 및 GitHub Pages용 올인원 플래너 (다크/라이트 모드, 6개 탭, Nexon Open API 실시간 동기화 지원)
- `maple/sync_nexon_api.py` — 4캐릭 기본정보·스탯·장비·외형·심볼·HEXA·유니온 조회 및 `maple/roster.json` / `index.html` 자동 주입 스크립트
- `maple/roster.json` — 최신 Nexon Open API 동기화 스냅샷
- `maple/01_showcase_2026_winter.md` — 쇼케이스 핵심 요약 및 12/17 패치노트 검증 목록
- `maple/02_challengers_s5_plan.md` — 챌섭 시즌5 뷰티 익스프레스 우회 + 자유 전직 실행 계획 (루트 A/B)
- `maple/03_specup_roadmap.md` — 직변 전/후 3단계 스펙업 순서 및 부위별 투자 기준표
- `maple/04_malgeum_youtube_log.md` — `@메이플스토리맑음` 유튜브 모니터링 로그