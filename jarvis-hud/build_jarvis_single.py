"""자비스 HUD 단독 HTML 빌드 — index.html + style.css + app.js 를 한 파일로 인라인.
   결과: /workspace/downloads/마르스_자비스_HUD.html (PC·폰에서 파일만 열어도 동작)

   · ../knowledge_base.json 이 있으면 단독 파일 안에 '내장 사본'(window.__MARS_KB_FALLBACK)으로 같이 넣는다.
     배포본은 항상 ../knowledge_base.json 을 새로 fetch 하고, 로컬 파일(file://)처럼 fetch 가 막힐 때만 이 사본을 쓴다.
   · API 키·개인정보는 넣지 않는다(공개 지침서 knowledge_base.json 은 public_safe=true).
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path("/workspace/downloads/마르스_자비스_HUD.html")
KB = ROOT.parent / "knowledge_base.json"

html = (ROOT / "index.html").read_text(encoding="utf-8")
css = (ROOT / "style.css").read_text(encoding="utf-8")
js = (ROOT / "app.js").read_text(encoding="utf-8")

if "</script" in js:
    sys.exit("app.js 안에 </script 문자열이 있어 인라인할 수 없습니다.")

style_tag = '<style>\n/* style.css 인라인 */\n' + css + '\n</style>'

kb_note = "<!-- 내장 오픈북 사본 없음 -->"
if KB.exists():
    kb = json.loads(KB.read_text(encoding="utf-8"))
    kb_json = json.dumps(kb, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
    kb_note = ('<script>\n/* 오픈북 내장 사본 — 로컬 파일 등 fetch 불가 시에만 사용 */\n'
               'window.__MARS_KB_FALLBACK = ' + kb_json + ';\n</script>')
    print("embedded kb:", kb.get("version"), kb.get("updated_at"), len(kb.get("sessions", [])), "sessions")

script_tag = kb_note + '\n<script>\n/* app.js 인라인 */\n' + js + '\n</script>'

html = re.sub(r'<link rel="stylesheet" href="style\.css(?:\?[^"]*)?"\s*/?>', lambda _: style_tag, html)
html = re.sub(r'<script src="app\.js(?:\?[^"]*)?"></script>', lambda _: script_tag, html)

banner = "<!-- 마르스 자비스 HUD — 단독 실행 파일 (style.css · app.js · 오픈북 사본 인라인) -->\n"
html = banner + html

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(html, encoding="utf-8")

leftover = [m for m in re.findall(r'(?:src|href)="([^"]+)"', html) if not m.startswith(("data:", "#", "https://generativelanguage"))]
print("saved:", OUT, OUT.stat().st_size, "bytes")
print("external refs:", leftover)
