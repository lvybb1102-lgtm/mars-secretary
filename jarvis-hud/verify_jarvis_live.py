"""자비스 HUD 배포본(GitHub Pages) 실측 — 렌더·자산 200·프리셋·계획·모바일·오픈북 fetch·콘솔 오류 0.
   결과: downloads/2026-12-27_자비스HUD_v2_배포본_실측.png (배포본 대표 컷)
"""
import json
import os
import subprocess
import sys

REPO = os.environ.get("MARS_SECRETARY_REPO", "/workspace/jarvis-work")
OUT = "/workspace/downloads"
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/workspace/.pw-browsers")
from playwright.sync_api import sync_playwright  # noqa: E402

SHA = subprocess.check_output(["git", "-C", REPO, "rev-parse", "--short", "HEAD"]).decode().strip()
BASE = "https://lvybb1102-lgtm.github.io/mars-secretary/jarvis-hud/"
URL = BASE + "?v=" + SHA

results = {"sha": SHA, "url": BASE, "checks": [], "errors": [], "assets": {}}
ok = True


def check(name, cond, detail=""):
    global ok
    results["checks"].append({"name": name, "pass": bool(cond), "detail": str(detail)[:260]})
    if not cond:
        ok = False


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    c = b.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2,
                      locale="ko-KR", timezone_id="Asia/Seoul")
    pg = c.new_page()
    pg.on("console", lambda m: results["errors"].append("console:" + m.text[:200]) if m.type == "error" else None)
    pg.on("pageerror", lambda e: results["errors"].append("pageerror:" + str(e)[:200]))
    pg.on("response", lambda r: results["assets"].update({r.url.split("mars-secretary/")[-1][:50]: r.status})
          if "/mars-secretary/" in r.url and ("jarvis-hud/" in r.url or "knowledge_base.json" in r.url) else None)
    pg.goto(URL, wait_until="networkidle")
    pg.wait_for_timeout(1800)

    check("title", "자비스" in pg.title(), pg.title())
    check("hud booted", pg.evaluate("() => typeof window.__marsHud") == "object")
    check("state idle", pg.evaluate("() => document.body.dataset.state") == "idle")
    check("canvas painted", pg.evaluate(
        """() => { const c=document.querySelector('#hudCanvas'); const g=c.getContext('2d');
             const d=g.getImageData(0,0,c.width,c.height).data; let n=0;
             for (let i=3;i<d.length;i+=4*97) if (d[i]>8) n++; return n; }""") > 40)
    check("presets 4", pg.locator(".preset").count() == 4)

    # 오픈북(배포본에서 ../knowledge_base.json 실제 fetch)
    ob = pg.evaluate("() => window.__marsHud.openbook")
    check("openbook live fetch ok", ob.get("status") == "ok" and ob.get("source") == "저장소", ob)
    check("openbook version v2.6 · edu 8", ob.get("version") == "v2.6" and ob.get("edu") == 8, ob)
    badge = pg.inner_text("#obBadgeText")
    check("openbook badge", "오픈북 v2.6" in badge and "교육 8회차 반영" in badge, badge)
    check("tts badge default", "Gemini" in pg.inner_text("#ttsBadgeText"), pg.inner_text("#ttsBadgeText"))
    sp = pg.evaluate("() => window.__marsHud.buildSystem()")
    check("system prompt has openbook", "1. 핵심 지침" in sp and len(sp) < 12000, len(sp))

    # 설정 시트 3탭 · 성우 8칩
    pg.click("#ttsBadge")
    pg.wait_for_timeout(500)
    check("settings voice tab via badge", pg.is_visible("#ttsEngine"))
    check("gemini voice chips 8", pg.locator(".voice-chip").count() == 8)
    pg.wait_for_timeout(200)
    pg.evaluate("() => { const t=document.querySelector('#toast'); if (t) t.hidden = true; }")
    pg.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_배포본_설정_성우.png")
    pg.click("#tabOpenbook")
    pg.wait_for_timeout(300)
    check("openbook tab live status", "v2.6" in pg.inner_text("#obTabStatus"), pg.inner_text("#obTabStatus"))
    pg.click("#btnObView")
    pg.wait_for_timeout(400)
    check("openbook modal shows v2.6", "v2.6" in pg.inner_text("#obBody"))
    pg.click("#btnCloseOb2")
    pg.click("#btnCloseSettings2")
    pg.wait_for_timeout(200)

    # 맛보기 프리셋
    pg.evaluate("() => { const t=document.querySelector('#toast'); if (t) t.hidden = true; }")
    pg.locator(".preset").first.evaluate("el => el.click()")
    pg.wait_for_timeout(6200)
    pg.evaluate("() => { const t=document.querySelector('#toast'); if (t) t.hidden = true; }")
    check("plan 4 from live", pg.inner_text("#planCount").strip() == "4", pg.inner_text("#planCount"))
    check("answer rendered", len(pg.inner_text("#subText")) > 80)
    pg.screenshot(path=OUT + "/2026-12-27_자비스HUD_v2_배포본_실측.png")

    # 모바일 배포본
    m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True,
                      has_touch=True, locale="ko-KR", timezone_id="Asia/Seoul")
    mp = m.new_page()
    mp.on("console", lambda msg: results["errors"].append("mobile-console:" + msg.text[:200]) if msg.type == "error" else None)
    mp.on("pageerror", lambda e: results["errors"].append("mobile-pageerror:" + str(e)[:200]))
    mp.goto(URL, wait_until="networkidle")
    mp.wait_for_timeout(1500)
    check("mobile overflow 0", mp.evaluate("() => document.documentElement.scrollWidth") <= 392)
    check("mobile hud painted", mp.evaluate("() => typeof window.__marsHud") == "object")
    check("mobile openbook badge", "v2.6" in mp.inner_text("#obBadgeText"), mp.inner_text("#obBadgeText"))
    m.close()
    c.close()
    b.close()

results["assets_200"] = all(v == 200 for v in results["assets"].values()) if results["assets"] else False
check("assets http 200", results["assets_200"], results["assets"])
results["errors_dedup"] = sorted(set(results["errors"]))
check("console/page errors 0", len(results["errors_dedup"]) == 0, results["errors_dedup"][:3])
results["ok"] = ok
results["passed"] = sum(1 for c in results["checks"] if c["pass"])
results["total"] = len(results["checks"])
print(json.dumps(results, ensure_ascii=False, indent=1))
sys.exit(0 if ok else 1)
