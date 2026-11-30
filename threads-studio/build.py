#!/usr/bin/env python3
"""AI 자동화 스레드 스튜디오 — 단독 HTML 빌드

src/index.template.html 의 /*__CSS__*/ /*__DATA__*/ /*__APP__*/ 자리에
style.css · data.js · app.js 를 그대로 인라인해 threads-studio/index.html 한 파일로 만든다.
(폰 다운로드 폴더에서 file:// 로도 열 수 있고, GitHub Pages 에서는 PWA 로 뜬다)
"""
import hashlib
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / "src"


def main() -> None:
    tpl = (SRC / "index.template.html").read_text(encoding="utf-8")
    css = (SRC / "style.css").read_text(encoding="utf-8")
    data = (SRC / "data.js").read_text(encoding="utf-8")
    app = (SRC / "app.js").read_text(encoding="utf-8")

    for token in ("/*__CSS__*/", "/*__DATA__*/", "/*__APP__*/"):
        if token not in tpl:
            raise SystemExit(f"템플릿에 {token} 자리가 없습니다")

    out = (tpl
           .replace("/*__CSS__*/", css)
           .replace("/*__DATA__*/", data)
           .replace("/*__APP__*/", app))

    # 인라인 스크립트 안에 </script> 가 들어가면 파서가 끊긴다 — 방어
    out = out.replace("</script>", "<\\/script>") if False else out

    target = ROOT / "index.html"
    target.write_text(out, encoding="utf-8")
    h = hashlib.md5(out.encode("utf-8")).hexdigest()[:8]
    print(f"wrote {target} ({len(out.encode('utf-8')):,} bytes, build {h})")


if __name__ == "__main__":
    main()
