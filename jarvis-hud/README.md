# 마르스 자비스 HUD (Jarvis HUD)

마르스 님(수우전산 · 잉크원 대표)을 위한 **원형 자비스 HUD 웹앱**입니다.
브라우저만 있으면 PC·스마트폰에서 바로 열리고, 한국어 음성으로 대화합니다.

- 주소: **https://lvybb1102-lgtm.github.io/mars-secretary/jarvis-hud/**
- 단독 파일: `downloads/마르스_자비스_HUD.html` (파일 하나로 열림 · PC `file://` 가능 · 오픈북 최신 사본 내장)
- 대표 화면: `downloads/2026-12-27_자비스HUD_v2_업그레이드_미리보기.png`

## 무엇이 들어 있나

| 항목 | 내용 |
|---|---|
| 원형 HUD | HTML5 Canvas 다중 링 · 궤도 입자 · 스캔 스윕 · 코어 글로우 |
| 4가지 상태 | `IDLE`(잔잔한 호흡) · `LISTENING`(마이크 파형·골드 링) · `THINKING`(빠른 회전·스윕) · `SPEAKING`(음성 리듬 파형) |
| 음성 대화 | Web Speech API `ko-KR` 마이크 버튼 → 말하면 바로 전송 · 하단 텍스트 입력도 지원 |
| 음성 출력 | **TTS 엔진 3종**: Gemini TTS(성우 8종) / ElevenLabs(복제 Mars) / 브라우저 기본 음성 · 문장 단위 분할 · 말 속도 · 음소거 |
| Gemini TTS 성우 | `Orus`(중저음 남성·기본) `Charon` `Fenrir` `Puck` `Kore` `Aoede` `Zephyr` `Leda` — 설정 › **음성 · 성우**에서 칩으로 선택, `목소리 미리듣기` |
| ElevenLabs | 설정 › 음성 · 성우에 **API 키(localStorage 전용)** · `내 목소리 목록 불러오기`(GET `/v1/voices`) → 복제 `Mars` 자동 선택 · 모델(`eleven_multilingual_v2` 기본 / `eleven_flash_v2_5` 등) · Voice ID · `ElevenLabs 테스트 듣기` · 실패 시 읽기 쉬운 한국어 안내 후 Gemini → 브라우저 음성으로 폴백 |
| 오픈북 | 페이지가 열릴 때 `../knowledge_base.json?t=…` 자동 fetch → 상단 배지 `오픈북 v2.6 · 교육 8회차 반영` · 매 요청 시스템 프롬프트에 **핵심 지침 전체 + 최신 교육 요약 + 교육 회차 목록 + 추가 지침** 주입(최대 약 9,000자) · On/Off 토글 · 추가 지침 직접 입력/`.md`·`.txt` 업로드 · `오픈북 내용 보기` 모달 |
| AI | Google AI Studio `gemini-3.6-flash` 기본, 실패 시 `3.8 → 3.5 → flash-latest → 3.1-flash-lite` 자동 대체 |
| 페르소나 | '니케' — 수우전산·잉크원 맥락, 결론→근거→다음 액션 3문장 보고 + 오픈북 지침서 |
| BUILD PLAN | 응답에 포함된 계획 JSON을 카드로 파싱해 패널에 단계별 표시(누르면 완료 표시·복사) |
| 빠른 실행 | 오늘 업무 브리핑 · 잉크원 홍보 문구 · A/S 응대 초안 · 사업 아이디어 (키 없이 맛보기 응답) |

## 설정 탭 3개

1. **기본 · 키** — Google AI Studio API 키, 모델, 응답 읽기 On/Off, 연결 테스트 (기존과 동일)
2. **음성 · 성우** — TTS 엔진 스위치, Gemini 성우 칩 8종 + 미리듣기, ElevenLabs 키·목록·Voice ID·모델·테스트, 브라우저 음성, 말 속도
3. **오픈북** — 연결 상태, 켜기/끄기, 내용 보기, 새로고침, 추가 지침(직접 입력 / `.md`·`.txt` 업로드 / 지우기)

## API 키 · 저장소

- 설정(⚙) → **Google AI Studio API 키**를 붙여넣고 저장. 키는 **그 브라우저의 localStorage에만** 저장되고 이 저장소·화면에는 들어가지 않습니다.
- 기존 앱 키가 같은 주소에 있으면 자동으로 찾아 **가져오기** 버튼을 보여 줍니다(`필드 스튜디오` `ink1fs_gemini_key_v1`, `마르스 비서실` `mars_secretary_mobile_gemini_v1`).
- localStorage 키 이름: `marshud_gemini_key_v1`(Gemini) · `marshud_elevenlabs_key_v1`(ElevenLabs, 별도) · `marshud_el_voices_v1`(불러온 목소리 목록 이름·ID) · `marshud_cfg_v1`(모델·엔진·성우·Voice ID·오픈북 토글·추가 지침) · `marshud_history_v1`(최근 대화 10턴).
- **ElevenLabs 키는 코드에 넣지 않고 화면에서만 입력**합니다. 키 값은 요청 헤더 `xi-api-key`로 ElevenLabs(`api.elevenlabs.io`)에만 가고, Gemini 키는 `generativelanguage.googleapis.com`에만 갑니다.
- 오픈북 시스템 프롬프트 예산(`OB_LIMITS`): 핵심 지침 5,200자 · 최신 교육 요약 1,400자 · 회차 목록 900자 · 추가 지침 2,800자(전체 약 10,500자 이내). 추가 지침 전문은 브라우저에 최대 20,000자 저장.
- **연결 테스트** 버튼은 키를 저장하지 않고 그 자리에서 1회 호출로 확인합니다(오픈북을 빼고 페르소나만 보내 토큰 절약).
- 음성 인식·마이크는 HTTPS(GitHub Pages)에서 동작합니다. `file://` 단독 파일은 음성 인식이 막힐 수 있어 자막에 안내가 뜹니다. 단독 파일은 `../knowledge_base.json` fetch가 막히면 빌드 때 넣은 내장 사본(`window.__MARS_KB_FALLBACK`)을 씁니다(배지에 `내장` 표시).

## 파일

| 파일 | 설명 |
|---|---|
| `index.html` | 화면 구조 (HUD 캔버스 · 자막 · 계획 · 상태 배지 · 설정 모달 3탭 · 오픈북 보기 모달) |
| `style.css` | 다크 사이버네틱 테마(`#050b14` · 시안 `#00e5ff` · 골드 `#ffc65c`), 데스크톱·모바일 반응형 |
| `app.js` | 캔버스 렌더러 · 상태 머신 · 음성 인식/TTS(3엔진) · ElevenLabs · 오픈북 · Gemini 호출 · 계획 파싱 · 설정 저장 |
| `build_jarvis_single.py` | 단독 HTML 빌드 → `downloads/마르스_자비스_HUD.html` (오픈북 내장 사본 포함) |
| `verify_jarvis_v2.py` | **v2 검증(102항목)** — 저장소 루트 서버, Gemini/ElevenLabs 가짜 응답 목, 오픈북 fetch, 데스크톱·모바일 캡처, 키 스캔 |
| `verify_jarvis_local.py` | 기존 로컬 검증(22항목, 콘솔 오류 0) |
| `shots_jarvis.py` | 대표 스크린샷 생성(데스크톱·모바일) |
| `verify_jarvis_live.py` | 배포본(GitHub Pages) 실측 |

## 검증

```bash
export LD_LIBRARY_PATH=/workspace/.chromelibs/lib:/workspace/.chromelibs/root/usr/lib/x86_64-linux-gnu
export PLAYWRIGHT_BROWSERS_PATH=/workspace/.pw-browsers
python3 verify_jarvis_v2.py          # v2 102항목 (권장)
python3 verify_jarvis_local.py       # 기존 22항목
python3 build_jarvis_single.py       # 단독 파일
python3 verify_jarvis_live.py        # 배포 후 실측
```

수정 후 이 폴더를 `main`에 푸시하면 1분 안팎으로 반영됩니다.
