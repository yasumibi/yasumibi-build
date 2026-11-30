"""全ページに構造化データ（JSON-LD）を入れる。サイトを作ったあと、add_analytics.py の前に動かす。

・BreadcrumbList：ページのパンくず（nav.crumb）から作る。検索結果に「ホーム › 熱海 › 宿名」のように出やすくなる
・ItemList     ：宿の一覧（ol.rl の宿名リンク）があるページだけ。上位50軒まで
・Hotel        ：宿ページだけ。宿名・URL・写真・場所（緯度経度）・エリア。★・料金は入れない（2026/11/30 外部点検の指摘④）
・WebSite＋Organization：トップだけ。同じ名前の歌手と区別してもらうため、別名とSNS（sameAs）を入れる（2026/11/23）
・見た目は変わらない。何度動かしても同じ結果（前に入れたものは入れ替える）
・宿の★（楽天の口コミ）は入れない（Googleの決まりで、よそのサイトの評価は構造化データに使えないため）
"""
import html, json, os, re, sys
from urllib.parse import urljoin, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("YB_OUT") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "yasumibi-site")
SITE = "https://yasumibi.com/"
MARK_S, MARK_E = "<!--yb-jsonld-->", "<!--/yb-jsonld-->"
OLD = re.compile(re.escape(MARK_S) + r".*?" + re.escape(MARK_E) + r"\n?", re.S)
TAG = re.compile(r"<[^>]+>")


def text(s):
    return html.unescape(TAG.sub("", s)).strip()


def crumbs(page, url):
    m = re.search(r'<nav class="crumb"[^>]*>(.*?)</nav>', page, re.S)
    if not m: return None
    items = []
    for a in re.finditer(r'<a [^>]*href="([^"]*)"[^>]*>(.*?)</a>|<(?:b|span)(?: [^>]*)?>([^<]+)</(?:b|span)>', m.group(1), re.S):
        if a.group(1) is not None:
            items.append((text(a.group(2)), urljoin(url, html.unescape(a.group(1)))))
        else:
            t = text(a.group(3))
            if t and t not in ("›", ">"): items.append((t, url))
    items = [(n, u.split("#")[0]) for n, u in items if n]
    if items and items[-1][1] != url: items[-1] = (items[-1][0], url)   # 最後の項目はこのページ（タグ×エリア・特集で、最後の地名をエリアへのリンクにしているため）
    seen, uniq = set(), []
    for n, u in items:   # 同じURLが2回出るとき（例：「エリア」がトップへのリンク）は、あとのほうを外す
        if u in seen: continue
        seen.add(u); uniq.append((n, u))
    items = uniq
    if len(items) < 2: return None
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


CRUMB = re.compile(r'(<nav class="crumb"[^>]*>)(.*?)(</nav>)', re.S)
PART = re.compile(r'<a\b[^>]*>.*?</a>|<(b|span)\b[^>]*>(.*?)</\1>', re.S)


def crumb_list(page, url):
    """パンくずを、順番のあるリスト（ol）にする。区切りの「›」はCSSで出す（読み上げでは読まない）。
    最後が今いるページ（リンクでない）なら、自分へのリンクにして aria-current="page" を付ける（2026/11/18。Modern Web Guidance「breadcrumbs」）。
    見た目は変えない（中の b・span はそのまま残す）。"""
    def one(m):
        if "<ol" in m.group(2): return m.group(0)
        items = []
        for x in PART.finditer(m.group(2)):
            if x.group(1) and text(x.group(2)) in ("›", ">", ""): continue   # 区切り
            items.append(x.group(0))
        if len(items) < 2: return m.group(0)
        last = items[-1]
        if not last.startswith("<a"):
            items[-1] = f'<a href="{html.escape(urlparse(url).path, quote=True)}" aria-current="page">{last}</a>'
        return m.group(1) + "<ol>" + "".join(f"<li>{i}</li>" for i in items) + "</ol>" + m.group(3)
    return CRUMB.sub(one, page, count=1)


def itemlist(page, url):
    m = re.search(r'<ol class="rl[^"]*">(.*?)</ol>', page, re.S)
    if not m: return None
    seen, items = set(), []
    for a in re.finditer(r'<a class="rn" href="([^"]*hotels/[^"]+)">(.*?)</a>', m.group(1), re.S):
        u = urljoin(url, html.unescape(a.group(1)))
        if u in seen: continue
        seen.add(u); items.append((text(a.group(2)), u))
        if len(items) >= 50: break
    if len(items) < 2: return None
    return {"@context": "https://schema.org", "@type": "ItemList", "numberOfItems": len(items),
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "url": u} for i, (n, u) in enumerate(items)]}


try:
    _INFO = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "hotel_info_20261021.json")))["hotels"]
except Exception:
    _INFO = {}


def hotel_ld(page, url, crumb):
    """宿ページ：Hotel。楽天の口コミ（★）はよそのサイトの評価なので入れない。料金も日で変わるので入れない"""
    m = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
    if not m: return None
    d = {"@context": "https://schema.org", "@type": "Hotel", "name": text(m.group(1)), "url": url}
    im = re.search(r'<img [^>]*fetchpriority="high"[^>]*>', page)
    if im:
        src = re.search(r'\bsrc="([^"]+)"', im.group(0)); hi = re.search(r'data-hi="([^"]+)"', im.group(0))
        u = html.unescape((hi or src).group(1)) if (hi or src) else ""
        if u.startswith("http"): d["image"] = u
    no = re.search(r'"no":(\d+)', page)
    inf = _INFO.get(no.group(1), {}) if no else {}
    if inf.get("lat") and inf.get("lng"):
        d["geo"] = {"@type": "GeoCoordinates", "latitude": inf["lat"], "longitude": inf["lng"]}
    if crumb and len(crumb["itemListElement"]) >= 3:   # ホーム › エリア › ◯◯ › 宿
        a = crumb["itemListElement"][-2]
        d["containedInPlace"] = {"@type": "Place", "name": a["name"], "url": a["item"]}
    return d


SITE_ID = SITE + "#website"
ORG_ID = SITE + "#organization"
SITE_LD = {"@context": "https://schema.org", "@graph": [
    {"@type": "WebSite", "@id": SITE_ID, "name": "YASUMIBI", "alternateName": ["神日カレンダー", "やすみび"],
     "url": SITE, "inLanguage": "ja", "publisher": {"@id": ORG_ID},
     "description": "温泉宿・ホテルがいちばん安い日（神日）がわかる旅行サイト。楽天トラベルの口コミ★4.3以上の宿だけを、条件をそろえて毎日比べる。"},
    {"@type": "Organization", "@id": ORG_ID, "name": "YASUMIBI", "alternateName": ["神日カレンダー", "やすみび"], "url": SITE,
     "logo": {"@type": "ImageObject", "url": SITE + "assets/img/icon-512.png", "width": 512, "height": 512},
     "sameAs": ["https://www.instagram.com/yasumibi.travel/", "https://www.tiktok.com/@yasumibi.travel"]},
]}


def main():
    n = nb = ni = nh = 0
    for root, dirs, files in os.walk(OUT):
        dirs[:] = [d for d in dirs if d not in (".git", "assets")]
        for f in files:
            if f != "index.html": continue
            p = os.path.join(root, f)
            rel = os.path.relpath(root, OUT).replace(os.sep, "/")
            url = SITE if rel == "." else SITE + rel + "/"
            s = open(p, encoding="utf-8").read()
            if 'name="robots" content="noindex' in s: continue
            s0 = OLD.sub("", s)
            cb = crumbs(s0, url)
            blocks = [b for b in (cb, itemlist(s0, url)) if b]
            if rel.startswith("hotels/") and rel.count("/") == 1:
                hl = hotel_ld(s0, url, cb)
                if hl: blocks.append(hl); nh += 1
            if url == SITE: blocks.insert(0, SITE_LD)   # トップ：サイト名・運営・SNS
            if not blocks:
                s0 = crumb_list(s0, url)
                if s0 != s: open(p, "w", encoding="utf-8").write(s0)
                continue
            nb += any(b.get("@type") == "BreadcrumbList" for b in blocks); ni += any(b.get("@type") == "ItemList" for b in blocks)
            js = "".join('<script type="application/ld+json">' + json.dumps(b, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>"
                         for b in blocks)   # 文字の中の </script> で切れないように、JSONの中だけ </ を逃がす
            s1 = crumb_list(s0.replace("</head>", f"{MARK_S}{js}{MARK_E}\n</head>", 1), url)
            if s1 != s: open(p, "w", encoding="utf-8").write(s1)
            n += 1
    print(f"構造化データ：{n}ページ（パンくず {nb}・宿の一覧 {ni}・宿 {nh}）")


if __name__ == "__main__":
    main()
