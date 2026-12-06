---
name: 마르스 비서실 디자인 기준서 (Claude × Notion)
version: v7 (2026-12-06)
sources:
  - https://github.com/VoltAgent/awesome-design-md/blob/main/design-md/claude/DESIGN.md
  - https://github.com/VoltAgent/awesome-design-md/blob/main/design-md/notion/DESIGN.md
base_font: Noto Serif KR (display) + 시스템 산세리프 (body)
---

# 마르스 비서실 디자인 기준서

이 문서는 **마르스 비서실**(`index.html`)과 그 안의 화면을 고칠 때 따르는 기준서입니다.
VoltAgent `awesome-design-md`의 **Claude**(따뜻한 크림 캔버스 · 테라코타 포인트 · 세리프 제목)와
**Notion**(정갈한 흰 카드 · 1px 헤어라인 · 단단한 타이포그래피)의 원칙을 합쳐, 폰에서 쓰는
한국어 비서실 앱에 맞게 옮긴 결과입니다.

> 한 줄 요약 — **크림 종이 위에, 테라코타 한 점, 그 위에 정갈한 흰 카드.**

---

## 1. 정체성 (무엇을 가져왔나)

| 가져온 원칙 | Claude | Notion | 이 앱에서의 모습 |
|---|---|---|---|
| 캔버스 | 따뜻한 크림 `#faf9f5` (순백 금지) | 흰 카드 + `#f6f5f4` 바탕 | 바탕은 크림, 카드만 살짝 흰 톤 |
| 포인트 색 | 테라코타/코랄 `#cc785c` | 퍼플 대신 **먹색 버튼** | 코랄은 *행동*(보내기·저장)에만, 선택 상태는 차콜 |
| 제목 | 세리프 400, 자간 좁게 | 600 산세리프, 자간 좁게 | 브랜드·화면 제목은 **노토 세리프 500**, 자간 -0.3px |
| 카드 | 그림자 대신 색면 | 1px 헤어라인 + 12px 라운드 | 카드 = 흰 면 + 헤어라인 + 12px, 그림자는 거의 없음 |
| 여백 | 큼직한 내부 여백 | 16~24px 규칙 | 카드 안 12~16px, 섹션 사이 16~24px |

**금지**: 순백 캔버스, 차가운 회청색, 보라/형광 포인트, 세리프 제목의 굵은 700, 코랄 남발.

---

## 2. 색상 토큰

```yaml
colors:
  # 바탕 · 표면
  canvas:            "#faf9f5"   # 페이지 바탕 (Claude cream)
  surface:           "#fffefb"   # 앱 카드 · 입력창 바탕
  surface-soft:      "#f8f5ee"   # 밴드 · 보조 바탕
  surface-card:      "#f2ece2"   # 선택된 탭 · 강조 카드
  surface-dark:      "#37352f"   # 선택된 방/핀, 토스트 (Notion charcoal)
  hairline:          "#e8e2d8"   # 기본 1px 경계
  hairline-strong:   "#d8d1c4"   # 입력창 · 보조 버튼 테두리

  # 글자
  ink:               "#2b2a27"   # 제목 · 본문 강조
  body:              "#3d3d3a"   # 본문
  muted:             "#6c6a64"   # 보조 설명
  muted-soft:        "#8e8b82"   # 캡션 · 메타
  on-dark:           "#faf9f5"   # 차콜 위 글자

  # 포인트
  primary:           "#cc785c"   # 코랄 — 주 행동(보내기·저장·등록)
  primary-active:    "#a9583e"   # 눌렀을 때
  primary-wash:      "#f7e7e0"   # 사용자 말풍선 바탕
  primary-wash-line: "#edd4c7"   # 사용자 말풍선 경계

  # 의미색 (상태)
  success:           "#3f8f63"   # 완료 · ON
  success-bg:        "#edf6f0"
  warning:           "#b4720e"   # 진행중
  warning-bg:        "#fbf3e2"
  danger:            "#b4483a"   # 오류 · 삭제
```

규칙
- 코랄은 **한 화면에 한두 곳**. 보내기 버튼, 주 버튼, 사용자 말풍선 정도.
- 선택 상태(탭·방·핀)는 코랄이 아니라 **차콜/크림 카드**로 표현한다.
- 그림자는 `0 1px 3px rgba(20,20,19,.06)` 수준만. 깊이는 색면과 헤어라인으로 만든다.

---

## 3. 타이포그래피

```
display: "Noto Serif KR", "Nanum Myeongjo", Georgia, serif;   /* 400~500, 자간 -0.3px */
body   : -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Pretendard",
         "Malgun Gothic", "맑은 고딕", "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
```

| 역할 | 크기 | 굵기 | 서체 |
|---|---|---|---|
| 앱 이름(브랜드) | 18px | 500 | 세리프, 자간 -0.3px |
| 화면 제목(h2) | 17px | 500 | 세리프, 자간 -0.3px |
| 시트 제목(h3) | 16px | 500 | 세리프 |
| 카드 제목 | 12.5~13.5px | 800 | 산세리프 |
| 본문 · 말풍선 | 13.5~14px | 400 | 산세리프, 행간 1.55~1.62 |
| 캡션 · 메타 | 9.5~11px | 600~800 | 산세리프, 자간 -0.2px |

세리프는 **제목에만**. 숫자·상태·라벨에는 쓰지 않는다(폰에서 흐려짐).

---

## 4. 모양 · 간격

```yaml
rounded:
  sm: 8px      # 보조 버튼 · 작은 입력
  md: 10px     # 기본 버튼 · 입력창
  lg: 12px     # 카드
  xl: 16px     # 시트 · 오피스 맵
  pill: 9999px # 칩 · 배지
spacing: 4 / 8 / 12 / 16 / 24 / 32
```

- 카드 안쪽 여백 12~16px, 카드 사이 9~12px.
- 터치 영역 최소 34×34px(칩), 주 버튼 44×44px 이상.

---

## 5. 컴포넌트 규칙

- **헤더**: 크림 바탕 + 아래 헤어라인. 왼쪽에 스파이크 마크(✳, 코랄) + 세리프 제목, 오른쪽에 저장 배지와 ⚙️.
- **탭**: 바탕 `canvas`. 활성 탭만 `surface-card` 크림 면 + 헤어라인 + 먹색 글자. 아이콘은 그대로.
- **방 칩 / 필터 칩**: 기본은 흰 면 + 헤어라인. 활성은 **차콜 면 + 크림 글자**.
- **말풍선**: 사용자 = 코랄 워시(`primary-wash`) + 헤어라인, 오른쪽 정렬. 비서 = 흰 면 + 헤어라인, 왼쪽 정렬. 그림자 없음.
- **카드**(작업·비서·메모): 흰 면 + 헤어라인, 12px 라운드. 왼쪽 4px 색 띠는 담당 비서 색으로 유지.
- **주 버튼**: 코랄 면 + 흰 글자, 10px 라운드, `0 4px 10px rgba(204,120,92,.25)`. 누르면 `primary-active`.
- **보조 버튼**: 투명/흰 면 + `hairline-strong` 테두리 + 먹색 글자.
- **입력창**: 흰 면 + 헤어라인, 포커스 시 코랄 테두리 + `0 0 0 3px rgba(204,120,92,.14)` 링.
- **시트**: 16px 라운드, 크림 헤더 바탕, 세리프 제목, 바깥은 `rgba(60,42,24,.28)` + blur.
- **토스트**: 차콜 면 + 크림 글자.

---

## 6. Do / Don't

**Do**
1. 새 화면을 만들 때 이 문서의 토큰만 쓴다(임의 hex 금지).
2. 카드로 묶고, 경계는 헤어라인으로. 그림자를 늘리지 않는다.
3. 제목은 세리프, 내용은 산세리프 — 이 분리는 깨지 않는다.
4. 폰(≤640px)에서 전체화면, 400px 이하에서 여백·글자를 한 단계 줄인다.

**Don't**
1. 기능을 건드리지 않는다 — 클래스명·DOM id·JS 로직은 그대로 둔다(스타일만 교체).
2. `/jarvis-hud/`의 HUD 톤(어두운 SF)을 이 팔레트로 바꾸지 않는다. 별도 세계관.
3. 코랄을 배경 전체에 깔지 않는다.
4. 세리프를 700으로 굵게 쓰지 않는다.

---

## 7. 이 앱의 CSS 변수 매핑

`index.html`의 `:root`가 위 토큰을 그대로 들고 있습니다. 새 규칙을 쓸 때는 변수를 쓰세요.

```
--bg --card --cream --line --line-2 --ink --ink-2 --ink-3
--brown(코랄) --brown-d(코랄 진함) --peach --peach-line
--mint --mint-bg --amber --amber-bg --green --green-bg --shadow
--serif (세리프 스택)
```

---

## 8. 검증 체크리스트

- [ ] 폰 400px 폭에서 탭 4개, 오피스 맵, 입력 바가 잘리지 않는가
- [ ] 데스크톱에서 560px 카드가 중앙에 뜨는가
- [ ] 콘솔 오류 0건 (폰트 CDN 실패해도 레이아웃 유지)
- [ ] 설정 시트 · 작업실 · 비서현황 · 메모 탭이 정상 동작
- [ ] `/jarvis-hud/`, `/field-studio/`, `/threads-studio/` 무변경
