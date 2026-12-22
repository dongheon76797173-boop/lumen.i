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
OUT_DIR = Path(__file__).parent
KST = timezone(timedelta(hours=9))

def strip_html(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def fetch_items():
    req = urllib.request.Request(RSS_URL, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
    root = ET.fromstring(raw)
    items = []
    for it in root.findall(".//item"):
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        pub = (it.findtext("pubDate") or "").strip()
        cat = (it.findtext("category") or "법률 가이드").strip()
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
        # Clean short category label
        short_cat = cat.split("/")[-1].strip() if "/" in cat else cat
        if len(short_cat) > 22:
            short_cat = short_cat.split(",")[0].strip()
        items.append({
            "title": title,
            "link": link,
            "date_iso": date_iso,
            "date_kr": date_kr,
            "category": short_cat,
            "summary": desc,
        })
    return items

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
            "url": "https://taeholim.tistory.com/"
        },
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(items),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx + 1,
                    "name": it["title"],
                    "url": it["link"]
                }
                for idx, it in enumerate(items)
            ]
        }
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
</urlset>
"""

    robots = f"""User-agent: *
Allow: /
Sitemap: {SITE_URL}/sitemap.xml
"""

    (OUT_DIR / "index.html").write_text(page, encoding="utf-8")
    (OUT_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (OUT_DIR / "robots.txt").write_text(robots, encoding="utf-8")
    print(f"Built {len(items)} items -> {OUT_DIR}/index.html")

if __name__ == "__main__":
    build()
