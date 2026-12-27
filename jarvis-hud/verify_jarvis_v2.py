"""자비스 HUD v2 로컬 검증 — 성우 선택 · ElevenLabs 연동 · 오픈북(knowledge_base.json).

   실행:
     export LD_LIBRARY_PATH=/workspace/.chromelibs/lib:/workspace/.chromelibs/root/usr/lib/x86_64-linux-gnu
     export PLAYWRIGHT_BROWSERS_PATH=/workspace/.pw-browsers
     python3 verify_jarvis_v2.py

   · 저장소 루트(mars-secretary)를 로컬 서버로 띄워 /jarvis-hud/index.html 과 ../knowledge_base.json 을 함께 제공
   · Gemini TTS / ElevenLabs 요청은 가짜 응답으로 가로채 비용 0원으로 요청 헤더·본문까지 확인
   · 콘솔 오류 0건, 데스크톱(1280×800) · 모바일(390×844) 렌더링과 설정 시트 캡처
   · 키/토큰 문자열 스캔 0건
"""
import base64
import functools
import http.server
import io
import json
import os
import re
import socketserver
import sys
import threading
import wave

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
from playwright.sync_api import sync_playwright  # noqa: E402

HUD = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HUD)
OUT = "/workspace/downloads"
TMP = "/workspace/tmp_jarvis"
PORT = 8765
BASE = f"http://127.0.0.1:{PORT}/jarvis-hud/index.html"
SINGLE = OUT + "/마르스_자비스_HUD.html"

FAKE_GEMINI = "fake-gemini-key-for-test-0000"
FAKE_EL = "fake-elevenlabs-key-for-test-0000"
EXTRA_TEXT = "추가 지침: 답은 항상 존댓말로, 결론부터 세 문장 안에 말한다."
EXTRA_FILE_NAME = "자비스_추가지침_테스트.md"
EXTRA_FILE_TEXT = "# 테스트 추가 지침\n- 모든 답은 결론 → 근거 → 다음 액션 순서.\n- 숫자는 단위와 함께 말한다.\n"

RESULTS = {"checks": [], "errors": [], "info": {}}
_OK = True


def check(name, cond, detail=""):
    global _OK
    RESULTS["checks"].append({"name": name, "pass": bool(cond), "detail": str(detail)[:260]})
    if not cond:
        _OK = False
    return bool(cond)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), functools.partial(Quiet, directory=REPO))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def make_wav(seconds=0.12, rate=16000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(rate * seconds))
    return buf.getvalue()


WAV_BYTES = make_wav()


class Mocks:
    def __init__(self):
        self.el_mode = "ok"
        self.tts_calls = []
        self.el_calls = []
        self.kb_urls = []

    def route_gemini(self, route):
        req = route.request
        if "text-to-speech" in req.url or ":generateContent" in req.url and "tts" in req.url:
            body = json.loads(req.post_data or "{}")
            self.tts_calls.append(body)
            pcm = base64.b64encode(b"\x00\x00" * int(24000 * 0.12)).decode()
            route.fulfill(status=200, content_type="application/json", body=json.dumps({
                "candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;rate=24000", "data": pcm}}]}}]
            }))
        else:
            route.continue_()

    def route_el(self, route):
        req = route.request
        self.el_calls.append({
            "url": req.url, "method": req.method,
            "headers": {k.lower(): v for k, v in req.headers.items()},
            "body": req.post_data,
        })
        err401 = json.dumps({"detail": {"status": "invalid_api_key", "message": "Invalid API key"}})
        if "/v1/voices" in req.url and req.method == "GET":
            if self.el_mode == "401":
                route.fulfill(status=401, content_type="application/json", body=err401)
            else:
                route.fulfill(status=200, content_type="application/json", body=json.dumps({"voices": [
                    {"voice_id": "voiceMars0001", "name": "Mars", "category": "cloned"},
                    {"voice_id": "voiceRachel02", "name": "Rachel", "category": "premade"},
                ]}))
        elif "/v1/text-to-speech/" in req.url and req.method == "POST":
            if self.el_mode == "401":
                route.fulfill(status=401, content_type="application/json", body=err401)
            else:
                route.fulfill(status=200, content_type="audio/wav", body=WAV_BYTES)
        else:
            route.continue_()


def hide_toast(page):
    page.evaluate("() => { const t=document.querySelector('#toast'); if (t) t.hidden = true; }")


def desktop_suite(browser, mocks, httpd):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2,
                              locale="ko-KR", timezone_id="Asia/Seoul")
    page = ctx.new_page()
    page.on("console", lambda m: RESULTS["errors"].append("console:" + m.type + ":" + m.text[:200]) if m.type == "error" else None)
    page.on("pageerror", lambda e: RESULTS["errors"].append("pageerror:" + str(e)[:300]))
    page.on("request", lambda r: mocks.kb_urls.append(r.url) if "knowledge_base.json" in r.url else None)
    page.route("**generativelanguage.googleapis.com/**", mocks.route_gemini)
    page.route("https://api.elevenlabs.io/**", mocks.route_el)

    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(1200)

    # ── 기본 화면 (기존 동작 유지) ──
    check("title", "자비스" in page.title(), page.title())
    check("hud booted", page.evaluate("() => typeof window.__marsHud") == "object")
    check("initial state idle", page.evaluate("() => document.body.dataset.state") == "idle")
    check("key banner visible (no key)", page.is_visible("#keyBanner"))
    check("key meta OFF", page.inner_text("#metaKey").strip() == "OFF")
    check("presets 4", page.locator(".preset").count() == 4)
    check("plan empty", page.is_visible("#planEmpty"))
    painted = page.evaluate(
        """() => { const c = document.querySelector('#hudCanvas'); const g = c.getContext('2d');
            const d = g.getImageData(0,0,c.width,c.height).data; let n=0;
            for (let i=3;i<d.length;i+=4*97) if (d[i]>8) n++; return n; }""")
    check("canvas painted", painted > 50, painted)

    # ── 오픈북 자동 fetch ──
    kb_hit = [u for u in mocks.kb_urls if "t=" in u]
    check("knowledge_base fetch with ?t=", len(kb_hit) > 0, kb_hit[:1])
    ob = page.evaluate("() => window.__marsHud.openbook")
    RESULTS["info"]["openbook"] = ob
    check("openbook status ok (저장소)", ob["status"] == "ok" and ob["source"] == "저장소", ob)
    check("openbook version v2.6", ob["version"] == "v2.6", ob)
    check("openbook edu 8회차", ob["edu"] == 8 and ob["core"] == 2, ob)
    badge = page.inner_text("#obBadgeText")
    check("openbook badge text", "오픈북 v2.6" in badge and "교육 8회차 반영" in badge, badge)
    tts_badge = page.inner_text("#ttsBadgeText")
    check("tts badge default Gemini Orus", "Gemini" in tts_badge and "Orus" in tts_badge, tts_badge)

    sysprompt = page.evaluate("() => window.__marsHud.buildSystem()")
    RESULTS["info"]["system_prompt_chars"] = len(sysprompt)
    check("system prompt injects openbook core", "1. 핵심 지침" in sysprompt and "보고는 3단계" in sysprompt, len(sysprompt))
    check("system prompt injects latest edu summary", "최신 교육 요약" in sysprompt and "8회차" in sysprompt)
    check("system prompt injects edu index", "교육 회차 목록 (8회차)" in sysprompt)
    check("system prompt length bounded (< 12000)", len(sysprompt) < 12000, len(sysprompt))

    hide_toast(page)
    page.wait_for_timeout(200)
    page.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_데스크톱.png")

    # ── 맛보기 프리셋 (기존 흐름) ──
    page.locator(".preset").first.click()
    page.wait_for_timeout(2600)
    check("preset plan count 4", page.inner_text("#planCount").strip() == "4", page.inner_text("#planCount"))
    check("preset subtitle text", len(page.inner_text("#subText")) > 40)
    page.wait_for_timeout(1500)
    check("state back to idle after demo", page.evaluate("() => document.body.dataset.state") == "idle",
          page.evaluate("() => document.body.dataset.state"))
    hide_toast(page)
    page.wait_for_timeout(150)
    page.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_데모답변.png")

    # ── 설정: 기본 탭은 기존 그대로 ──
    page.click("#btnSettings")
    page.wait_for_timeout(400)
    check("settings open", page.is_visible("#settings"))
    check("settings default tab basic", page.is_visible("#apiKey") and not page.is_visible("#ttsEngine"))
    check("model select default auto", page.input_value("#modelSel") == "auto")
    check("3 settings tabs", page.locator(".set-tab").count() == 3)

    # ── 음성 · 성우 탭 ──
    page.fill("#apiKey", FAKE_GEMINI)  # 미리듣기용(저장은 하지 않음)
    page.click("#tabVoice")
    page.wait_for_timeout(300)
    check("voice tab visible", page.is_visible("#ttsEngine") and page.is_visible("#geminiVoices"))
    chips = page.locator(".voice-chip")
    check("gemini voice chips 8", chips.count() == 8, chips.count())
    order = page.evaluate("() => Array.from(document.querySelectorAll('.voice-chip')).map(b => b.dataset.voice)")
    check("gemini voice names official", order == ["Orus", "Charon", "Fenrir", "Puck", "Kore", "Aoede", "Zephyr", "Leda"], order)
    check("default voice Orus active", page.evaluate("() => document.querySelector('.voice-chip.active').dataset.voice") == "Orus")
    check("engine default gemini active", page.evaluate("() => document.querySelector('.seg-btn.active').dataset.engine") == "gemini")
    hide_toast(page)
    page.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_설정_성우.png")

    page.click(".voice-chip[data-voice=Kore]")
    page.wait_for_timeout(150)
    cfg_now = page.evaluate("() => window.__marsHud.cfg")
    check("voice chip click saves cfg.geminiVoice=Kore", cfg_now.get("geminiVoice") == "Kore", cfg_now.get("geminiVoice"))
    ls_cfg = json.loads(page.evaluate("() => localStorage.getItem('marshud_cfg_v1') || '{}'"))
    check("geminiVoice persisted to localStorage", ls_cfg.get("geminiVoice") == "Kore", ls_cfg.get("geminiVoice"))
    check("gemini voice now label Kore", "Kore" in page.inner_text("#geminiVoiceNow"), page.inner_text("#geminiVoiceNow"))

    # 미리듣기 (Gemini TTS 가짜 응답)
    page.click("#btnGeminiPreview")
    page.wait_for_timeout(900)
    tts_body = mocks.tts_calls[-1] if mocks.tts_calls else {}
    voice_sent = (((tts_body.get("generationConfig") or {}).get("speechConfig") or {}).get("voiceConfig") or {}).get("prebuiltVoiceConfig", {}).get("voiceName")
    check("gemini preview calls TTS with Kore", voice_sent == "Kore", voice_sent)
    t20 = page.inner_text("#geminiPreviewResult")
    cls20 = page.get_attribute("#geminiPreviewResult", "class") or ""
    check("gemini preview result ok", "Kore" in t20 and "ok" in cls20, t20 + " | " + cls20)

    # 엔진 스위치 3종 (그리고 목소리를 고르면 ElevenLabs로 자동 전환되는지 아래에서 확인)
    page.click(".seg-btn[data-engine=elevenlabs]")
    page.wait_for_timeout(150)
    check("engine switch elevenlabs", page.evaluate("() => window.__marsHud.cfg.ttsEngine") == "elevenlabs")
    check("eleven box active", page.evaluate("() => document.querySelector('#elevenBox').classList.contains('engine-active')"))
    check("tts badge shows ElevenLabs needs setup", "ElevenLabs" in page.inner_text("#ttsBadgeText"), page.inner_text("#ttsBadgeText"))
    page.click(".seg-btn[data-engine=browser]")
    page.wait_for_timeout(150)
    check("engine switch browser", page.evaluate("() => window.__marsHud.cfg.ttsEngine") == "browser" and "브라우저" in page.inner_text("#ttsBadgeText"), page.inner_text("#ttsBadgeText"))
    page.click(".seg-btn[data-engine=gemini]")
    page.wait_for_timeout(150)
    check("engine back to gemini", page.evaluate("() => window.__marsHud.cfg.ttsEngine") == "gemini" and "Gemini · Kore" in page.inner_text("#ttsBadgeText"), page.inner_text("#ttsBadgeText"))

    # ElevenLabs 키 + 목록 불러오기 → Mars 자동 선택 + 엔진 자동 전환
    page.fill("#elKey", FAKE_EL)
    page.click("#btnElVoices")
    page.wait_for_timeout(700)
    el_list_req = [c for c in mocks.el_calls if "/v1/voices" in c["url"] and c["method"] == "GET"]
    check("EL voices GET called", len(el_list_req) == 1, el_list_req[:1] and el_list_req[0]["url"])
    check("EL voices xi-api-key header", el_list_req and el_list_req[-1]["headers"].get("xi-api-key") == FAKE_EL)
    opts = page.evaluate("() => Array.from(document.querySelectorAll('#elVoiceSel option')).map(o => [o.value, o.textContent])")
    check("EL voices dropdown filled", len(opts) == 3 and any("Mars" in o[1] for o in opts), opts)
    check("Mars auto-selected", page.input_value("#elVoiceSel") == "voiceMars0001" and page.input_value("#elVoiceId") == "voiceMars0001")
    check("cfg.elVoiceId=voiceMars0001", page.evaluate("() => window.__marsHud.cfg.elVoiceId") == "voiceMars0001")
    check("picking Mars auto-switches engine to ElevenLabs", page.evaluate("() => window.__marsHud.cfg.ttsEngine") == "elevenlabs" and page.evaluate("() => document.querySelector('.seg-btn.active').dataset.engine") == "elevenlabs", page.evaluate("() => window.__marsHud.cfg.ttsEngine"))
    check("badge ElevenLabs · Mars after list load", "ElevenLabs · Mars" in page.inner_text("#ttsBadgeText"), page.inner_text("#ttsBadgeText"))
    check("EL key stored in localStorage only", page.evaluate("() => localStorage.getItem('marshud_elevenlabs_key_v1')") == FAKE_EL)
    check("EL list result ok", "ok" in (page.get_attribute("#elListResult", "class") or ""), page.inner_text("#elListResult"))

    # ElevenLabs 테스트 듣기 (가짜 200 응답)
    page.click("#btnElTest")
    page.wait_for_timeout(900)
    tts_req = [c for c in mocks.el_calls if "/v1/text-to-speech/" in c["url"] and c["method"] == "POST"]
    check("EL TTS POST called", len(tts_req) == 1, tts_req[:1] and tts_req[0]["url"])
    if tts_req:
        r = tts_req[-1]
        check("EL TTS url voice id", "/v1/text-to-speech/voiceMars0001" in r["url"], r["url"])
        check("EL TTS Accept audio/mpeg", r["headers"].get("accept") == "audio/mpeg", r["headers"].get("accept"))
        check("EL TTS xi-api-key", r["headers"].get("xi-api-key") == FAKE_EL)
        b = json.loads(r["body"] or "{}")
        check("EL TTS body model/text", b.get("model_id") == "eleven_multilingual_v2" and len(b.get("text", "")) > 5, b.get("model_id"))
    check("EL test result ok", "ok" in (page.get_attribute("#elTestResult", "class") or ""), page.inner_text("#elTestResult"))

    hide_toast(page)
    page.evaluate("() => document.querySelector('#settingsBody').scrollTop = 260")
    page.wait_for_timeout(200)
    page.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_설정_ElevenLabs.png")

    # 저장 전에 미리듣기용으로 넣어 둔 Gemini 키는 비운다(이 흐름은 ElevenLabs만 저장)
    page.evaluate("() => { document.querySelector('#apiKey').value = ''; }")
    page.click("#btnSave")
    page.wait_for_timeout(300)
    check("settings closed after save", not page.is_visible("#settings"))
    cfg_saved = page.evaluate("() => window.__marsHud.cfg")
    check("saved cfg elevenlabs", cfg_saved.get("ttsEngine") == "elevenlabs" and cfg_saved.get("elVoiceId") == "voiceMars0001", cfg_saved.get("ttsEngine"))
    check("badge ElevenLabs · Mars", "ElevenLabs · Mars" in page.inner_text("#ttsBadgeText"), page.inner_text("#ttsBadgeText"))
    check("gemini key not saved", not page.evaluate("() => window.__marsHud.apiKeyPresent()"))

    # ── 대화할 때 ElevenLabs 목소리로 읽는지 (가짜 200 응답) ──
    before_tts = len([c for c in mocks.el_calls if "/v1/text-to-speech/" in c["url"]])
    page.locator(".preset").nth(1).click()
    page.wait_for_timeout(3200)
    after_tts = len([c for c in mocks.el_calls if "/v1/text-to-speech/" in c["url"]])
    check("speak() uses ElevenLabs voice", after_tts == before_tts + 1, (before_tts, after_tts))
    check("state idle after ElevenLabs speech", page.evaluate("() => document.body.dataset.state") == "idle",
          page.evaluate("() => document.body.dataset.state"))
    hide_toast(page)

    # ── 오픈북 설정 탭 ──
    page.click("#btnSettings")
    page.wait_for_timeout(300)
    page.click("#tabOpenbook")
    page.wait_for_timeout(300)
    check("openbook tab visible", page.is_visible("#obToggle") and page.is_visible("#obExtra"))
    tab_status = page.inner_text("#obTabStatus")
    check("openbook tab status v2.6 · 교육 8회차", "v2.6" in tab_status and "8회차" in tab_status, tab_status)
    inject_before = page.inner_text("#obInjectInfo")
    check("inject info shows chars", "지금 요청에 들어가는 양" in inject_before and "자" in inject_before, inject_before)

    # 추가 지침 직접 입력
    page.fill("#obExtra", EXTRA_TEXT)
    page.wait_for_timeout(800)
    check("extra guide saved to cfg", page.evaluate("() => window.__marsHud.cfg.obExtra") == EXTRA_TEXT)
    check("extra guide info text", "저장됨" in page.inner_text("#obExtraInfo") and "자" in page.inner_text("#obExtraInfo"), page.inner_text("#obExtraInfo"))
    sp2 = page.evaluate("() => window.__marsHud.buildSystem()")
    check("system prompt injects extra guide", "[4. 마르스 님 추가 지침" in sp2 and EXTRA_TEXT in sp2)
    check("system prompt still bounded (< 12000)", len(sp2) < 12000, len(sp2))
    hide_toast(page)
    page.wait_for_timeout(150)
    page.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_설정_오픈북.png")

    # On/Off 토글
    page.uncheck("#obToggle")
    page.wait_for_timeout(250)
    check("openbook off badge", "꺼짐" in page.inner_text("#obBadgeText"), page.inner_text("#obBadgeText"))
    sp_off = page.evaluate("() => window.__marsHud.buildSystem()")
    check("openbook off excludes core but keeps extra", "1. 핵심 지침" not in sp_off and EXTRA_TEXT in sp_off, len(sp_off))
    page.check("#obToggle")
    page.wait_for_timeout(250)
    check("openbook on badge restored", "교육 8회차 반영" in page.inner_text("#obBadgeText"), page.inner_text("#obBadgeText"))
    check("openbook on includes core again", "1. 핵심 지침" in page.evaluate("() => window.__marsHud.buildSystem()"))

    # .md 파일 업로드
    up_path = os.path.join(TMP, EXTRA_FILE_NAME)
    os.makedirs(TMP, exist_ok=True)
    with open(up_path, "w", encoding="utf-8") as f:
        f.write(EXTRA_FILE_TEXT)
    page.set_input_files("#obFile", up_path)
    page.wait_for_timeout(700)
    check("md upload fills extra guide", page.evaluate("() => window.__marsHud.cfg.obExtra") == EXTRA_FILE_TEXT.strip() or page.evaluate("() => window.__marsHud.cfg.obExtra").startswith("# 테스트 추가 지침"))
    check("md upload name shown", EXTRA_FILE_NAME in page.inner_text("#obExtraInfo"), page.inner_text("#obExtraInfo"))

    # 오픈북 내용 보기 모달
    page.click("#btnObView")
    page.wait_for_timeout(400)
    check("openbook modal visible", page.is_visible("#obModal"))
    ob_body = page.inner_text("#obBody")
    check("openbook modal shows version/core/stats", "v2.6" in ob_body and "핵심 지침 2건" in ob_body and "교육 8회차" in ob_body, ob_body[:120])
    check("openbook modal shows extra guide (uploaded)", "테스트 추가 지침" in ob_body)
    check("openbook modal footer shows injection size", "자 주입" in page.inner_text("#obFootInfo"), page.inner_text("#obFootInfo"))
    hide_toast(page)
    page.wait_for_timeout(150)
    page.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_오픈북_보기.png")
    page.click("#btnCloseOb2")
    page.wait_for_timeout(200)
    check("openbook modal closes", not page.is_visible("#obModal"))
    page.click("#btnCloseSettings2")
    page.wait_for_timeout(200)

    # 상단 배지 → 오픈북 모달
    page.click("#obBadge")
    page.wait_for_timeout(300)
    check("ob badge opens modal", page.is_visible("#obModal"))
    page.click("#btnCloseOb")
    page.wait_for_timeout(150)

    # TTS 배지 → 설정 음성 탭
    page.click("#ttsBadge")
    page.wait_for_timeout(300)
    check("tts badge opens voice tab", page.is_visible("#ttsEngine"))
    page.click("#btnCloseSettings2")

    # 설정 다시 열면 값 유지 + 오픈북 탭 상태
    page.click("#btnSettings")
    page.wait_for_timeout(250)
    page.click("#tabVoice")
    page.wait_for_timeout(200)
    check("kore persisted after reopen", page.evaluate("() => document.querySelector('.voice-chip.active').dataset.voice") == "Kore")
    check("elVoice selection persisted", page.input_value("#elVoiceSel") == "voiceMars0001", page.input_value("#elVoiceSel"))
    page.click("#btnCloseSettings2")

    ctx.close()


def error_suite(browser, mocks):
    """키 오류·폴백 경로 — 의도적으로 401 을 받으므로 이 컨텍스트의 콘솔 '리소스 실패' 로그는 따로 센다"""
    c = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2,
                            locale="ko-KR", timezone_id="Asia/Seoul")
    init_cfg = json.dumps({"ttsEngine": "elevenlabs", "elVoiceId": "voiceMars0001", "elVoiceName": "Mars",
                           "geminiVoice": "Orus", "elModel": "eleven_multilingual_v2", "obOn": True})
    c.add_init_script(
        "try{localStorage.setItem('marshud_cfg_v1', %s);" % json.dumps(init_cfg) +
        "localStorage.setItem('marshud_elevenlabs_key_v1', %s);}catch(e){}" % json.dumps(FAKE_EL)
    )
    page = c.new_page()
    page_errors = []
    net_logs = []
    page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))
    page.on("console", lambda m: net_logs.append(m.text[:160]) if m.type == "error" else None)
    page.route("https://api.elevenlabs.io/**", mocks.route_el)
    mocks.el_mode = "401"

    page.goto(BASE, wait_until="networkidle")
    page.wait_for_timeout(1200)

    # ElevenLabs 401 + Gemini 키 없음 → 안내 토스트 + 브라우저 음성으로 폴백
    page.locator(".preset").nth(1).click()
    page.wait_for_timeout(2300)
    toast_txt = page.inner_text("#toast") if page.is_visible("#toast") else ""
    check("EL fail fallback toast shown", "ElevenLabs 실패" in toast_txt and "대신 읽습니다" in toast_txt, toast_txt)
    page.wait_for_timeout(1600)
    st = page.evaluate("() => document.body.dataset.state")
    check("fallback leaves state idle", st == "idle", st)
    check("fallback made no Gemini call", page.evaluate("() => !window.__marsHud.apiKeyPresent()"))
    hide_toast(page)

    # 설정에서 401 안내 문구
    page.click("#btnSettings")
    page.wait_for_timeout(300)
    page.click("#tabVoice")
    page.wait_for_timeout(300)
    page.evaluate("() => document.querySelector('#settingsBody').scrollTop = 330")
    page.click("#btnElTest")
    page.wait_for_timeout(800)
    t_err = page.inner_text("#elTestResult")
    check("EL 401 friendly Korean message", "키가 올바르지 않습니다" in t_err and "err" in (page.get_attribute("#elTestResult", "class") or ""), t_err)
    hide_toast(page)
    page.wait_for_timeout(120)
    page.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_ElevenLabs_오류.png")

    RESULTS["info"]["error_ctx_net_logs"] = len(net_logs)
    check("error path: no JS pageerror", len(page_errors) == 0, page_errors[:3])
    c.close()


def mobile_suite(browser):
    m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True,
                            has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
    mp = m.new_page()
    mp.on("console", lambda msg: RESULTS["errors"].append("mobile-console:" + msg.type + ":" + msg.text[:200]) if msg.type == "error" else None)
    mp.on("pageerror", lambda e: RESULTS["errors"].append("mobile-pageerror:" + str(e)[:300]))
    mp.goto(BASE, wait_until="networkidle")
    mp.wait_for_timeout(1400)
    mw = mp.evaluate("() => [document.documentElement.scrollWidth, window.innerWidth]")
    check("mobile no horizontal overflow", mw[0] <= mw[1] + 2, mw)
    check("mobile mic visible", mp.is_visible("#btnMic"))
    check("mobile badges visible", mp.is_visible("#obBadge") and mp.is_visible("#ttsBadge"))
    box = mp.evaluate("() => { const r=document.querySelector('#ttsBadge').getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.bottom)]; }")
    check("mobile badges inside viewport", box[0] >= 0 and box[1] <= 390, box)
    badge_m = mp.inner_text("#obBadgeText")
    check("mobile openbook badge loaded", "v2.6" in badge_m and "8회차" in badge_m, badge_m)
    hide_toast(mp)
    mp.wait_for_timeout(150)
    mp.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_모바일.png")

    mp.click("#ttsBadge")
    mp.wait_for_timeout(600)
    check("mobile settings voice tab open", mp.is_visible("#ttsEngine"))
    mbox = mp.evaluate("() => { const c=document.querySelector('#settings .modal-card').getBoundingClientRect(); return [Math.round(c.left), Math.round(c.right), Math.round(c.width)]; }")
    check("mobile modal fits viewport", mbox[0] >= 0 and mbox[1] <= 390, mbox)
    hide_toast(mp)
    mp.wait_for_timeout(150)
    mp.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_모바일_설정_성우.png")

    mp.evaluate("() => document.querySelector('#settingsBody').scrollTop = 560")
    mp.wait_for_timeout(200)
    mp.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_모바일_설정_ElevenLabs.png")

    mp.click("#tabOpenbook")
    mp.wait_for_timeout(300)
    hide_toast(mp)
    mp.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_모바일_설정_오픈북.png")
    mp.click("#btnCloseSettings2")
    mp.wait_for_timeout(200)

    mp.locator(".preset").first.evaluate("el => el.click()")
    mp.wait_for_timeout(2600)
    check("mobile demo plan 4", mp.inner_text("#planCount").strip() == "4", mp.inner_text("#planCount"))
    m.close()


def single_file_suite(browser):
    if not os.path.exists(SINGLE):
        check("single file exists", False, SINGLE)
        return
    c = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
    pg = c.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto("file://" + SINGLE, wait_until="load")
    pg.wait_for_timeout(1400)
    ob = pg.evaluate("() => window.__marsHud && window.__marsHud.openbook")
    RESULTS["info"]["single_openbook"] = ob
    check("single html no pageerror", len(errs) == 0, errs)
    check("single html uses embedded kb fallback", ob and ob.get("status") == "ok" and ob.get("source") == "내장 사본", ob)
    check("single html badge shows 내장", "내장" in pg.inner_text("#obBadgeText"), pg.inner_text("#obBadgeText"))
    c.close()


def security_scan():
    """저장소 전체에서 실제 키·토큰처럼 생긴 문자열 0건인지 확인"""
    patterns = [
        r"AIza[0-9A-Za-z_\-]{20,}",
        r"sk_[A-Za-z0-9]{20,}",
        r"gsk_[A-Za-z0-9]{20,}",
        r"ghp_[A-Za-z0-9]{20,}",
        r"github_pat_[A-Za-z0-9_]{20,}",
        r"AKIA[0-9A-Z]{16}",
        r"AQ\.[A-Za-z0-9_\-]{20,}",
        r"-----BEGIN [A-Z ]*PRIVATE KEY",
    ]
    exts = (".js", ".html", ".css", ".json", ".py", ".md", ".txt", ".webmanifest", ".xml")
    hits = []
    for root, dirs, files in os.walk(REPO):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
        for fn in files:
            if not fn.endswith(exts):
                continue
            p = os.path.join(root, fn)
            try:
                txt = open(p, encoding="utf-8", errors="ignore").read()
            except Exception:
                continue
            for pat in patterns:
                for m in re.finditer(pat, txt):
                    hits.append({"file": os.path.relpath(p, REPO), "match": m.group(0)[:24] + "…"})
    RESULTS["info"]["security_hits"] = hits
    check("security scan: key/token strings 0", len(hits) == 0, hits[:3])

    # 하드코딩된 ElevenLabs 키 헤더 리터럴도 0건 (변수만 사용)
    hud_files = ["index.html", "app.js", "style.css", "build_jarvis_single.py", "verify_jarvis_v2.py"]
    hard = []
    for fn in hud_files:
        txt = open(os.path.join(HUD, fn), encoding="utf-8").read()
        for m in re.finditer(r"xi-api-key['\"]\s*:\s*['\"][^'\"]{8,}['\"]", txt):
            hard.append((fn, m.group(0)[:30]))
    check("no hardcoded xi-api-key literal", len(hard) == 0, hard)


def main():
    httpd = serve()
    mocks = Mocks()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox"])
            desktop_suite(browser, mocks, httpd)
            error_suite(browser, Mocks())
            mobile_suite(browser)
            single_file_suite(browser)
            browser.close()
    except Exception as e:
        check("suite completed without exception", False, repr(e)[:400])
    finally:
        httpd.shutdown()

    RESULTS["errors_dedup"] = sorted(set(RESULTS["errors"]))
    check("console/page errors 0", len(RESULTS["errors_dedup"]) == 0, RESULTS["errors_dedup"][:5])
    security_scan()

    RESULTS["ok"] = _OK
    RESULTS["passed"] = sum(1 for c in RESULTS["checks"] if c["pass"])
    RESULTS["total"] = len(RESULTS["checks"])
    os.makedirs(TMP, exist_ok=True)
    with open(TMP + "/verify_v2_result.json", "w", encoding="utf-8") as f:
        json.dump(RESULTS, f, ensure_ascii=False, indent=1)

    failed = [c for c in RESULTS["checks"] if not c["pass"]]
    print(f"PASS {RESULTS['passed']}/{RESULTS['total']}  ok={_OK}")
    for c in failed:
        print("  FAIL:", c["name"], "|", c["detail"])
    print("console errors:", RESULTS["errors_dedup"][:5])
    print("info:", json.dumps(RESULTS["info"], ensure_ascii=False)[:600])
    return 0 if _OK else 1


if __name__ == "__main__":
    sys.exit(main())
