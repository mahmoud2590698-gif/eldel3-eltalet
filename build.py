#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the static site for the YouTube channel «الضلع الثالث – محمود صلاح»."""
import json, os, re, glob, html, datetime, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "docs")

CHANNEL = {
    "name": "الضلع الثالث",
    "owner": "محمود صلاح",
    "handle": "@eldel3_eltalet",
    "url": "https://www.youtube.com/@eldel3_eltalet",
    "subs": "5.25 ألف",
    "video_count": 228,
    "desc": ("احنا بناقش الاضلاع المرتبطة بالذكاء الاصطناعي من ناحية كيفية تحويل التكنولوجيا لمنتجات، "
             "تأثيره على الاقتصاد وتأثيره على حياتنا الاجتماعية."),
}

MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
          "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

AR2EN = {ord(a): ord(b) for a, b in zip("٠١٢٣٤٥٦٧٨٩", "0123456789")}


def ar2en(s):
    return s.translate(AR2EN)


def esc(s):
    return html.escape(s or "", quote=True)


def fmt_dur(sec):
    if sec is None:
        return ""
    sec = int(sec)
    h, m, s = sec // 3600, (sec % 3600) // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def fmt_date(iso):
    try:
        d = datetime.date.fromisoformat(iso)
    except Exception:
        return ""
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def fmt_num(n):
    return f"{int(n):,}".replace(",", "،") if n is not None else ""


HEADER_WORDS = ("الفصول", "المصادر", "تصحيحات", "ملاحظات", "روابط", "تنويه", "المحتوى",
                "ماذا ستتعلم", "في الحلقة دي", "هتعرف في الحلقة", "محاور", "أبرز نقاط",
                "الصور والأصوات", "الفيديوهات والصور", "Credits", "Chapters", "Sources",
                "Notes", "Follow", "المصدر", "مراجع", "المراجع")

TS_RE = re.compile(r"^([0-9٠-٩]{1,2})[:：]([0-9٠-٩]{2})(?:[:：]([0-9٠-٩]{2}))?\s*[-–—]?\s*(.*)$")
URL_RE = re.compile(r"(https?://[^\s<>\"]+)")
BULLET_RE = re.compile(r"^\s*[-•·*]\s+")


def is_header(line):
    raw = line.strip()
    if not raw or len(raw) > 70:
        return False
    t = raw.replace("**", "").strip()
    t = re.sub(r"^[^0-9A-Za-z\u0600-\u06FF]+", "", t).strip()
    if not t:
        return False
    if t.endswith(":") and not re.match(r"^[0-9٠-٩]", t):
        return True
    for w in HEADER_WORDS:
        if t.startswith(w):
            return True
    return False


def ts_to_sec(h, m, s):
    h, m = int(ar2en(h)), int(ar2en(m))
    s = int(ar2en(s)) if s else 0
    # "12:34" means mm:ss when only two parts were given
    if s:
        return h * 3600 + m * 60 + s
    return h * 60 + m


def linkify(text):
    out, last = [], 0
    for m in URL_RE.finditer(text):
        out.append(esc(text[last:m.start()]))
        url = m.group(1)
        label = url.replace("https://", "").replace("http://", "")
        if len(label) > 46:
            label = label[:44] + "…"
        out.append(f'<a class="src" href="{esc(url)}" target="_blank" rel="noopener nofollow">{esc(label)}</a>')
        last = m.end()
    out.append(esc(text[last:]))
    return "".join(out)


def parse_item(item):
    """Turn a fetched watch page into a structured episode."""
    vid = item["url"].split("v=")[-1]
    text = item.get("text") or ""
    head, _, body = text.partition("## Description")
    if not body:
        head, _, body = text.partition("## Transcript")
        body = ""
    published, duration_txt = "", ""
    for line in head.split("\n"):
        m = re.match(r"-\s*Channel:\s*(.+)", line)
        m2 = re.match(r"-\s*Published:\s*(\S+)\s*(\S*)", line)
        m3 = re.match(r"-\s*Duration:\s*(\S+)", line)
        if m2:
            published = m2.group(1)
        if m3:
            duration_txt = m3.group(1)

    blocks, cur = [], {"h": None, "items": []}
    for line in body.split("\n"):
        s = line.rstrip()
        if not s.strip():
            continue
        if is_header(s):
            if cur["h"] or cur["items"]:
                blocks.append(cur)
            cur = {"h": re.sub(r"^[^0-9A-Za-z\u0600-\u06FF]+", "", s.replace("**", "")).strip().rstrip(":").strip(),
                   "items": []}
            continue
        m = TS_RE.match(s.strip())
        if m and (":" in s):
            cur["items"].append(("chap", (ts_to_sec(m.group(1), m.group(2), m.group(3)), m.group(4).strip())))
            continue
        if BULLET_RE.match(s):
            cur["items"].append(("li", BULLET_RE.sub("", s).strip()))
            continue
        cur["items"].append(("p", s.strip()))
    if cur["h"] or cur["items"]:
        blocks.append(cur)

    # first paragraph becomes the card summary
    summary = ""
    for b in blocks:
        for kind, val in b["items"]:
            if kind == "p" and len(val) > 30:
                summary = val
                break
        if summary:
            break
    if len(summary) > 220:
        summary = summary[:217].rsplit(" ", 1)[0] + "…"

    return {
        "id": vid,
        "title": item.get("title") or "",
        "published": published,
        "duration_txt": duration_txt,
        "blocks": blocks,
        "summary": summary,
        "has_body": bool(body.strip()),
    }


def render_blocks(blocks):
    out = []
    for b in blocks:
        if b["h"]:
            out.append(f'<h3 class="sec-title">{esc(b["h"])}</h3>')
        items = b["items"]
        i = 0
        while i < len(items):
            kind, val = items[i]
            if kind == "p":
                out.append(f"<p>{linkify(val)}</p>")
                i += 1
            elif kind == "li":
                group = []
                while i < len(items) and items[i][0] == "li":
                    group.append(items[i][1])
                    i += 1
                out.append("<ul>" + "".join(f"<li>{linkify(x)}</li>" for x in group) + "</ul>")
            elif kind == "chap":
                group = []
                while i < len(items) and items[i][0] == "chap":
                    group.append(items[i][1])
                    i += 1
                rows = []
                for sec, label in group:
                    rows.append(
                        f'<button class="chap" data-t="{sec}">'
                        f'<span class="chap-t">{esc(fmt_dur(sec))}</span>'
                        f'<span class="chap-l">{linkify(label) or "—"}</span></button>')
                out.append('<div class="chapters">' + "".join(rows) + "</div>")
    return "\n".join(out)


# ---------------------------------------------------------------- site plumbing
CSS_VER = "2"
BUILD_DATE = "31 ديسمبر 2026"


def page(title, desc, body, depth, active="", og="", extra_head=""):
    p = "../" * depth
    nav = [("index.html", "الرئيسية", "home"), ("playlists.html", "القوائم", "playlists"),
           ("episodes.html", "الحلقات", "episodes"), ("read.html", "اقرأ", "read"),
           ("shorts.html", "شورتس", "shorts"), ("about.html", "عن القناة", "about")]
    links = "".join(
        f'<a class="nav-link{" is-active" if k == active else ""}" href="{p}{h}">{esc(t)}</a>'
        for h, t, k in nav)
    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:image" content="{esc(og or p + 'assets/avatar.jpg')}">
<meta name="theme-color" content="#070A11">
<link rel="icon" href="{p}assets/avatar.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{p}assets/style.css?v={CSS_VER}">
{extra_head}
</head>
<body>
<div class="glow glow-a" aria-hidden="true"></div>
<div class="glow glow-b" aria-hidden="true"></div>
<header class="topbar">
  <div class="wrap topbar-in">
    <a class="brand" href="{p}index.html">
      <img class="brand-avatar" src="{p}assets/avatar.jpg" alt="">
      <span class="brand-txt"><b>الضلع الثالث</b><i>محمود صلاح</i></span>
    </a>
    <nav class="nav">{links}</nav>
    <a class="btn btn-yt" href="{CHANNEL['url']}" target="_blank" rel="noopener">
      <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M23 12s0-3.5-.45-5.17a2.7 2.7 0 0 0-1.9-1.9C18.98 4.5 12 4.5 12 4.5s-6.98 0-8.65.43a2.7 2.7 0 0 0-1.9 1.9C1 8.5 1 12 1 12s0 3.5.45 5.17a2.7 2.7 0 0 0 1.9 1.9C5.02 19.5 12 19.5 12 19.5s6.98 0 8.65-.43a2.7 2.7 0 0 0 1.9-1.9C23 15.5 23 12 23 12ZM9.75 15.5v-7l6 3.5-6 3.5Z"/></svg>
      <span>يوتيوب</span>
    </a>
  </div>
</header>
<main>
{body}
</main>
<footer class="foot">
  <div class="wrap foot-in">
    <div class="foot-brand">
      <img src="{p}assets/avatar.jpg" alt="" class="brand-avatar">
      <div><b>الضلع الثالث — محمود صلاح</b><span>{esc(CHANNEL['handle'])}</span></div>
    </div>
    <p class="foot-note">أرشيف يجمع حلقات القناة وقوائم تشغيلها. كل المقاطع معروضة من يوتيوب ومملوكة لأصحاب قناة «الضلع الثالث».<br>آخر تحديث للأرشيف: {esc(BUILD_DATE)}</p>
    <div class="foot-links">{links}</div>
  </div>
</footer>
<script src="{p}assets/app.js?v={CSS_VER}" defer></script>
</body>
</html>
"""


def ep_card(v, depth, pls_by_id):
    p = "../" * depth
    chips = ""
    if v.get("playlists"):
        first = pls_by_id.get(v["playlists"][0])
        if first:
            chips = f'<span class="chip">{esc(first["title"])}</span>'
    return f"""<article class="card ep-card">
  <a class="thumb" href="{p}e/{v['id']}.html" aria-label="{esc(v['title'])}">
    <img src="https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg" alt="" loading="lazy">
    <span class="dur">{esc(v['duration_txt'])}</span>
  </a>
  <div class="card-body">
    {chips}
    <h3 class="card-title"><a href="{p}e/{v['id']}.html">{esc(v['title'])}</a></h3>
    <p class="meta"><span>{esc(fmt_date(v['published']))}</span><span class="dot"></span><span>{fmt_num(v['views'])} مشاهدة</span></p>
  </div>
</article>"""


def main():
    raw = json.load(open(os.path.join(DATA, "raw.json"), encoding="utf-8"))
    descs = json.load(open(os.path.join(DATA, "descs.json"), encoding="utf-8"))
    shorts_raw = json.load(open(os.path.join(DATA, "shorts.json"), encoding="utf-8"))
    pl_files = sorted(glob.glob(os.path.join(DATA, "pls", "*.json")))

    parsed = {x["url"].split("v=")[-1]: parse_item(x) for x in descs}
    meta = {v["id"]: v for v in raw["videos"]}

    playlists = []
    for f in pl_files:
        d = json.load(open(f, encoding="utf-8"))
        covers = d.get("thumbnails") or []
        cover = covers[-1]["url"] if covers else ""
        entries = [e for e in d.get("entries") or [] if e.get("id")]
        playlists.append({
            "id": os.path.basename(f)[:-5],
            "title": d.get("title") or "",
            "cover": cover,
            "entries": entries,
            "count": len(entries),
            "seconds": sum((e.get("duration") or 0) for e in entries),
        })
    pls_by_id = {p["id"]: p for p in playlists}

    # membership
    for p in playlists:
        for e in p["entries"]:
            if e["id"] not in meta:
                meta[e["id"]] = {"id": e["id"], "title": e.get("title"), "duration": e.get("duration"),
                                 "view_count": e.get("view_count"), "timestamp": e.get("timestamp")}

    videos = []
    for vid, m in meta.items():
        it = parsed.get(vid)
        if not it:
            continue
        v = dict(it)
        v["title"] = v["title"] or (m.get("title") or "")
        v["views"] = m.get("view_count") or 0
        v["duration"] = m.get("duration") or 0
        v["duration_txt"] = v["duration_txt"] or fmt_dur(v["duration"])
        v["published"] = v["published"][:10] if v.get("published") else (
            datetime.datetime.utcfromtimestamp(m["timestamp"]).date().isoformat() if m.get("timestamp") else "")
        v["playlists"] = [p["id"] for p in playlists if any(e["id"] == vid for e in p["entries"])]
        videos.append(v)
    videos.sort(key=lambda x: x["published"] or "", reverse=True)

    shorts = [{"id": e["id"], "title": e.get("title") or ""} for e in (shorts_raw.get("entries") or []) if e.get("id")]

    art_path = os.path.join(DATA, "articles.json")
    ART = json.load(open(art_path, encoding="utf-8")) if os.path.exists(art_path) else {"note": "", "articles": []}
    ARTICLES = ART.get("articles", [])
    ART_BY_ID = {a["id"]: a for a in ARTICLES}
    for a in ARTICLES:
        v = next((x for x in videos if x["id"] == a["id"]), None)
        if v:
            a["episode_title"] = v["title"]
            a["date"] = v["published"]

    total_sec = sum(v["duration"] for v in videos)
    total_views = sum(v["views"] for v in videos)
    hours = round(total_sec / 3600)

    os.makedirs(os.path.join(OUT, "e"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "p"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    src_assets = os.path.join(ROOT, "assets")
    if os.path.isdir(src_assets):
        for n in os.listdir(src_assets):
            shutil.copy(os.path.join(src_assets, n), os.path.join(OUT, "assets", n))

    stats_html = f"""
    <div class="stats">
      <div class="stat"><b>{len(videos)}</b><span>حلقة</span></div>
      <div class="stat"><b>{len(playlists)}</b><span>قائمة تشغيل</span></div>
      <div class="stat"><b>{len(shorts)}</b><span>شورت</span></div>
      <div class="stat"><b>{hours}</b><span>ساعة محتوى</span></div>
    </div>"""

    # ---------------------------------------------------------------- home
    latest = videos[:8]
    hero = f"""
<section class="hero wrap">
  <div class="hero-txt">
    <span class="eyebrow">قناة تقنية · ذكاء اصطناعي · بودكاست</span>
    <h1>الضلع الثالث</h1>
    <p class="lede">قناة محمود صلاح: نقرأ أضلاع الذكاء الاصطناعي الثلاثة — التقنية كمنتج، وأثرها على الاقتصاد، وحضورها في حياتنا اليومية.</p>
    <div class="hero-cta">
      <a class="btn btn-primary" href="e/{videos[0]['id']}.html">أحدث حلقة</a>
      <a class="btn btn-ghost" href="episodes.html">كل الحلقات</a>
    </div>
    {stats_html}
  </div>
  <div class="hero-art">
    <img src="assets/avatar.jpg" alt="شعار قناة الضلع الثالث">
    <span class="hero-ring" aria-hidden="true"></span>
  </div>
</section>"""

    latest_html = "".join(ep_card(v, 0, pls_by_id) for v in latest)
    featured = pls_by_id.get("PLQ7J6yxMaEec")
    feat_html = ""
    if featured:
        fv = [x for x in videos if x["id"] in {e["id"] for e in featured["entries"]}]
        feat_html = f"""
<section class="wrap band">
  <div class="band-in">
    <div>
      <span class="eyebrow">ابدأ من هنا</span>
      <h2>الذكاء الاصطناعي ببساطة</h2>
      <p class="muted">قائمة مدخل للقناة: {featured['count']} حلقات تشرح الأساسيات من غير تعقيد.</p>
      <a class="btn btn-primary" href="p/{featured['id']}.html">افتح القائمة</a>
    </div>
    <div class="band-thumbs">
      {"".join(f'<a href="e/{v["id"]}.html"><img src="https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg" alt="" loading="lazy"></a>' for v in fv[:2])}
    </div>
  </div>
</section>"""

    pl_tiles = "".join(
        f"""<a class="pl-tile" href="p/{p['id']}.html">
      <span class="pl-cover"><img src="{esc(p['cover'])}" alt="" loading="lazy" onerror="this.src='https://i.ytimg.com/vi/{p['entries'][0]['id'] if p['entries'] else ''}/hqdefault.jpg'">
        <span class="pl-count">{p['count']} حلقات</span></span>
      <span class="pl-title">{esc(p['title'])}</span>
    </a>""" for p in playlists)

    shorts_strip = "".join(
        f"""<a class="short-tile" href="https://www.youtube.com/shorts/{s['id']}" target="_blank" rel="noopener" title="{esc(s['title'])}">
      <img src="https://i.ytimg.com/vi/{s['id']}/frame0.jpg" alt="" loading="lazy">
      <span class="short-t">{esc(s['title'])}</span></a>""" for s in shorts[:12])

    articles_home = ""
    if ARTICLES:
        cards = "".join(
            f"""<article class="card read-card">
  <a class="thumb" href="read/{a['id']}.html"><img src="https://i.ytimg.com/vi/{a['id']}/hqdefault.jpg" alt="" loading="lazy"><span class="dur">{a.get('minutes','')} د قراءة</span></a>
  <div class="card-body"><span class="chip chip-read">مادة مقروءة</span>
    <h3 class="card-title"><a href="read/{a['id']}.html">{esc(a['title'])}</a></h3>
    <p class="read-ex">{esc(a.get('excerpt',''))}</p>
    <p class="meta"><span>{esc(fmt_date(a.get('date','')))}</span></p>
  </div>
</article>""" for a in ARTICLES[:3])
        articles_home = f"""<section class="wrap">
  <div class="sec-head"><h2>اقرأ</h2><a class="more" href="read.html">كل المقالات ←</a></div>
  <p class="muted read-lead">حلقات مكتوبة تقرأها في دقايق: نفس كلام الحلقة، منظّم بعناوين وفقرات.</p>
  <div class="grid">{cards}</div>
</section>"""

    home_body = f"""
{hero}
{feat_html}
<section class="wrap">
  <div class="sec-head"><h2>أحدث الحلقات</h2><a class="more" href="episodes.html">كل الحلقات ←</a></div>
  <div class="grid">{latest_html}</div>
</section>
{articles_home}
<section class="wrap">
  <div class="sec-head"><h2>قوائم التشغيل</h2><a class="more" href="playlists.html">كل القوائم ←</a></div>
  <div class="pl-grid">{pl_tiles}</div>
</section>
<section class="wrap">
  <div class="sec-head"><h2>شورتس</h2><a class="more" href="shorts.html">كل الشورتس ←</a></div>
  <div class="short-grid">{shorts_strip}</div>
</section>
<section class="wrap">
  <div class="about-strip">
    <h2>عن القناة</h2>
    <p>{esc(CHANNEL['desc'])}</p>
    <p class="muted">يوتيوب: {esc(CHANNEL['subs'])} مشترك · {CHANNEL['video_count']} فيديو · <a href="{CHANNEL['url']}" target="_blank" rel="noopener">{esc(CHANNEL['handle'])}</a></p>
  </div>
</section>"""

    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(
        page("الضلع الثالث — محمود صلاح | أرشيف الحلقات",
             "أرشيف حلقات وقوائم تشغيل قناة الضلع الثالث — محمود صلاح عن الذكاء الاصطناعي والتقنية والاقتصاد.",
             home_body, 0, "home"))

    # ---------------------------------------------------------------- episodes list
    slim = [{"id": v["id"], "t": v["title"], "d": v["published"], "s": v["duration"], "v": v["views"],
             "p": v["playlists"], "x": v["summary"]} for v in videos]
    eps_body = f"""
<section class="wrap page-head">
  <h1>كل الحلقات</h1>
  <p class="muted">{len(videos)} حلقة طويلة، من الأحدث للأقدم. ابحث بالكلمة أو صفّي حسب قائمة التشغيل.</p>
  <div class="filters">
    <input id="q" class="search" type="search" placeholder="ابحث في عناوين الحلقات وملخصاتها…" aria-label="بحث">
    <select id="pl" class="select" aria-label="قائمة التشغيل">
      <option value="">كل القوائم</option>
      {"".join(f'<option value="{p["id"]}">{esc(p["title"])}</option>' for p in playlists)}
    </select>
    <select id="sort" class="select" aria-label="الترتيب">
      <option value="new">الأحدث</option>
      <option value="old">الأقدم</option>
      <option value="views">الأكثر مشاهدة</option>
    </select>
  </div>
  <p class="count" id="count"></p>
  <div class="grid" id="ep-grid"></div>
</section>
<script>window.__EPS__={json.dumps(slim, ensure_ascii=False)};</script>"""

    open(os.path.join(OUT, "episodes.html"), "w", encoding="utf-8").write(
        page("كل الحلقات — الضلع الثالث", "كل حلقات قناة الضلع الثالث مرتبة وقابلة للبحث والتصفية.",
             eps_body, 0, "episodes"))

    # ---------------------------------------------------------------- playlists
    pl_cards = "".join(
        f"""<article class="card pl-card">
  <a class="pl-cover big" href="p/{p['id']}.html">
    <img src="{esc(p['cover'])}" alt="" loading="lazy" onerror="this.src='https://i.ytimg.com/vi/{p['entries'][0]['id'] if p['entries'] else ''}/hqdefault.jpg'">
  </a>
  <div class="card-body">
    <h3 class="card-title"><a href="p/{p['id']}.html">{esc(p['title'])}</a></h3>
    <p class="meta"><span>{p['count']} حلقات</span><span class="dot"></span><span>{fmt_dur(p['seconds'])} إجمالًا</span></p>
  </div>
</article>""" for p in playlists)

    open(os.path.join(OUT, "playlists.html"), "w", encoding="utf-8").write(
        page("قوائم التشغيل — الضلع الثالث",
             f"{len(playlists)} قائمة تشغيل من قناة الضلع الثالث: الذكاء الاصطناعي، الاقتصاد، الطاقة، التاريخ، البودكاست.",
             f'<section class="wrap page-head"><h1>قوائم التشغيل</h1>'
             f'<p class="muted">{len(playlists)} قائمة تجمع الحلقات في مسارات موضوعية.</p></section>'
             f'<section class="wrap"><div class="grid">{pl_cards}</div></section>', 0, "playlists"))

    # ---------------------------------------------------------------- each playlist
    for p in playlists:
        rows = "".join(
            f"""<a class="row" href="../e/{e['id']}.html">
      <span class="row-thumb"><img src="https://i.ytimg.com/vi/{e['id']}/mqdefault.jpg" alt="" loading="lazy"><span class="dur">{esc(fmt_dur(e.get('duration') or 0))}</span></span>
      <span class="row-txt"><b>{esc(e.get('title') or '')}</b><i>{fmt_num(e.get('view_count') or 0)} مشاهدة</i></span>
      <span class="row-play" aria-hidden="true"><svg viewBox="0 0 24 24" width="16" height="16"><path fill="currentColor" d="M8 5v14l11-7z"/></svg></span>
    </a>""" for e in p["entries"])
        body = f"""
<section class="wrap page-head pl-head">
  <a class="back" href="../playlists.html">→ كل القوائم</a>
  <div class="pl-head-in">
    <img class="pl-head-cover" src="{esc(p['cover'])}" alt="" onerror="this.src='https://i.ytimg.com/vi/{p['entries'][0]['id'] if p['entries'] else ''}/hqdefault.jpg'">
    <div>
      <span class="eyebrow">قائمة تشغيل</span>
      <h1>{esc(p['title'])}</h1>
      <p class="meta"><span>{p['count']} حلقات</span><span class="dot"></span><span>{fmt_dur(p['seconds'])}</span></p>
      <a class="btn btn-ghost" href="https://www.youtube.com/playlist?list={p['id']}" target="_blank" rel="noopener">افتح على يوتيوب</a>
    </div>
  </div>
</section>
<section class="wrap"><div class="rows">{rows}</div></section>"""
        open(os.path.join(OUT, "p", f"{p['id']}.html"), "w", encoding="utf-8").write(
            page(f"{p['title']} — الضلع الثالث", f"قائمة {p['title']}: {p['count']} حلقات من قناة الضلع الثالث.",
                 body, 1, "playlists"))

    # ---------------------------------------------------------------- each episode
    for v in videos:
        related = []
        for pid in v["playlists"]:
            for e in pls_by_id[pid]["entries"]:
                if e["id"] != v["id"] and e["id"] not in {r["id"] for r in related}:
                    related.append(e)
        rel_html = "".join(
            f"""<a class="row" href="../e/{r['id']}.html">
      <span class="row-thumb"><img src="https://i.ytimg.com/vi/{r['id']}/mqdefault.jpg" alt="" loading="lazy"></span>
      <span class="row-txt"><b>{esc(r.get('title') or '')}</b></span></a>""" for r in related[:8])
        chips = "".join(f'<a class="chip" href="../p/{pid}.html">{esc(pls_by_id[pid]["title"])}</a>' for pid in v["playlists"])
        if v["id"] in ART_BY_ID:
            chips = f'<a class="chip chip-read" href="../read/{v["id"]}.html">اقرأ المادة المكتوبة</a>' + chips
        desc_html = render_blocks(v["blocks"]) if v["has_body"] else \
            '<p class="muted">لا يوجد وصف مكتوب لهذه الحلقة على يوتيوب.</p>'
        body = f"""
<section class="wrap page-head ep-head">
  <a class="back" href="../episodes.html">→ كل الحلقات</a>
  <h1>{esc(v['title'])}</h1>
  <p class="meta"><span>{esc(fmt_date(v['published']))}</span><span class="dot"></span><span>{fmt_num(v['views'])} مشاهدة</span><span class="dot"></span><span>{esc(v['duration_txt'])}</span></p>
  <div class="chips">{chips}</div>
</section>
<section class="wrap player-wrap">
  <div class="player"><iframe id="player" src="https://www.youtube-nocookie.com/embed/{v['id']}?rel=0&amp;playsinline=1" title="{esc(v['title'])}" loading="lazy" referrerpolicy="strict-origin-when-cross-origin" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen></iframe></div>
  <p class="player-note">لو المشغّل مشتغلش عندك، <a href="https://www.youtube.com/watch?v={v['id']}" target="_blank" rel="noopener">افتح الحلقة على يوتيوب</a>.</p>
</section>
<section class="wrap ep-body">
  <div class="desc">
    {desc_html}
    <p class="yt-link"><a class="btn btn-ghost" href="https://www.youtube.com/watch?v={v['id']}" target="_blank" rel="noopener">شاهد على يوتيوب</a></p>
  </div>
  {"<aside class='related'><h2>من نفس القائمة</h2>" + rel_html + "</aside>" if rel_html else ""}
</section>"""

        open(os.path.join(OUT, "e", f"{v['id']}.html"), "w", encoding="utf-8").write(
            page(f"{v['title']} — الضلع الثالث",
                 v["summary"] or f"حلقة من قناة الضلع الثالث: {v['title']}",
                 body, 1, "episodes", og=f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg"))

    # ---------------------------------------------------------------- shorts
    tiles = "".join(
        f"""<a class="short-tile tall" href="https://www.youtube.com/shorts/{s['id']}" target="_blank" rel="noopener">
      <img src="https://i.ytimg.com/vi/{s['id']}/frame0.jpg" alt="" loading="lazy">
      <span class="short-t">{esc(s['title'])}</span></a>""" for s in shorts)
    open(os.path.join(OUT, "shorts.html"), "w", encoding="utf-8").write(
        page("شورتس — الضلع الثالث", f"{len(shorts)} مقطعًا قصيرًا من قناة الضلع الثالث.",
             f'<section class="wrap page-head"><h1>شورتس</h1>'
             f'<p class="muted">{len(shorts)} مقطعًا قصيرًا من القناة. كل مقطع يفتح على يوتيوب.</p></section>'
             f'<section class="wrap"><div class="short-grid all">{tiles}</div></section>', 0, "shorts"))

    # ---------------------------------------------------------------- about
    open(os.path.join(OUT, "about.html"), "w", encoding="utf-8").write(
        page("عن القناة — الضلع الثالث",
             "تعريف بقناة الضلع الثالث — محمود صلاح وأرقامها ووصفها.",
             f"""
<section class="wrap page-head"><h1>عن القناة</h1></section>
<section class="wrap about-grid">
  <div class="about-card">
    <img class="about-avatar" src="assets/avatar.jpg" alt="شعار القناة">
    <h2>الضلع الثالث</h2>
    <p class="muted">محمود صلاح · {esc(CHANNEL['handle'])}</p>
    <div class="stats small">
      <div class="stat"><b>{esc(CHANNEL['subs'])}</b><span>مشترك</span></div>
      <div class="stat"><b>{CHANNEL['video_count']}</b><span>فيديو على يوتيوب</span></div>
    </div>
    <a class="btn btn-primary" href="{CHANNEL['url']}" target="_blank" rel="noopener">افتح القناة على يوتيوب</a>
  </div>
  <div class="about-text">
    <h2>وصف القناة</h2>
    <blockquote>{esc(CHANNEL['desc'])}</blockquote>
    <h2>إيه اللي في الموقع ده</h2>
    <p>الموقع يجمع {len(videos)} حلقة طويلة و{len(shorts)} مقطعًا قصيرًا في {len(playlists)} قائمة تشغيل، بترتيب زمني وبحث وتصفية. كل حلقة بصفحة فيها المشغّل ووصف الحلقة الأصلي كما كتبه صاحب القناة، مع الفصول والمصادر والتصحيحات المنشورة مع الحلقة.</p>
    <p class="muted">المحتوى منشور من يوتيوب، والحقوق لأصحاب قناة «الضلع الثالث». الموقع أرشيف للوصول والبحث، ولا يضيف محتوى من عنده.</p>
  </div>
</section>""", 0, "about"))

    # ---------------------------------------------------------------- read
    if ARTICLES:
        rcards = "".join(
            f"""<article class="card read-card">
  <a class="thumb" href="read/{a['id']}.html"><img src="https://i.ytimg.com/vi/{a['id']}/hqdefault.jpg" alt="" loading="lazy"><span class="dur">{a.get('minutes','')} د قراءة</span></a>
  <div class="card-body"><span class="chip chip-read">مادة مقروءة</span>
    <h3 class="card-title"><a href="read/{a['id']}.html">{esc(a['title'])}</a></h3>
    <p class="read-ex">{esc(a.get('excerpt',''))}</p>
    <p class="meta"><span>{esc(fmt_date(a.get('date','')))}</span></p>
  </div>
</article>""" for a in ARTICLES)
        read_body = f"""
<section class="wrap page-head">
  <h1>اقرأ</h1>
  <p class="muted">حلقات القناة في صورة مكتوبة: نفس كلام الحلقة، مقسّم بعناوين فرعية وفقرات، بعد تصحيح أخطاء التفريغ الآلي — من غير إضافة محتوى من عندنا.</p>
  <p class="read-note">{esc(ART.get('note',''))}</p>
</section>
<section class="wrap"><div class="grid">{rcards}</div></section>"""
        open(os.path.join(OUT, "read.html"), "w", encoding="utf-8").write(
            page("اقرأ — الضلع الثالث", "حلقات قناة الضلع الثالث في صورة مكتوبة قابلة للقراءة.",
                 read_body, 0, "read"))

        os.makedirs(os.path.join(OUT, "read"), exist_ok=True)
        for a in ARTICLES:
            v = next((x for x in videos if x["id"] == a["id"]), None)
            ep = f'<a class="btn btn-ghost" href="../e/{a["id"]}.html">صفحة الحلقة</a>' if v else ""
            body = f"""
<section class="wrap page-head art-head">
  <a class="back" href="../read.html">→ كل المقالات</a>
  <span class="eyebrow">مادة مقروءة</span>
  <h1>{esc(a['title'])}</h1>
  <p class="art-sub">{esc(a.get('subtitle',''))}</p>
  <p class="meta"><span>{esc(fmt_date(a.get('date','')))}</span><span class="dot"></span><span>{a.get('minutes','')} دقايق قراءة</span></p>
  <div class="chips">{ep}<a class="btn btn-ghost" href="https://www.youtube.com/watch?v={a['id']}" target="_blank" rel="noopener">شاهد الحلقة</a></div>
</section>
<section class="wrap"><article class="article">{a['html']}</article>
  <p class="read-note art-foot">{esc(ART.get('note',''))}</p>
</section>"""
            open(os.path.join(OUT, "read", f"{a['id']}.html"), "w", encoding="utf-8").write(
                page(f"{a['title']} — الضلع الثالث", a.get("excerpt") or a["title"], body, 1, "read",
                     og=f"https://i.ytimg.com/vi/{a['id']}/hqdefault.jpg"))

    # ---------------------------------------------------------------- extras
    urls = ["index.html", "episodes.html", "playlists.html", "shorts.html", "about.html"]
    if ARTICLES:
        urls.append("read.html")
        urls += [f"read/{a['id']}.html" for a in ARTICLES]
    urls += [f"e/{v['id']}.html" for v in videos]
    urls += [f"p/{p['id']}.html" for p in playlists]
    site = "https://mahmoud2590698-gif.github.io/eldel3-eltalet/"
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"<url><loc>{site}{u}</loc></url>")
    sm.append("</urlset>")
    open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm))
    open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8").write(
        f"User-agent: *\nAllow: /\nSitemap: {site}sitemap.xml\n")
    open(os.path.join(OUT, ".nojekyll"), "w").write("")
    shutil.copy(os.path.join(OUT, "index.html"), os.path.join(OUT, "404.html"))

    print(f"videos={len(videos)} playlists={len(playlists)} shorts={len(shorts)} hours={hours} views={total_views}")


if __name__ == "__main__":
    main()
