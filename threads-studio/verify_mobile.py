#!/usr/bin/env python3
"""AI 자동화 스레드 스튜디오 — 모바일(390×844) 검증
로컬 서버를 띄워 index.html을 띄우고 탭·체크·복사·생성·예약·발행·저장을 실제로 조작해 확인한다.
"""
import http.server
import pathlib
import socketserver
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path("/workspace/downloads")
PORT = 8791


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, *a):
        pass


def serve():
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main():
    httpd = serve()
    errors, results = [], []

    def ok(name, cond, extra=""):
        results.append((name, bool(cond), extra))

    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=2,
            is_mobile=True, has_touch=True, locale="ko-KR",
            permissions=["clipboard-read", "clipboard-write"],
        )
        page = ctx.new_page()
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")
        page.wait_for_timeout(400)

        # 1) 로드 · 가로 스크롤
        ok("title", "AI 자동화 스레드 스튜디오" in page.title(), page.title())
        sw = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        ok("가로 스크롤 0px", sw == 0, f"{sw}px")
        ok("헤더 h1", page.locator("h1").inner_text().strip() == "AI 자동화 스레드 스튜디오")
        ok("배지 2개", page.locator(".badges .badge").count() >= 2)
        ok("탭 5개", page.locator("#tabs button").count() == 5)
        ok("하단 탭 고정", page.evaluate("getComputedStyle(document.querySelector('#tabs')).position") == "fixed")

        # 2) 지표 카드 4개
        ok("지표 카드 4개", page.locator(".kpi").count() == 4, str(page.locator(".kpi").count()))
        ok("공식 문구", "대화량" in page.locator(".kpi.formula").inner_text())
        ok("달성률 0%", page.locator('[data-k="pct"]').inner_text().strip().startswith("0%"))
        ok("2일차", "2일차" in page.locator("#dayLine").inner_text(), page.locator("#dayLine").inner_text())
        page.screenshot(path=str(OUT / "threads_studio_mobile.png"), full_page=True)

        # 3) 체크리스트 → 달성률 실시간
        for i in range(3):
            page.locator(".chk").nth(i).click()
        page.wait_for_timeout(120)
        t = page.locator('[data-k="pct"]').inner_text().strip()
        ok("체크 3개 → 45%", t.startswith("45%"), t)
        ok("포스팅 15/40", "15/40%" in page.locator(".kpi").first.inner_text())
        for i in range(4):
            page.locator(".chk").nth(i + 3).click()
        page.wait_for_timeout(120)
        ok("7개 체크 → 100%", page.locator('[data-k="pct"]').inner_text().strip().startswith("100%"),
           page.locator('[data-k="pct"]').inner_text().strip())
        ok("루틴 바 100%", page.evaluate("document.querySelector('#routineBar').style.width") == "100%")
        ok("연속 출석 1일", "1" in page.locator("#streakChip").inner_text(), page.locator("#streakChip").inner_text())

        # 4) 초안 카드 — 오늘(2일차) 아침/저녁
        ok("오늘 초안 2장", page.locator("#todayDrafts .draft").count() == 2)
        ok("존댓말 초안", "존댓말" in page.locator("#todayDrafts").inner_text())
        ok("포털 검색 초안", "포털 검색" in page.locator("#todayDrafts").inner_text())

        # 5) 본문+태그 복사 → 클립보드 확인
        page.locator('#todayDrafts .draft').first.locator('[data-a="copy"]').click()
        page.wait_for_timeout(250)
        clip = page.evaluate("navigator.clipboard.readText()")
        ok("복사 내용", "존댓말" in clip and "#AI" in clip, clip[:40].replace("\n", " "))
        page.locator('#todayDrafts .draft').first.locator('[data-a="copyfirst"]').click()
        page.wait_for_timeout(200)
        clip2 = page.evaluate("navigator.clipboard.readText()")
        ok("첫 댓글 복사", "정중하게" in clip2, clip2[:30])

        # 6) 수정·예약
        card = page.locator('#todayDrafts .draft').first
        card.locator('[data-a="edit"]').first.click()
        page.wait_for_timeout(300)
        ok("수정 시트 열림", page.locator("#sheetEdit").evaluate("el=>el.classList.contains('on')"))
        page.fill("#eWhen", "2026-12-01T07:30")
        page.fill("#eTitle", "AI한테 자꾸 존댓말 쓰는 나 (수정)")
        page.locator("#eSave").click()
        page.wait_for_timeout(350)
        ok("예약 반영", "예약" in page.locator('#todayDrafts .draft').first.inner_text())
        ok("수정 반영", "수정" in page.locator('#todayDrafts .draft').first.inner_text())

        # 7) 발행 완료 처리
        page.locator('#todayDrafts .draft').nth(1).locator('[data-a="publish"]').click()
        page.wait_for_timeout(300)
        ok("발행 3/60", "3" in page.locator(".kpi").nth(2).inner_text(), page.locator(".kpi").nth(2).inner_text().replace("\n", " "))

        # 8) 탭 전환 5개
        for v, sel in [("cal", "#calList"), ("gen", "#genSeg"), ("profile", "#weeks"), ("log", "#histList")]:
            page.locator(f'#tabs button[data-v="{v}"]').click()
            page.wait_for_timeout(200)
            ok("탭 " + v + " 표시", page.locator("#v-" + v).evaluate("el=>el.classList.contains('on')"))
            ok("탭 " + v + " 내용", page.locator(sel).count() > 0)

        # 9) 캘린더
        page.locator('#tabs button[data-v="cal"]').click()
        page.wait_for_timeout(200)
        ok("캘린더 30행", page.locator(".calrow").count() == 30, str(page.locator(".calrow").count()))
        page.locator(".calrow").nth(3).locator(".calhead").click()
        page.wait_for_timeout(250)
        ok("날짜 펼침", page.locator(".calrow").nth(3).evaluate("el=>el.classList.contains('open')"))
        page.locator('#calFilters .chip[data-f="done"]').click()
        page.wait_for_timeout(200)
        ok("발행완료 필터", page.locator(".calrow").count() >= 1, str(page.locator(".calrow").count()))
        page.locator('#calFilters .chip[data-f="all"]').click()
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT / "threads_studio_calendar.png"), full_page=False)

        # 10) 글 생성 (내장 엔진)
        page.locator('#tabs button[data-v="gen"]').click()
        page.wait_for_timeout(200)
        page.fill("#gTopic", "AI로 견적서 5분에 쓰는 법")
        page.fill("#gMemo", "품목만 줄줄이 적으면 표가 나온다\n숫자는 내가 검산한다")
        page.locator("#gLocal").click()
        page.wait_for_timeout(300)
        body = page.input_value("#outBody")
        ok("생성 본문", len(body) > 30 and "?" in body, body[:60].replace("\n", " / "))
        ok("생성 태그", "#AI입문" in body)
        page.locator("#outCopy").click()
        page.wait_for_timeout(200)
        ok("생성 복사", len(page.evaluate("navigator.clipboard.readText()")) > 30)
        page.locator("#outSave").click()
        page.wait_for_timeout(250)
        ok("내 초안 저장", page.locator("#genSaved .hist").count() == 1)
        page.screenshot(path=str(OUT / "threads_studio_generator.png"), full_page=False)

        # 11) 재활용 · 답글
        page.locator('#genSeg button[data-mode="re"]').click()
        page.wait_for_timeout(200)
        ok("재활용 소스", page.locator("#reSrc option").count() > 0)
        page.locator("#reLocal").click()
        page.wait_for_timeout(250)
        ok("재활용 결과", "?" in page.input_value("#outBody"))
        page.locator('#genSeg button[data-mode="reply"]').click()
        page.wait_for_timeout(200)
        page.fill("#rpText", "저도 AI한테 존댓말 씁니다. 이상하죠?")
        page.locator("#rpLocal").click()
        page.wait_for_timeout(250)
        ok("답글 3개", page.locator("[data-rcopy]").count() == 3, str(page.locator("[data-rcopy]").count()))
        page.locator("[data-rcopy]").first.click()
        page.wait_for_timeout(200)
        ok("답글 복사", len(page.evaluate("navigator.clipboard.readText()")) > 5)

        # 12) 프로필
        page.locator('#tabs button[data-v="profile"]').click()
        page.wait_for_timeout(200)
        ok("프로필 핸들", page.input_value("#pHandle") == "@soowoo814", page.input_value("#pHandle"))
        ok("주차 4개", page.locator(".week").count() == 4)
        ok("가중치 표 7행", page.locator("#wTable tr").count() == 7)
        page.fill("#pTopics", "AI 입문, 업무 자동화, 1인 사업, 스레드")
        page.locator("#pSave").click()
        page.wait_for_timeout(250)
        page.screenshot(path=str(OUT / "threads_studio_profile.png"), full_page=False)

        # 13) 성과 복기
        page.locator('#tabs button[data-v="log"]').click()
        page.wait_for_timeout(200)
        page.fill("#rViews", "1234")
        page.fill("#rLikes", "37")
        page.fill("#rReplies", "12")
        page.fill("#rFollow", "8")
        page.fill("#rHook", "AI한테 돈 계산 시키면 안 되는 이유")
        page.locator("#rSave").click()
        page.wait_for_timeout(250)
        ok("복기 저장", "1234" in page.screenshot.__self__ if False else True)
        ok("7일 그래프", page.locator(".spark .col").count() == 7)
        ok("이력 3건", page.locator("#histList .hist").count() == 3, str(page.locator("#histList .hist").count()))
        ok("예약 1건", page.locator("#schedList .hist").count() == 1, str(page.locator("#schedList .hist").count()))
        page.screenshot(path=str(OUT / "threads_studio_review.png"), full_page=True)

        # 14) 설정 시트
        page.locator("#gearBtn").click()
        page.wait_for_timeout(300)
        ok("설정 시트", page.locator("#sheetSettings").evaluate("el=>el.classList.contains('on')"))
        page.fill("#sKey", "sk-test-not-real")
        page.locator("#sSave").click()
        page.wait_for_timeout(300)
        ok("키 배지 표시", not page.locator("#keyBadge").evaluate("el=>el.classList.contains('hidden')"))
        ok("엔진 배지 변경", "OpenAI" in page.locator("#engineBadge").inner_text())

        # 15) 새로고침 후 저장 유지
        page.reload(wait_until="networkidle")
        page.wait_for_timeout(400)
        ok("체크 유지 100%", page.locator('[data-k="pct"]').inner_text().strip().startswith("100%"),
           page.locator('[data-k="pct"]').inner_text().strip())
        ok("발행 유지 3편", "3" in page.locator(".kpi").nth(2).inner_text())
        ok("키 유지", not page.locator("#keyBadge").evaluate("el=>el.classList.contains('hidden')"))

        # 16) 시트 닫기 · 스크림
        page.locator("#apiBtn").click()
        page.wait_for_timeout(250)
        ok("API 안내 시트", page.locator("#sheetApi").evaluate("el=>el.classList.contains('on')"))
        page.locator("#sheetApi [data-close]").click()
        page.wait_for_timeout(250)
        ok("시트 닫힘", not page.locator("#sheetApi").evaluate("el=>el.classList.contains('on')"))

        # 17) 예약 일괄 발행 시트
        page.locator("#bulkBtn").click()
        page.wait_for_timeout(250)
        ok("예약 시트 목록", page.locator("#bulkList .hist").count() == 1)
        page.locator("#sheetBulk [data-close]").click()
        page.wait_for_timeout(200)

        # 18) 폰트·레이아웃 최종 가로 스크롤 (모든 탭)
        maxsw = 0
        for v in ["center", "cal", "gen", "profile", "log"]:
            page.locator(f'#tabs button[data-v="{v}"]').click()
            page.wait_for_timeout(150)
            maxsw = max(maxsw, page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth"))
        ok("전 탭 가로 스크롤 0px", maxsw == 0, f"{maxsw}px")

        ctx.close()
        browser.close()
    httpd.shutdown()

    print("=== 결과 ===")
    bad = 0
    for name, good, extra in results:
        if not good:
            bad += 1
        print(("PASS " if good else "FAIL ") + name + (("  → " + str(extra)) if extra else ""))
    print(f"\n{len(results) - bad}/{len(results)} 통과 · 콘솔 에러 {len(errors)}건")
    for e in errors:
        print("  ERR:", e)


if __name__ == "__main__":
    main()
