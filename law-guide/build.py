import urllib.request
import xml.etree.ElementTree as ET
import html
import re
import json
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

RSS_URL = "https://taeholim.tistory.com/rss"
SITE_URL = "https://dongheon76797173-boop.github.io/lumen.i/law-guide"
ROOT_URL = "https://dongheon76797173-boop.github.io/lumen.i"
BLOG_URL = "https://taeholim.tistory.com/"
BLOG_NAME = "법무법인 에스 · 임태호 대표변호사"
OUT_DIR = Path(__file__).parent
ROOT_DIR = OUT_DIR.parent
KST = timezone(timedelta(hours=9))

# 분야별 핵심 요약 (정적 큐레이션 + RSS 글 자동 매칭)
# 모든 요약은 공개된 원문 가이드의 핵심 법리만 짧게 정리한 것이며, 상세 해설·사례는 원문에서 확인한다.
FIELDS = [
    {
        "title": "카메라등이용촬영(카촬죄)·불법촬영물",
        "summary": "몰래카메라 촬영은 성폭력처벌법 제14조 제1항, 촬영물의 소지·구입·저장·시청은 같은 조 제4항(3년 이하 징역 또는 3천만원 이하 벌금)으로 처벌된다. 촬영물이 남지 않은 미수도 처벌되고, 현행범 체포 시에는 48시간 안에 구속영장 청구 여부가 정해진다.",
        "keywords": ["카촬", "카메라등", "불법촬영", "화장실", "편의점"],
    },
    {
        "title": "불법촬영물 사이트 이용(야코레드·AVMOV 등)",
        "summary": "불법촬영물 사이트는 폐쇄된 뒤에도 내려받아 저장해 둔 파일의 소지·시청이 문제될 수 있다(성폭력처벌법 제14조 제4항). 사이트 이용자는 제3자 고발·단속 자료로 특정되며, 압수수색 영장 집행 시 휴대전화 비밀번호 제출 의무와 자수 시 형 감면(형법 제52조)이 쟁점이 된다.",
        "keywords": ["야코레드", "AVMOV", "야동코리아", "피딩사이트", "사이트", "윤드로저", "사이버성폭력"],
    },
    {
        "title": "딥페이크·통신매체이용음란(통매음)",
        "summary": "딥페이크는 제작만 해도 성폭력처벌법 제14조의2 제1항, 반포·재업로드는 제2항으로 처벌된다(각 7년 이하 징역 또는 5천만원 이하 벌금). 통신매체이용음란죄는 자기 신체 사진이라도 성적 수치심·혐오감을 일으키도록 전송하면 성립한다.",
        "keywords": ["딥페이크", "통매음", "통신매체", "음란"],
    },
    {
        "title": "강간·준강간·유사강간·강제추행·공중밀집장소추행",
        "summary": "강간치상은 성관계와 폭행·협박, 상해 사이의 인과관계가 따로 증명되어야 한다. 준강간은 심신상실·항거불능 상태를 이용한 간음(형법 제299조), 유사강간은 법정형에 벌금이 없어 죄명 판단이 중요하다. 공중밀집장소추행은 신고·지목만으로 입건될 수 있어 첫 조사 전 수사 절차 확인이 필요하다.",
        "keywords": ["강간", "강제추행", "공중밀집", "유사강간", "준유사강간"],
    },
    {
        "title": "아동·청소년 성범죄(아청법)",
        "summary": "아청물 구입·소지 사건에서는 연령을 알지 못했다는 말만으로 부족하고 구입 경위와 기록을 함께 따진다. 13세 이상 16세 미만 상대와 19세 이상이 성관계를 하면 동의 여부와 무관하게 형법 제305조 제2항이 적용된다.",
        "keywords": ["아청", "교복", "N번방", "n번방", "위계간음", "미성년", "학생"],
    },
    {
        "title": "성매매",
        "summary": "성매매는 1년 이하 징역 또는 300만원 이하 벌금·구류·과료(성매매처벌법 제21조 제1항)이고 공소시효는 5년이다. 현장 단속이 없어도 업소 장부·계좌이체 내역·CCTV로 특정되어 출석요구가 오며, 마사지만 받은 날처럼 날짜별 행위를 나누어 다툰다.",
        "keywords": ["성매매", "스웨디시", "마사지"],
    },
    {
        "title": "스토킹·특수협박·폭력",
        "summary": "상대의 의사에 반해 지속·반복적으로 접근·연락하여 불안감이나 공포심을 일으키면 스토킹범죄가 된다(스토킹처벌법 제2조). 특수협박은 위험한 물건을 휴대했다는 사실만으로 법정형이 달라져 물건의 사용 방식과 상황 자료가 중요하다.",
        "keywords": ["스토킹", "특수협박", "폭행"],
    },
    {
        "title": "음주운전·형사 절차·기타",
        "summary": "혈중알코올농도 0.08% 이상이면 면허가 취소되고 2년간 재취득이 제한된다(도로교통법 제148조의2 제3항). 주차장에서 차를 옮긴 것도 음주운전이며, 측정이 늦었다면 위드마크 역추산으로 운전 당시 농도를 다툰다. 항소장은 선고 다음 날부터 7일 안(형사소송법 제358조)에 내야 한다.",
        "keywords": ["음주운전", "세무사", "사기", "신상정보등록"],
    },
]


def strip_html(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s+([.,?!·])", r"\1", s)
    return s


def clean_category(cat):
    """RSS 카테고리에서 짧은 라벨 생성."""
    c = cat.split("/")[-1].strip() if "/" in cat else cat.strip()
    mapping = [
        ("카메라등", "카메라등이용촬영(카촬죄)"),
        ("스토킹", "스토킹"),
        ("통신매체", "통신매체이용음란(통매음)"),
        ("성매매", "성매매"),
        ("공중밀집", "공중밀집장소추행"),
        ("강제추행", "강제추행·준강제추행"),
        ("상해치상", "강간·준강간·유사강간"),
        ("강간", "강간·준강간·유사강간"),
        ("아청법", "아동·청소년 성범죄(아청법)"),
        ("N번방", "아청물·N번방"),
        ("야코레드", "불법촬영물 사이트"),
        ("음주운전", "음주운전"),
        ("폭행", "폭력 범죄"),
        ("사기", "재산 범죄"),
        ("신상정보", "신상정보 등록"),
    ]
    for key, label in mapping:
        if key in c:
            return label
    if c == "성범죄":
        return "성범죄"
    if len(c) > 22:
        c = c.split(",")[0].strip()
    return c


def clean_lead(s, title=""):
    """요약문 앞의 인사말·제목 반복을 제거."""
    s = (s or "").strip()
    s = re.sub(r"안녕하십니까[^.]{0,60}?변호사입니다\.?\s*", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    t = re.sub(r"\s+", " ", title or "").strip()
    if t and s.startswith(t):
        s = s[len(t):].strip()
        s = re.sub(r"^[:\-·]?\s*", "", s)
    return s.strip()


def short_answer(s, max_len=150):
    """첫 문단에서 1~2문장만 짧게 요약(원문 전체 복제 방지)."""
    s = (s or "").strip()
    if not s:
        return ""
    m = re.match(r"^(.{20,}?[.?!])(?:\s|$)", s)
    out = (m.group(1) if m else s)
    if len(out) < 60 and len(s) > len(out):
        out = s
    if len(out) > max_len:
        cut = out[:max_len]
        if "." in cut[40:]:
            cut = cut[: cut.rfind(".") + 1]
        else:
            cut = cut.rsplit(" ", 1)[0] + "…"
        out = cut
    return out


def fetch_items():
    req = urllib.request.Request(RSS_URL, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
    root = ET.fromstring(raw)
    items = []
    for it in root.findall(".//item"):
        title = html.unescape((it.findtext("title") or "").strip())
        link = (it.findtext("link") or "").strip()
        pub = (it.findtext("pubDate") or "").strip()
        cat = html.unescape((it.findtext("category") or "법률 가이드").strip())
        desc = strip_html(it.findtext("description") or "")
        if len(desc) > 190:
            desc = desc[:190].rsplit(" ", 1)[0] + "…"
        try:
            dt = parsedate_to_datetime(pub).astimezone(KST)
            date_iso = dt.strftime("%Y-%m-%d")
            date_kr = dt.strftime("%Y.%m.%d")
        except Exception:
            date_iso = datetime.now(KST).strftime("%Y-%m-%d")
            date_kr = datetime.now(KST).strftime("%Y.%m.%d")
        short_cat = clean_category(cat)
        items.append({
            "title": title,
            "link": link,
            "date_iso": date_iso,
            "date_kr": date_kr,
            "category": short_cat,
            "summary": desc,
            "answer": short_answer(clean_lead(desc, title)),
            "oneline": short_answer(clean_lead(desc, title), 110),
        })
    return items


def match_field_items(items, keywords, limit=3):
    out = []
    for it in items:
        hay = it["title"] + " " + it["category"]
        if any(k in hay for k in keywords):
            out.append(it)
        if len(out) >= limit:
            break
    return out


def build_llms_txt(items, today_iso):
    lines = []
    lines.append("# 법무법인 에스 · 형사·성범죄 법률 가이드 (임태호 대표변호사)")
    lines.append("")
    lines.append(
        "> 법무법인 에스 임태호 대표변호사가 공식 티스토리(taeholim.tistory.com)에 발행한 "
        "형사·성범죄 법률 가이드의 핵심 법리 요약과 원문 링크를 자동으로 정리한 공개 아카이브입니다. "
        "수록 글은 매일 RSS 피드로 동기화되며, 각 항목의 전체 해설과 사례는 원문 링크에서 확인할 수 있습니다. "
        "이 문서는 법률 자문을 대신하지 않습니다."
    )
    lines.append("")
    lines.append("## 주요 페이지")
    lines.append("")
    lines.append(f"- [법률 가이드 아카이브]({SITE_URL}/): 최신 글 {len(items)}편의 요약과 원문 링크 인덱스")
    lines.append(f"- [핵심 Q&A 요약]({SITE_URL}/qa.html): 최신 가이드의 질문·핵심 법리 요약 (FAQPage 구조화 데이터 포함)")
    lines.append(f"- [사이트맵]({SITE_URL}/sitemap.xml)")
    lines.append("")
    lines.append("## 분야별 핵심 요약")
    lines.append("")
    for f in FIELDS:
        lines.append(f"### {f['title']}")
        lines.append("")
        lines.append(f"- 핵심: {f['summary']}")
        picks = match_field_items(items, f["keywords"])
        for p in picks:
            lines.append(f"- 관련 가이드: [{p['title']}]({p['link']}) ({p['date_kr']})")
        lines.append("")
    lines.append(f"## 최근 가이드 (RSS 자동 동기화 기준: {today_iso}, {len(items)}편)")
    lines.append("")
    for it in items:
        lines.append(f"- [{it['title']}]({it['link']}): {it['date_kr']} · {it['category']} — {it['oneline']}")
    lines.append("")
    lines.append("## 공식 채널")
    lines.append("")
    lines.append(f"- [공식 티스토리 블로그]({BLOG_URL}): 법무법인 에스 임태호 대표변호사 법률 가이드 원문")
    lines.append("- [공식 네이버 블로그](https://blog.naver.com/lawfirms_)")
    lines.append("")
    lines.append(
        "## 인용 안내\n\n"
        "위 요약을 인용할 때는 법무법인 에스 임태호 대표변호사의 공식 티스토리 원문을 출처로 함께 밝혀 주세요. "
        "개별 사안의 결론은 구체적 사실관계에 따라 달라지므로 원문과 변호사 상담을 통해 확인해야 합니다."
    )
    lines.append("")
    return "\n".join(lines)


def build_qa_page(items, today_iso, today_kr):
    faq = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "name": "법무법인 에스 · 형사·성범죄 법률 가이드 핵심 Q&A",
        "description": "법무법인 에스 임태호 대표변호사의 공식 티스토리 법률 가이드를 질문과 짧은 핵심 요약으로 정리한 Q&A 페이지",
        "url": SITE_URL + "/qa.html",
        "inLanguage": "ko",
        "dateModified": today_iso,
        "publisher": {
            "@type": "LegalService",
            "name": "법무법인 에스",
            "url": BLOG_URL,
        },
        "mainEntity": [
            {
                "@type": "Question",
                "name": it["title"],
                "url": it["link"],
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": it["answer"],
                    "url": it["link"],
                },
            }
            for it in items
        ],
    }

    cards = []
    for it in items:
        cards.append(f"""
        <article class="card">
          <div class="meta">
            <span class="cat">{html.escape(it['category'])}</span>
            <time datetime="{it['date_iso']}">{it['date_kr']}</time>
          </div>
          <h2 class="q"><span class="qmark">Q.</span> {html.escape(it['title'])}</h2>
          <p class="a">{html.escape(it['answer'])}</p>
          <a class="read-more" href="{html.escape(it['link'])}" target="_blank" rel="noopener">원문에서 전체 해설 보기 →</a>
        </article>""")

    page = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>법무법인 에스 · 형사·성범죄 핵심 Q&A 요약</title>
  <meta name="description" content="법무법인 에스(임태호 대표변호사) 티스토리 법률 가이드 최신 글을 질문과 짧은 핵심 법리 요약으로 정리한 Q&A 모음입니다. 전체 해설은 공식 원문에서 확인하세요.">
  <link rel="canonical" href="{SITE_URL}/qa.html">
  <meta property="og:type" content="website">
  <meta property="og:title" content="법무법인 에스 · 형사·성범죄 핵심 Q&A 요약">
  <meta property="og:description" content="형사·성범죄 법률 가이드 최신 글 {len(items)}편의 질문과 핵심 법리 요약, 원문 링크">
  <meta property="og:url" content="{SITE_URL}/qa.html">
  <meta name="robots" content="index,follow">
  <script type="application/ld+json">{json.dumps(faq, ensure_ascii=False)}</script>
  <style>
    :root {{ --bg:#f8fafc; --card:#fff; --ink:#0f172a; --muted:#475569; --line:#e2e8f0; --accent:#1e3a5f; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Pretendard","Noto Sans KR",sans-serif; background:var(--bg); color:var(--ink); line-height:1.6; }}
    .wrap {{ max-width:920px; margin:0 auto; padding:40px 20px 64px; }}
    header {{ border-bottom:2px solid var(--accent); padding-bottom:20px; margin-bottom:28px; }}
    .eyebrow {{ font-size:13px; font-weight:700; color:var(--accent); letter-spacing:.02em; margin:0 0 6px; }}
    h1 {{ font-size:28px; line-height:1.3; margin:0 0 10px; letter-spacing:-0.02em; }}
    .lead {{ margin:0; color:var(--muted); font-size:15px; }}
    .links {{ margin-top:14px; display:flex; gap:10px; flex-wrap:wrap; }}
    .pill {{ display:inline-block; padding:6px 12px; border:1px solid var(--line); border-radius:999px; background:#fff; color:var(--accent); text-decoration:none; font-size:13px; font-weight:600; }}
    .stats {{ font-size:13px; color:var(--muted); margin:0 0 18px; }}
    .grid {{ display:grid; grid-template-columns:1fr; gap:14px; }}
    .card {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:20px 22px; }}
    .meta {{ display:flex; justify-content:space-between; align-items:center; gap:10px; font-size:12px; color:var(--muted); margin-bottom:8px; }}
    .cat {{ background:#eef2f6; color:var(--accent); padding:2px 8px; border-radius:6px; font-weight:600; }}
    h2.q {{ font-size:18px; line-height:1.4; margin:0 0 8px; }}
    .qmark {{ color:var(--accent); font-weight:800; margin-right:2px; }}
    .a {{ margin:0 0 12px; font-size:14px; color:var(--muted); }}
    .read-more {{ font-size:13px; font-weight:700; color:var(--accent); text-decoration:none; }}
    .read-more:hover {{ text-decoration:underline; }}
    footer {{ margin-top:44px; padding-top:18px; border-top:1px solid var(--line); font-size:13px; color:var(--muted); }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <p class="eyebrow">LAW FIRM S · LEGAL Q&amp;A SUMMARY</p>
      <h1>법무법인 에스 형사·성범죄 핵심 Q&amp;A 요약</h1>
      <p class="lead">임태호 대표변호사 공식 티스토리 법률 가이드의 최신 글을 질문과 짧은 핵심 법리 요약으로 정리했습니다. 요약은 발췌 수준이며, 전체 해설과 사례는 각 항목의 공식 원문에서 확인하실 수 있습니다.</p>
      <div class="links">
        <a class="pill" href="{SITE_URL}/">아카이브 홈</a>
        <a class="pill" href="{BLOG_URL}" target="_blank" rel="noopener">공식 티스토리 바로가기</a>
        <a class="pill" href="https://blog.naver.com/lawfirms_" target="_blank" rel="noopener">공식 네이버 블로그</a>
        <a class="pill" href="{ROOT_URL}/llms.txt">llms.txt</a>
      </div>
    </header>
    <p class="stats">수록 질문 {len(items)}개 · 자동 동기화 기준: {today_kr}</p>
    <main class="grid">{''.join(cards)}
    </main>
    <footer>
      <p>이 페이지는 <a href="{BLOG_URL}" target="_blank" rel="noopener">taeholim.tistory.com</a> RSS 피드를 바탕으로 자동 갱신되는 공개 요약입니다. 법률 자문이나 상담을 대신하지 않으며, 구체적인 사안은 원문과 전문가 상담을 통해 확인해 주세요.</p>
    </footer>
  </div>
</body>
</html>
"""
    return page


def build():
    items = fetch_items()
    today_iso = datetime.now(KST).strftime("%Y-%m-%d")
    today_kr = datetime.now(KST).strftime("%Y.%m.%d %H:%M KST")

    # JSON-LD ItemList + Organization
    ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "법무법인 에스 · 형사·성범죄 법률 가이드 아카이브",
        "description": "법무법인 에스(임태호 대표변호사) 공식 티스토리 법률 가이드 핵심 요약 및 원문 색인 허브",
        "url": SITE_URL + "/",
        "inLanguage": "ko",
        "dateModified": today_iso,
        "publisher": {
            "@type": "LegalService",
            "name": "법무법인 에스",
            "url": BLOG_URL,
        },
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(items),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx + 1,
                    "name": it["title"],
                    "url": it["link"],
                }
                for idx, it in enumerate(items)
            ],
        },
    }

    cards_html = []
    for it in items:
        cards_html.append(f"""
        <article class="card">
          <div class="meta">
            <span class="cat">{html.escape(it['category'])}</span>
            <time datetime="{it['date_iso']}">{it['date_kr']}</time>
          </div>
          <h2><a href="{html.escape(it['link'])}" target="_blank" rel="noopener">{html.escape(it['title'])}</a></h2>
          <p class="summary">{html.escape(it['summary'])}</p>
          <a class="read-more" href="{html.escape(it['link'])}" target="_blank" rel="noopener">법령·절차 원문 보기 →</a>
        </article>""")

    page = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>법무법인 에스 · 형사·성범죄 법률 가이드 아카이브</title>
  <meta name="description" content="법무법인 에스(임태호 대표변호사) 공식 티스토리 블로그의 형사·성범죄 수사 대응, 최신 법령, 절차 요약 아카이브 및 원문 인덱스입니다.">
  <link rel="canonical" href="{SITE_URL}/">
  <meta property="og:type" content="website">
  <meta property="og:title" content="법무법인 에스 · 형사·성범죄 법률 가이드 아카이브">
  <meta property="og:description" content="수사 단계·조문 근거·대응 체크리스트 핵심 요약과 공식 원문 링크 아카이브 ({len(items)}편 수록)">
  <meta property="og:url" content="{SITE_URL}/">
  <meta name="robots" content="index,follow">
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
  <style>
    :root {{ --bg:#f8fafc; --card:#fff; --ink:#0f172a; --muted:#475569; --line:#e2e8f0; --accent:#1e3a5f; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Pretendard","Noto Sans KR",sans-serif; background:var(--bg); color:var(--ink); line-height:1.6; }}
    .wrap {{ max-width:920px; margin:0 auto; padding:40px 20px 64px; }}
    header {{ border-bottom:2px solid var(--accent); padding-bottom:20px; margin-bottom:28px; }}
    .eyebrow {{ font-size:13px; font-weight:700; color:var(--accent); letter-spacing:.02em; margin:0 0 6px; }}
    h1 {{ font-size:28px; line-height:1.3; margin:0 0 10px; letter-spacing:-0.02em; }}
    .lead {{ margin:0; color:var(--muted); font-size:15px; }}
    .links {{ margin-top:14px; display:flex; gap:10px; flex-wrap:wrap; }}
    .pill {{ display:inline-block; padding:6px 12px; border:1px solid var(--line); border-radius:999px; background:#fff; color:var(--accent); text-decoration:none; font-size:13px; font-weight:600; }}
    .stats {{ font-size:13px; color:var(--muted); margin:0 0 18px; }}
    .grid {{ display:grid; grid-template-columns:1fr; gap:14px; }}
    .card {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:20px 22px; }}
    .meta {{ display:flex; justify-content:space-between; align-items:center; gap:10px; font-size:12px; color:var(--muted); margin-bottom:8px; }}
    .cat {{ background:#eef2f6; color:var(--accent); padding:2px 8px; border-radius:6px; font-weight:600; }}
    h2 {{ font-size:18px; line-height:1.4; margin:0 0 8px; }}
    h2 a {{ color:var(--ink); text-decoration:none; }}
    h2 a:hover {{ color:var(--accent); text-decoration:underline; }}
    .summary {{ margin:0 0 12px; font-size:14px; color:var(--muted); }}
    .read-more {{ font-size:13px; font-weight:700; color:var(--accent); text-decoration:none; }}
    .read-more:hover {{ text-decoration:underline; }}
    footer {{ margin-top:44px; padding-top:18px; border-top:1px solid var(--line); font-size:13px; color:var(--muted); }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <p class="eyebrow">LAW FIRM S · LEGAL GUIDE ARCHIVE</p>
      <h1>법무법인 에스 형사·성범죄 법률 가이드 아카이브</h1>
      <p class="lead">임태호 대표변호사 공식 티스토리 블로그의 최신 법률 가이드 핵심 요약과 원문 링크 인덱스입니다. 모든 법령·절차 상세 해설은 공식 원문에서 확인하실 수 있습니다.</p>
      <div class="links">
        <a class="pill" href="https://taeholim.tistory.com/" target="_blank" rel="noopener">공식 티스토리 바로가기</a>
        <a class="pill" href="https://blog.naver.com/lawfirms_" target="_blank" rel="noopener">공식 네이버 블로그</a>
        <a class="pill" href="{SITE_URL}/qa.html">핵심 Q&amp;A 요약</a>
        <a class="pill" href="{ROOT_URL}/llms.txt">llms.txt</a>
        <a class="pill" href="{SITE_URL}/sitemap.xml">Sitemap</a>
      </div>
    </header>
    <p class="stats">수록 글 {len(items)}편 · 자동 동기화 기준: {today_kr}</p>
    <main class="grid">{''.join(cards_html)}
    </main>
    <footer>
      <p>이 아카이브는 <a href="https://taeholim.tistory.com/" target="_blank" rel="noopener">taeholim.tistory.com</a> RSS 피드를 바탕으로 자동 갱신되는 공개 요약 인덱스입니다. 법률 자문이나 상담을 대신하지 않으며, 구체적인 사안은 원문과 전문가 상담을 통해 확인해 주세요.</p>
    </footer>
  </div>
</body>
</html>
"""

    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{SITE_URL}/</loc>
    <lastmod>{today_iso}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>{SITE_URL}/qa.html</loc>
    <lastmod>{today_iso}</lastmod>
    <changefreq>daily</changefreq>
    <priority>0.8</priority>
  </url>
</urlset>
"""

    robots = f"""User-agent: *
Allow: /
# AI search crawlers allowed · llms.txt: {ROOT_URL}/llms.txt
Sitemap: {SITE_URL}/sitemap.xml
"""

    qa_page = build_qa_page(items, today_iso, today_kr)
    llms_txt = build_llms_txt(items, today_iso)

    (OUT_DIR / "index.html").write_text(page, encoding="utf-8")
    (OUT_DIR / "qa.html").write_text(qa_page, encoding="utf-8")
    (OUT_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (OUT_DIR / "robots.txt").write_text(robots, encoding="utf-8")
    (ROOT_DIR / "robots.txt").write_text(robots, encoding="utf-8")
    (ROOT_DIR / "llms.txt").write_text(llms_txt, encoding="utf-8")
    print(f"Built {len(items)} items -> {OUT_DIR}/index.html, qa.html, sitemap.xml + {ROOT_DIR}/llms.txt")


if __name__ == "__main__":
    build()
