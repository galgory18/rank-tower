# RANK TOWER — AI가 추천한 순위로 탑을 쌓는 1분 게임

**AI 추천 브랜드를 찾는 사람이, 이번 주 1위가 누구인지 눈으로 확인하고 싶을 때 여는 게임.** GenRank.com이 매주 재는 "AI가 추천한 브랜드 순위"의 상위 8개를 블록으로 바꿔, 8위부터 1위까지 받침대 위에 쌓습니다. 블록 너비는 실제 GenRank 점수에 비례하고, 맨 꼭대기에는 이번 주 1위 브랜드가 왕관을 씁니다. 한 판은 3개 지수, 24개 블록, 약 1분입니다.

- **한국어**: `/` · **English**: `/en/`
- **장르**: 원버튼 스택 퍼즐 (PC: 클릭·스페이스 / 모바일: 탭)
- **공모전**: GenRank.com 개발·영상 공모전 2027 — 개발 트랙 출품작
- **데이터 출처**: [GenRank.com](https://www.genrank.com) — 화면 곳곳에 `출처: GenRank.com` 표기. 현재 배포본은 **정적 스냅샷(`data/snapshot.json`) 방식**이며, 2026-12-21 19:49 KST에 만든 오프라인 시드(한국어 측정 주 2026-52 / 영어 2026-49)를 보여 줍니다. 실시간 API를 브라우저에서 직접 호출하지 않습니다.

---

## 1. 무엇을 하는 게임인가

| 단계 | 내용 |
|---|---|
| 오늘의 탑 / 분야 골라 쌓기 | 3개 지수를 고릅니다. '오늘의 탑'은 날짜와 측정 주(`2026-52`)로 정해지고, '분야 골라 쌓기'는 관심 분야(서비스·장소·소프트웨어·제품·콘텐츠…)를 고르면 그 안에서 뽑습니다. |
| 쌓기 | 8위 브랜드 블록이 크레인에 걸려 좌우로 움직입니다. 탭·클릭·스페이스로 떨어뜨려 아래 블록 위에 얹습니다. |
| 점수 | 아래 블록 중심에서 ±6px 안에 맞히면 **완벽(+200, 콤보 +1, 콤보 1당 +40)**, ±16px은 좋아요(+100), 그 밖은 안착(+40). 세 번 놓치면 기둥이 바닥나 게임 오버. |
| 무게중심 | 쌓은 블록들의 무게중심이 받침대 안쪽 한계(±96px)를 넘으면 탑이 무너집니다. 큰 블록(1위)이 위에 오기 때문에 가운데 정렬이 중요합니다. |
| 발견 | 1위 블록을 올리면 그 지수의 실제 숫자로 만든 사실 3줄(1·2위 격차, 가장 좁은 한 칸, 가장 큰 벽)과 전체 지수 중 1·2위가 가장 가까운 곳('스냅샷 발견')이 나옵니다. |
| 공유 | 클리어/결과 화면에서 완성된 탑을 1080×1350 공유 카드(PNG)로 **바로 미리 보고**, Web Share(지원 시 PNG 파일 포함) 버튼으로 공유하거나, 기록을 복사·PNG로 저장할 수 있습니다. 미지원 브라우저에서는 기록 복사/사진 저장으로 안내하며 폴백합니다. |

### 심사 기준(GenRank 개발 트랙 10개 항목)과 이 게임의 대응

| 항목 | 이 게임에서 확인되는 것 |
|---|---|
| 독창성 | 순위표·대시보드·1위 맞히기 퀴즈가 아니라, **순위를 쌓는 물리 규칙**으로 바꿨습니다. 블록 너비·색·점수·왕관이 모두 API 값에서 나오며, 무게중심이 받침대를 벗어나면 탑이 무너집니다. |
| 데이터의 새 쓰임 | 순위·점수를 '게임의 물리와 점수'로 엮고, API 응답만으로 계산한 사실(최소·최대 격차, 이번 주 가장 치열한 1위 싸움)을 근거와 함께 보여 줍니다. |
| 사용자와 문제 | 첫 화면 한 줄: "AI가 추천한 순위 그대로, 8위부터 1위까지 탑을 쌓으세요." 튜토리얼 3단계, 첫 방문 자동 안내, 다시 올 이유(매일 바뀌는 오늘의 탑 · 매주 바뀌는 순위 · 최고 기록 저장). |
| 핵심 기능 | 8개 블록·3개 지수·1분 완주. 플레이 중 오른쪽 '이번 지수' 판이 실제 순위표(점수·전주 대비·GenRank 링크)로 채워지고, 놓친 블록은 기둥을 잃고 같은 블록으로 재도전합니다. |
| 디자인과 만듦새 | 인쇄 공방·나무 블록 느낌(따뜻한 종이, 잉크 외곽선, 버밀리온·머스터드·틸). 보라/파랑 그라데이션·이모지 아이콘·유리 상자·비슷한 카드 격자 없음. 문구는 이 서비스에 맞게 구체적으로 작성. |
| 검색 노출 | 정적 생성(SSG). `index.html` 첫 HTML에 제목·소개·오늘의 탑 3개 지수·1위·사용법·이번 주 발견·전체 지수 목록이 들어 있음. 페이지마다 title·meta description·og:image(`assets/og/*.png`), 지수(`c/…`)·브랜드(`e/…`)·질문(`q/…`)별 개별 주소, `sitemap.xml`, `robots.txt` 허용. |
| GenRank.com 연결 | 순위 행마다 해당 브랜드 GenRank 페이지로 가는 `↗` 링크, 지수 제목 옆 "GenRank.com에서 이 지수 보기", 측정 주·에디션·스냅샷 생성 시각 표기, 하단 `출처: GenRank.com`, 질문 페이지 링크. 응답은 정적 스냅샷(`data/snapshot.json`)에 저장해 쓰며, 실시간 API를 직접 호출하지 않습니다. API 키를 연결해 주간 작업을 돌리면 API v2 응답으로 스냅샷과 페이지를 다시 만듭니다. |
| 안정성 | API 키는 서버 환경변수/Secret에만 둠(저장소·화면에 없음). 로딩·지연("응답이 조금 늦어지고 있어요")·실패(재시도 버튼 + 스냅샷 설명)·데이터 없음(8개 미만 지수 제외) 상태 처리. 이 README에 실행법·API 경로 기재. |
| 확산 | 공개 GitHub 저장소(스타·포크), 시연 영상 + 소개 글. `docs/submission_pack.md`에 문구 준비. |

---

## 2. 실행 방법

정적 사이트입니다. 빌드 도구 없이 로컬 서버 하나면 됩니다.

```bash
cd contests/genrank_game

# (선택) 시드 스냅샷 다시 만들기 — GenRank.com 공개 지수 페이지에서 추린 오프라인 시드
python3 scripts/build_seed_snapshot.py

# 정적 페이지 167장 + OG 이미지 생성
python3 scripts/build_static.py            # 사이트 주소를 넣으려면: --site-url https://galgory18.github.io/rank-tower

# 로컬 서버 (시드 스냅샷 모드)
python3 scripts/dev_server.py              # http://127.0.0.1:8765/

# 실시간 API 프록시 모드 (GenRank API 키가 있을 때)
GENRANK_API_KEY=grk_... python3 scripts/dev_server.py
```

- `python3 scripts/dev_server.py` 없이 `index.html`을 바로 열어도(파일 URL) 게임은 동작하지만, `fetch('data/snapshot.json')` 때문에 로컬 서버 사용을 권장합니다.
- 첫 방문 시 튜토리얼이 자동으로 열립니다(3단계). `data/snapshot.json`이 없으면 오류 안내와 재시도 버튼이 표시됩니다.

## 3. 배포 (현재 상태: https://galgory18.github.io/rank-tower/)

- 공개 저장소: https://github.com/galgory18/rank-tower (Public, `main` 브랜치, GitHub Pages `main` / `/ (root)`)
- 배포 URL: https://galgory18.github.io/rank-tower/ · 영문: https://galgory18.github.io/rank-tower/en/
- 현재 배포본은 **정적 스냅샷(오프라인 시드) 모드**입니다: `data/snapshot.json`의 `meta.source`는 `genrank-public-web`, `generated_at`은 2026-12-21 19:49 KST이며, 한국어 측정 주 2026-52(10개 지수) · 영어 2026-49(4개 지수)입니다. 화면 헤더·푸터·정보 패널에 이 측정 주와 생성 시각이 표시됩니다. `GENRANK_API_KEY` Secret은 아직 설정하지 않았습니다.

배포/갱신 절차:
1. 이 폴더(`contests/genrank_game/`)를 `galgory18/rank-tower` 저장소에 반영합니다(빌드된 HTML이 저장소에 들어 있으므로 Pages는 별도 빌드 단계가 없습니다).
2. **Settings → Secrets and variables → Actions**에 `GENRANK_API_KEY`(GenRank 참가 등록으로 받은 `grk_…` 키)를 추가하고 **Variables**에 `RT_SITE_URL`=`https://galgory18.github.io/rank-tower`을 넣습니다.
3. **Actions → refresh-genrank-snapshot → Run workflow**를 한 번 실행하면 `data/snapshot.json`과 모든 정적 페이지가 API v2 응답으로 다시 만들어집니다(이후 매주 월요일 06:00 KST 자동).
4. (선택) 실시간 체크 프록시: `worker/`의 Cloudflare Worker를 배포하고(`wrangler kv namespace create RT_KV`, `wrangler secret put GENRANK_API_KEY`, `wrangler deploy`), 사이트를 `--proxy`로 다시 빌드하면(`python3 scripts/build_static.py --site-url https://galgory18.github.io/rank-tower --proxy`) 페이지가 `/api/genrank/snapshot`을 먼저 조회합니다. Worker가 없어도 주간 Action만으로 동작합니다.

> API 키는 절대 저장소에 커밋하지 마세요. `scripts/refresh_snapshot.py`는 환경변수 `GENRANK_API_KEY`만 읽고, `data/snapshot.json`에는 키가 들어가지 않습니다.

## 4. GenRank.com API v2 사용 내역

| 경로 | 어디에 쓰나 |
|---|---|
| `GET /runs?language=ko\|en&weeks=N` | 새 주간 측정이 `completed` 되었는지 확인해 스냅샷을 갱신할지 결정 (Worker 10분 캐시 / Action 주간 실행) |
| `GET /categories?language=ko\|en&limit=1000` | 지수 목록·브랜드 수·질문 수·상위 3 (스냅샷의 `order`, `leaders`, 그리고 '이번 주 발견' 계산) |
| `GET /categories/{key}/rankings?language=ko\|en&limit=10` | 블록 8개(순위·브랜드·점수·전주 대비 `previous_rank`) — 게임의 핵심 결과 |
| `GET /categories/{key}/questions?language=ko\|en&limit=12` | 지수 페이지·질문 페이지(`q/…`) |

- **캐시/갱신**: 결과는 `data/snapshot.json`에 저장합니다. 주간 Action이 `/runs`를 확인해 새 주가 완료되었으면 경로들을 다시 읽어 스냅샷과 HTML을 재생성합니다. dev 서버/Worker 프록시는 `/runs`를 10분에 한 번만 확인하고 새 주면 다시 읽어 캐시를 갱신합니다. **현재 배포본은 API 키 없이 만든 오프라인 시드 스냅샷을 정적으로 서빙하며 브라우저에서 실시간 API를 호출하지 않습니다.** 페이지의 헤더·푸터·정보 패널(`#bomSourceNote`)에 `정적 스냅샷 · 측정 주 … · 생성 2026-12-21 19:49 KST`처럼 그대로 표시됩니다.
- **호출 한도**: 공모전 참가 키는 분당 30건·하루 1,000건·한 달 10,000건입니다. 스크립트는 기본 2.1초 간격으로 호출하며(분당 약 28건), 429 응답의 `Retry-After`를 존중합니다. 200개 지수 × 주 1회 ≈ 월 800건으로 한도 안에 들어갑니다.
- **키 보안**: 키는 `Authorization: Bearer` 헤더에만 쓰고 저장소·HTML·스냅샷에 남기지 않습니다. 브라우저는 GenRank API를 직접 부르지 않고(서버 프록시 또는 저장된 스냅샷만 사용) 합니다.

### 오프라인 시드에 대하여

이 저장소의 `data/snapshot.json`은 **GenRank.com 공개 지수 페이지**(한국 10개 지수 주 2026-52 / 2026-12-20 에디션, 북미 4개 지수 2026-49 / 2026-12-01 에디션)에서 2026-12-21 19:49 KST에 추린 시드입니다. `meta.source`가 `genrank-public-web`으로 표시되며, 정우님이 API 키로 `refresh_snapshot.py`를 한 번 실행하면 `genrank-api-v2`로 바뀌면서 전체 지수로 확장됩니다. 시드의 브랜드 링크(`e/…`)·지수 링크(`c/…`)는 GenRank.com 공개 URL 규칙을 따르며, API로 갱신하면 응답의 `slug`로 다시 만들어집니다. 영어판(`/en/`)은 한국어판과 같은 시각에 생성된 영문 에디션 기준 주(2026-49)를 그대로 표시하며, 한국어 측정 주(2026-52)를 영어판에 옮겨 적지 않습니다. API 문서 링크는 `https://www.genrank.com/api/v2/docs.md`(평문)와 `https://www.genrank.com/api/v2/docs`(OpenAPI 3.1)를 함께 둡니다.

## 5. 프로젝트 구조

```
index.html, en/index.html     게임 (첫 HTML에 소개·오늘의 탑·스냅샷 발견 포함)
c/, e/, q/                    지수·브랜드·질문 정적 페이지 (en/ 아래 동일)
assets/css/style.css          디자인 시스템 (종이·잉크, 반응형)
assets/js/i18n.js             한국어/English 문자열
assets/js/audio.js            Web Audio 합성 효과음 (음원 파일 없음)
assets/js/app.js              게임 엔진 (캔버스 480×720, 상태 머신, 포스터, 접근성)
assets/og/                    1200×630 공유 이미지 (지수별 포함)
data/snapshot.json            API 응답 형태의 스냅샷
scripts/build_seed_snapshot.py 공개 페이지 기반 오프라인 시드 생성 (1회성)
scripts/refresh_snapshot.py   GenRank API v2 → 스냅샷 갱신 (키는 환경변수)
scripts/build_static.py       정적 페이지 + OG 이미지 생성
scripts/dev_server.py         로컬 서버 + /api/genrank/* 프록시
worker/                       (선택) Cloudflare Worker KV 프록시
.github/workflows/refresh.yml 매주 월요일 06:00 KST 갱신 Action
tests/                        check_links.py · verify.py(Playwright) · mock_api.py · run_checks.sh
docs/proposal_ko.md           게임 기획서 (GenRank 개발 트랙 + 컴:온 일반 게임 부문 겸용)
docs/RANK_TOWER_기획서.pdf     위 기획서의 PDF (컴:온 기획서 1파일 50MB 규격용)
docs/submission_pack.md       공모전별 요강·제출 체크리스트·붙여넣을 문구·정우님 할 일·컴:온 문의 메일
docs/demo_video_script.md     60~90초 시연 영상 + 5분 컴:온 영상 스토리보드와 YouTube 문안
docs/chroma_submission_en.md  Chroma Awards 영문 제출 문안 (Puzzle & Strategy)
docs/thumbnail.png            Chroma·YouTube 썸네일 1280×720
screenshots/                  검수 스크린샷 (시작·튜토리얼·플레이·클리어·완성·게임오버·모바일·영문)
```

## 6. 검증

```bash
sh tests/run_checks.sh          # 링크·SEO 검사 + mock API로 refresh/프록시 검증 (브라우저 불필요)
# 실제 브라우저 검수 (Playwright + Chromium 필요)
python3 scripts/dev_server.py --port 8765 &
python3 tests/verify.py --base http://127.0.0.1:8765 --out screenshots
```

`tests/verify.py`는 데스크톱(한국어)으로 3개 지수 24개 블록을 완주하고, 게임 오버(기둥 소진·무게중심 붕괴), 깊은 링크(`?c=`), 포스터 다운로드, 기록 복사, 모바일(390×844) 시작·탭 조작·가로 넘침 0, 영어 페이지, 지수·브랜드·질문 페이지를 확인하고 17장의 스크린샷과 `screenshots/report.json`을 남깁니다.

## 7. AI 도구 사용 범위 (정직한 기재)

- **사용 도구**: Claude (Anthropic) — AI 코딩 도우미.
- **사용 범위**: 게임 코드 초안과 리팩터링, 정적 생성 스크립트, 문안·문서 초안 작성. 디자인 방향, 게임 규칙(블록 너비 = 점수, 무게중심 붕괴, 기둥 3개), 데이터 선택과 최종 문구는 제작자가 정하고 검수했습니다.
- **데이터와 화면**: 심사 AI에게 지시하는 문구를 넣지 않았습니다. 모든 순위·점수는 GenRank.com 응답에서만 나오고, 하드코딩한 순위 데이터가 없습니다(오프라인 시드는 공개 페이지에서 생성한 별도 JSON이며 `meta.source`로 구분).
- **폰트**: Black Han Sans, Archivo Black, IBM Plex Mono, Noto Sans KR (모두 SIL Open Font License, Google Fonts).
- **사운드**: Web Audio API로 실시간 합성 (외부 음원 없음).
- **이미지**: UI·블록·OG 이미지는 코드(캔버스·SVG·Pillow)로 제작 (외부 이미지 없음).

## 8. 라이선스·출처

- 게임 코드·문안·디자인: 제작자(문정우) 소유.
- 순위·점수·질문 데이터 및 브랜드 이름: **출처: GenRank.com** (각 화면과 문서에 표기). 브랜드 이름은 순위 보도·비교 목적의 명시적 인용이며 GenRank.com의 1위 표시 사용 규칙을 따릅니다.
- 이 작품은 GenRank.com 개발·영상 공모전 2027 개발 트랙 출품작이며, GenRank.com 운영사와 별도로 제작되었습니다.
