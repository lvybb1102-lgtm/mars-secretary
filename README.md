# 마르스 비서실 (모바일)

스마트폰 브라우저에서 단독으로 실행되는 「마르스 비서실」 웹앱입니다.

- 주소: https://lvybb1102-lgtm.github.io/mars-secretary/
- 디자인 기준서: [`DESIGN.md`](./DESIGN.md) — Claude(따뜻한 크림·테라코타) × Notion(흰 카드·헤어라인·단단한 타이포). 화면을 고칠 때는 이 문서의 토큰만 씁니다.
- 안드로이드 크롬: 주소를 연 뒤 오른쪽 위 ⋮ → **홈 화면에 추가**(또는 설치) → 앱처럼 실행
- 모든 대화·작업·메모·**지침**은 **각 기기 브라우저의 localStorage**에만 저장됩니다. 서버로 전송되지 않습니다.
- AI 응답을 쓰려면 앱 → 설정(⚙️)에서 본인의 Google AI Studio 키(또는 OpenAI · Groq · OpenRouter 무료 키)를 넣습니다. 키는 그 기기 브라우저에만 저장되며 이 저장소에는 들어 있지 않습니다.

## 🚀 자비스 HUD (`/jarvis-hud/`)

- 주소: https://lvybb1102-lgtm.github.io/mars-secretary/jarvis-hud/
- 원형 HUD 코어(Canvas) · 한국어 음성 대화(Web Speech) · Gemini `3.6-flash`(자동 대체) · BUILD PLAN 단계별 계획 패널.
- 빠른 실행 4종(업무 브리핑·잉크원 홍보·A/S 초안·사업 아이디어)은 키 없이도 맛보기 응답으로 동작합니다.
- 키는 `jarvis-hud`에서 독립 저장(`marshud_gemini_key_v1`)되며, 기존 `field-studio`·비서실 키가 있으면 설정에서 가져올 수 있습니다. 코드·저장소에 키 없음.
- 단독 파일: `downloads/마르스_자비스_HUD.html` (파일 하나로 실행). 상세는 `jarvis-hud/README.md`.

## 🧵 AI 자동화 스레드 스튜디오 (`/threads-studio/`)

- 주소: https://lvybb1102-lgtm.github.io/mars-secretary/threads-studio/
- PC(`127.0.0.1:8765`) 스튜디오 화면을 폰용으로 옮긴 단독 HTML PWA. **30일 60편(아침·저녁) 내장 초안 + 첫 댓글 꿀팁**, 최소 루틴 7항목 체크 → 달성률(포스팅 40% + 소통 60%)·연속 출석 실시간 계산, 본문 복사·예약·발행 이력·오늘 복기까지 한 화면.
- 글 생성은 **내장 한국어 엔진(무료·키 불필요)** 이 기본, OpenAI 키를 넣으면 실제 API 생성. Threads 자동 발행은 하지 않습니다(스레드 앱 열기·공유로 수동 발행, 서버 연동 방법은 앱 안 `🔌 API 연동 안내`).
- 상태는 기기 localStorage에만 저장(`threads-studio-v1`)되고 JSON 백업/복원이 됩니다. 상세는 `threads-studio/README.md`.

## 📚 통합 지침서 v2 자동 탑재 (v8 · 2026-12-21)

- 앱을 열면 `./knowledge_base.json`을 자동으로 불러와 지침 목록에 **「📚 통합 지침서 v2.0 (자동 탑재)」**로 넣습니다. 수동으로 `.md`를 올리지 않아도 바로 적용됩니다(기존 `.md`·`.txt` 수동 불러오기·직접 쓰기·편집·내보내기는 그대로 유지).
- 구조: `{ title, version, updated_at, source, public_safe, sessions: [{ id, date, kind, title, score?, text }] }` — `sessions`에 항목을 추가하고 `version`·`updated_at`만 올리면 다음 실행부터 자동 반영됩니다(설정 화면에 **버전 · 수정일 · 지식 건수 · 글자 수** 표시).
- 탑재 내용 4건: ① 11-27 핵심 업무 지침(수우전산·잉크원) ② 니케 핵심 업무·보고 지침(3단계 보고, 큐 6단계, 서치 5단계, 초3 교육자료 6단계, 부연설명·비용 공개, 로컬 4인방 노드 원칙) ③ 로컬 4인방 교육 1회차 일반 지식 ④ 2회차 일반 지식. **민감정보(키·계좌·사업자번호·개인/가족 정보·거래처 민감정보) 0건**만 담았습니다.
- `sw.js`(캐시 `mars-secretary-v9`)는 `knowledge_base.json`을 **네트워크 우선(`cache: 'no-store'`)**으로 받아, 매일 새벽 02:00 교육 루틴이 요약을 추가·푸시하면 다음 실행에 자동으로 최신 버전을 읽습니다. 오프라인·`file://`에서는 이전에 저장된 자동 탑재 지침을 그대로 씁니다.
- **작업실 상단 카드(v9 · 2026-12-21)**: `작업실` 탭 맨 위에 **📚 교육 · 통합 지침서** 카드가 `knowledge_base.json`의 `version`·`updated_at`·`sessions`를 그대로 읽어 자동으로 그려집니다(하드코딩 없음). 교육 회차 카드(`kind: edu`)를 먼저 최신순으로, 핵심 지침 카드를 뒤에 두고, 카드를 탭하면(`details/summary`) 요약 본문이 펼쳐집니다. `upcoming: { label, at }`(선택)이 있으면 **⏰ 다음 회차 예정** 줄을 보여 주고, 그 날짜의 교육이 `sessions`에 들어오거나 시각이 지나면 자동으로 숨습니다. 기존 업무 카드·필터·`localStorage` 데이터는 그대로 보존됩니다.

## 🆓 무료 AI — Groq · OpenRouter `:free` (v8 · 2026-12-21)

- 설정(⚙️) → **「🆓 무료 AI (Groq · OpenRouter :free)」**에서 각 서비스 키를 넣고 **🔌 연결 테스트**를 눌러 확인합니다. 키는 **그 기기 브라우저(localStorage)에만** 저장되고 저장소·백업 파일에는 남지 않습니다. 예상 비용은 **0원 (무료 티어)** — 카드 등록이 필요 없습니다.
- **Groq**(`https://api.groq.com/openai/v1/chat/completions`, 키 발급 `console.groq.com/keys`): 기본 `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`. (2026-12-21 확인: 무료 티어는 위 3개, `llama-3.3-70b-versatile`은 2026-08-16 무료 티어 종료로 엔터프라이즈 전용 — 목록에는 남기되 기본에서 제외. 무료 한도 2026-12-15 고지: 모델당 분당 10회·하루 100회·하루 200K 토큰.)
- **OpenRouter**(`https://openrouter.ai/api/v1/chat/completions`, 키 발급 `openrouter.ai/keys`): 입력·출력 단가가 모두 $0인 `:free` 모델만 — 기본 `google/gemma-4-31b-it:free`, `z-ai/glm-5.3:free`, `nvidia/nemotron-3-ultra-550b-a55b:free`, `nvidia/nemotron-3.5-lightning:free`, `prime-intellect/intellect-4:free`, `openrouter/free`.
- 지목: **`@무료`**(설정한 우선 순위: 자동=키가 있는 곳, 둘 다면 Groq 우선) · **`@그록`** · **`@오픈라우터`**. 회의실 입력줄의 **「응답 AI」 선택기**(자동 / Gemini / 지피티 / Groq 무료 / OpenRouter 무료)로 멘션 없는 기본 응답도 고릅니다.
- 무료 AI도 통합 지침서를 system으로 넣어 답하고, 사용 토큰은 기록하되 단가 0이라 비용은 0원으로 집계됩니다. 키가 없으면 발급 링크와 함께 안내만 하고 설정을 열어 주며, **기존 Gemini·지피티 동작에는 영향이 없습니다**(`@all`은 기존 5명 그대로).

## 지침(공통 규칙) 기능

- 설정(⚙️) 맨 위 **「📜 비서실 공통 지침」**에서 지침을 직접 입력하거나 `.md`·`.txt` 파일로 불러옵니다.
- 지침은 기기별 localStorage에만 있고 **공개 저장소에는 올라가지 않습니다**(내장 기본 업무 규칙 프리셋과 `knowledge_base.json`만 공개 저장소에 있음 · 민감정보 없음).
- 활성화된 지침만, 총 24,000자까지 systemInstruction에 들어갑니다. 설정 화면에 글자·토큰·호출당 추가 비용이 표시됩니다.
- JSON 백업/복원에 지침이 함께 담깁니다.

## 파일

| 파일 | 설명 |
|---|---|
| `index.html` | 앱 전체(HTML·CSS·JS 단일 파일) |
| `manifest.webmanifest` | 홈 화면 아이콘·앱 이름·standalone 설정 |
| `sw.js` | 오프라인 백업용 서비스 워커(네트워크 우선) · 현재 캐시 `mars-secretary-v9` |
| `knowledge_base.json` | 📚 통합 지침서 v2 (자동 탑재 · `{version, updated_at, upcoming?, sessions}` · 민감정보 0건) |
| `assets/office-map.jpg` | 🗺️ 클레이 3D 오피스 맵 일러스트(1,200×960 · 약 180KB) |
| `icon-192.png` · `icon-512.png` · `icon-maskable-512.png` · `apple-touch-icon.png` | 왕관 아이콘 |

## 사진·파일 첨부와 이미지 생성 (2026-11-27)

- **📎 첨부**: 사진은 긴 변 1,280px JPEG로 자동 축소해 `inlineData`로 보내고, PDF는 8MB 이하, 문서(.txt .md .csv .json .log .html)는 텍스트로 프롬프트에 붙입니다. 채팅 저장에는 썸네일만 남겨 localStorage를 보호합니다.
- **🎨 이미지 생성**: Nano Banana 계열 모델로 생성·저장(다운로드). 2026-11-27 실측 기준 장당 약 64원(2.1 1K, 생각 토큰 포함)~194원(Pro 1K). **선불 결제된 API 키에서만 동작**합니다.
- 실제 모델·실측 단가·검증 결과는 `downloads/2026-11-27_마르스_비서실_모바일_사용법.md` 10~11장 참고.

수정 후 `main`에 푸시하면 1분 안팎으로 반영됩니다.

## 🧠 OpenAI(지피티) — 2026-11-27 추가

- 설정(⚙️) → **「🧠 OpenAI (지피티 · 전략)」** 에 `sk-...` 키를 붙여넣고 **🔌 연결 테스트** → 저장. 키는 **그 기기 브라우저(localStorage)에만** 저장되고 저장소에는 들어가지 않습니다.
- 모델 6종과 1회 예상 비용을 고를 수 있습니다: **GPT-6 Luna(기본 · 약 0.8원)** · GPT-5 mini(약 2.7원) · GPT-6.1 Terra(약 7.7원) · GPT-6.2 Sol(약 15원) · GPT-4o mini(약 1원 · 2027-01-14 지원종료 예정) · GPT-4.1 mini(약 2.7원). (입력 2,000 + 답변 700토큰 기준 추정, 2026-11-27 OpenAI 가격표)
- `@지피티`는 **전략·분석·비교** 담당. `https://api.openai.com/v1/chat/completions`로 1회 호출하며, **활성 공통 지침을 system**으로, **사진은 `image_url`(base64 data URL)** 로, 문서(.txt .md .csv .json .log .html)는 텍스트로 함께 보냅니다. 사용 토큰은 오늘 비용 합계에 들어갑니다.
- `@all`은 Gemini 4명 **합본 1회** + 지피티 **1회** = 총 2회 호출.
- OpenAI 키가 없을 때: `@지피티`만 지목하면 **"OpenAI API 키가 필요합니다" 안내 후 설정을 엽니다**. `@all`이면 지피티만 **1줄 안내로 건너뛰고** Gemini 4명은 정상으로 답합니다(오류 없음).
- PDF는 ChatGPT API가 직접 읽지 못해 지피티 답변에서는 제외하고 한 줄로 알립니다(사진·문서는 정상).
- OpenAI 호출은 브라우저 → `api.openai.com` 직접 호출이라 키가 폰 밖으로 나가지 않습니다(Google Gemini와 같은 방식).

## 🗺️ 오피스 맵 (2026-11-27 v6)

- 회의실 탭 맨 위에 **「오피스 맵」 카드**가 있습니다. 클레이 3D 오피스(수우전산·잉크원 사무실 기초) 이미지 위에 **대회의실 · 지휘실 · 라운지** 알약 버튼이 올라가 있고, 누르면 실제 공간 모드가 바로 바뀝니다(아래 공간 칩과 완전 동기화).
- 오른쪽 위 **접기 / 펼치기** 버튼으로 카드를 접을 수 있고, 접은 상태는 그 기기에 저장됩니다(대화할 때 화면을 넓게 쓰려면 접어 두세요).
- 이미지는 코드가 아니라 `assets/office-map.jpg` 자산입니다. 서비스 워커가 프리캐시하므로 오프라인에서도 지도가 보입니다.
- `downloads/마르스_비서실_모바일.html`(단일 파일판)에는 같은 이미지가 **base64로 내장**되어 있어, PC에서 `file://`로 열어도 지도가 깨지지 않습니다.
