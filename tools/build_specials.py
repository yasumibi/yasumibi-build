"""特集（/features/<slug>/）。エリアごとに切り口を変えた7本。料金データから毎日自動で作り直す。

 hakone-5man     2人で5万円前後の箱根の宿（★の高い順）（予算固定 → ★の高い順）
 hakone-10man    箱根の10万円の宿が安くなる日（高級宿の値下がり幅）
 atami-5man      熱海の宿、金曜泊がいちばん安い日（金曜泊だけ）
 atami-10man     熱海の海が見える宿の神日（宿の紹介文・設備に海の眺めがある宿）
 kusatsu-winter  冬の草津の宿がいちばん安い週（12〜3月を週ごとに）
 yufuin-2haku    由布院で2泊の合計が安い日（連泊の合計がいちばん安い2日）
 beppu-1man      1人1万円台で泊まれる別府の宿（1人あたり2万円未満）
"""
import os, re, sys, json, html, hashlib, datetime as dt, statistics, urllib.parse, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import img_v, bk_attr, cover_img, osu_points, room_img
from common import is_b, plan_s, plan_l, COND_PLAN, usual_price, is_hc, HC_MIN
from common import site_header, tabbar, footer, og_meta, OUT, DATA, AREA_JA, HOTELS, PRH, ASOF, TODAY, WINDOW_START, WINDOW_END, KY, KM

AFF = "589faade.b97f81b7.589faadf.010fa421"
INFO = json.load(open(f"{DATA}/hotel_info_20261021.json"))["hotels"]
DET = {}; MEAL = {}; ROOMS = {}; FAC = {}
# 新しく足した宿は、候補調査の表（食事の評価・客室数）から補う
for _fn in sorted(os.listdir(f"{DATA}/candidates")) if os.path.isdir(f"{DATA}/candidates") else []:
    if not _fn.endswith(".tsv"): continue
    for _ln in open(f"{DATA}/candidates/{_fn}", encoding="utf-8"):
        _c = _ln.rstrip("\n").split("\t")
        if len(_c) >= 8 and _c[1].isdigit():
            try:
                if float(_c[5]): MEAL[int(_c[1])] = float(_c[5])
                if int(_c[7] or 0): ROOMS[int(_c[1])] = int(_c[7])
            except Exception: pass
for ln in open(f"{DATA}/hotel_detail_20261021.tsv", encoding="utf-8"):
    c = ln.rstrip("\n").split("\t")
    if len(c) >= 10:
        DET[int(c[0])] = c[7] + " " + c[9]; FAC[int(c[0])] = c[9]
        try: MEAL[int(c[0])] = float(c[3].split(",")[5])
        except Exception: pass
        try: ROOMS[int(c[0])] = int(c[6] or 0)
        except Exception: pass
try: CREDITS = json.load(open(f"{OUT}/assets/img/credits.json"))
except Exception: CREDITS = {}
WD = "月火水木金土日"
H = {h["no"]: h for h in HOTELS if str(h["no"]) in INFO}
built = set(os.listdir(f"{OUT}/hotels")) if os.path.isdir(f"{OUT}/hotels") else set()


def esc(s): return html.escape(str(s), quote=True)
def yen(v): return "¥{:,}".format(int(v))
def lab(d): return f"{d.month}/{d.day}({WD[d.weekday()]})"
def nyr(d): return (d.month == 12 and d.day >= 29) or (d.month == 1 and d.day <= 3)
def ver(*files):
    h = hashlib.md5()
    for f in files: h.update(open(f"{OUT}/assets/{f}", "rb").read())
    return h.hexdigest()[:8]


def nights(no):
    """これから先の、料金のある夜 [(date, price)]。年末年始は除く。"""
    src = PRH.get(str(no), {}); out = []
    d = max(TODAY + dt.timedelta(days=1), WINDOW_START)
    while d <= WINDOW_END:
        v = src.get(d.isoformat())
        if v and not nyr(d): out.append((d, int(v)))
        d += dt.timedelta(days=1)
    return out


def rk_link(no, d, n=1):
    e = d + dt.timedelta(days=n)
    u = (f"https://hotel.travel.rakuten.co.jp/hotelinfo/plan/{no}?f_nen1={d.year}&f_tuki1={d.month}&f_hi1={d.day}"
         f"&f_nen2={e.year}&f_tuki2={e.month}&f_hi2={e.day}&f_heya_su=1&f_otona_su=2")
    q = urllib.parse.quote(u, safe="")
    return f"https://hb.afl.rakuten.co.jp/hgc/{AFF}/?pc={q}&m={q}"


def fc_media(no, info, nm=""):
    """特集の宿カードの写真：宿＋客室の2枚（客室の写真がなければ宿の1枚）"""
    # 宿の写真は一覧用の幅300pxを使う。楽天の大きい写真（share/HOTEL）は2,000〜3,000px・数MBあり、スマホでは数秒たっても出ない（2026/11/19 実測）
    main = info.get("thumb") or info.get("img") or ""; rm = room_img(no)
    if not main: return ""
    fb = ""
    # 2枚目が読めなければ1枚の形にする
    rerr = ' onerror="this.closest(\'.fph\').classList.add(\'one\');this.parentNode.remove()"'
    room = (f'<figure><img src="{esc(rm)}" alt="{esc(nm + "の館内" if nm else "")}" loading="lazy" decoding="async"{rerr}></figure>' if rm else "")   # 2枚目は客室とは限らない（ロビー・風呂のこともある）ので、ラベルは付けない
    return f'<div class="fph{"" if rm else " one"}"><img src="{esc(main)}" alt="{esc(nm)}" loading="lazy" decoding="async"{fb}>{room}</div>'


def fc_osu(no):
    pts = osu_points(no)
    return f'<div class="osu"><b>おすすめ</b><ul>{"".join(f"<li>{esc(t)}</li>" for t in pts)}</ul></div>' if pts else ""


def item(i, no, big, small, sub, d, n=1):
    h = H[no]; info = INFO[str(no)]
    m = re.search(r"食事の評価 ★([\d.]+)", sub or "")
    if m and any(f"食事 {m.group(1)}" in t for t in osu_points(no)): sub = ""   # おすすめと同じ点数は重ねて出さない
    hp = f"../../hotels/{h['slug']}/" if h["slug"] in built else None
    name = f'<a class="rn" href="{hp}">{esc(h["name"])}</a>' if hp else f'<span class="rn">{esc(h["name"])}</span>'
    return f"""<li class="ri fc">
  {fc_media(no, info, h["name"])}
  <span class="rk">{i}</span>
  <div class="rb">
    {name}<span class="rm">{esc(h.get('loc',''))}｜★{h.get('avg',0):.2f}（{h.get('cnt',0):,}件）</span>
    {fc_osu(no)}
    <div class="rp"><span class="lb">{small}</span><b>{big}</b></div>{f'<div class="rs">{sub}</div>' if sub else ''}
  </div>
  <a class="rgo" href="{esc(rk_link(no, d, n))}"{bk_attr(no, d, n)} target="_blank" rel="noopener sponsored">楽天トラベルで見る</a>
</li>"""


def ol(items, n=5):
    if not items: return '<p class="rlead">条件に合う宿が、いまの料金データでは見つかりませんでした。毎日更新しています。</p>'
    more = ""
    if len(items) > n:
        more = f'<details class="rmore"><summary>{n + 1}位から見る</summary><ol class="rl">{"".join(items[n:n + 10])}</ol></details>'
    return f'<ol class="rl">{"".join(items[:n])}</ol>{more}'


def bars(rows, fmt=yen):
    """rows: [(label, value, note)]"""
    if len(rows) < 2: return ""
    lo, hi = min(r[1] for r in rows), max(r[1] for r in rows)
    out = ""
    for lb, v, note in rows:
        w = 30 + 70 * (v - lo) / (hi - lo) if hi > lo else 60
        cls = " lo" if v == lo else (" hi" if v == hi else "")
        out += f'<li class="w{cls}"><span class="wm">{esc(lb)}</span><span class="wb"><i style="width:{w:.0f}%"></i></span><b>{fmt(v)}</b></li>'
    return f'<ul class="wl">{out}</ul>'


def cover(img, alt="", sm=False):
    if not img or not os.path.exists(f"{OUT}/assets/img/{img}"): return ""
    c = CREDITS.get(img)
    cr = f'<span class="cv-cr">写真：{esc(c["artist"] or "Wikimedia Commons")}（{esc(c["license"])}・Wikimedia Commons{"・" + esc(c["edit"]) if c.get("edit") else ""}）</span>' if c else ""
    if sm: return f'<figure class="cv sm">{cover_img("../../", img, alt, wide=True)}{cr}</figure>'   # 細い写真（3:1。答えを最初の1画面に）
    return f'<figure class="cv">{cover_img("../../", img, alt)}{cr}</figure>'


def page(slug, area, img, eyebrow, h1, lead, body, note, place=None, place_href=None, title=None, desc=None, robots="index,follow", fine=None, cover_sm=False, cover_alt=None):
    base = "../../"
    v = ver("site.css"), ver("hotel.css"), ver("top.css", "otoku.css", "rank.css")
    place = place or AREA_JA[area]; place_href = place_href or f"areas/{area}/"
    title = title or f"{h1.rstrip('。')}｜{place}の特集｜YASUMIBI"
    desc = desc or (re.sub(r"<[^>]+>", "", lead).replace("|", "。") + "。★4.3以上の宿だけを、楽天トラベルの料金で毎日調べています。").replace("。。", "。")
    crumb = (f'<a href="{base}">ホーム</a><span aria-hidden="true">›</span><a href="{base}features/">特集</a>'
             f'<span aria-hidden="true">›</span><a href="{base}{place_href}">{esc(place)}</a>')
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="{robots}">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{og_meta(esc(title), esc(desc), f"features/{slug}/")}<link rel="canonical" href="https://yasumibi.com/features/{slug}/">
<link rel="stylesheet" href="{base}assets/site.css?v={v[0]}">
<link rel="stylesheet" href="{base}assets/hotel.css?v={v[1]}">
<link rel="stylesheet" href="{base}assets/top.css?v={v[2]}">
<link rel="stylesheet" href="{base}assets/otoku.css?v={v[2]}">
<link rel="stylesheet" href="{base}assets/rank.css?v={v[2]}">
<link rel="icon" href="{base}assets/img/favicon-48.png" sizes="48x48" type="image/png"><link rel="icon" href="{base}assets/img/favicon-192.png" sizes="192x192" type="image/png">
<link rel="apple-touch-icon" href="{base}assets/img/apple-touch-icon.png">\n<link rel="manifest" href="{base}manifest.webmanifest">\n<meta name="theme-color" content="#ffffff">\n<meta name="apple-mobile-web-app-title" content="YASUMIBI">
</head>
<body class="app top2 otk">
{site_header(base, "features")}
<main class="gin ok rkp sp">
  <nav class="crumb" aria-label="現在地">{crumb}</nav>
  {cover(img, cover_alt if cover_alt is not None else ("" if "全国" in place else f"{place}の風景"), cover_sm)}
  <header class="ok-hd"><p class="sp-eb">特集｜{esc(eyebrow)}</p><h1>{esc(h1)}</h1>{lines(lead, "ld")}</header>
  {body}
  <a class="c-apply" href="{base}{place_href}">{esc(place)}のほかのランキングを見る</a>
  {fine if fine is not None else ('<ul class="fine cond">' + sentences("★4.3以上＝楽天トラベルの口コミ評価4.3以上（口コミ50件以上。ハイクラスは20件以上・★4.6以上）。" + note + f"大人2名・1室・{plan_l(area)}の最安プラン（2名合計・税込）。料金は楽天トラベルの{esc(ASOF)}時点・毎日更新。差や割合は、宿ごとの値の真ん中（中央値）で比べています。年末年始（12/29〜1/3）は除いています。宿の写真：楽天トラベル。") + '</ul>')}
</main>
""" + footer(base) + tabbar(base, "") + "</body></html>\n"


def lines(t, cls="rlead"):
    """「|」で区切った文は箇条書きにする（長い文は読みにくいので。2026/11/17）"""
    if "|" not in t: return f'<p class="{cls}">{t}</p>'
    return f'<ul class="{cls} ls">' + "".join(f"<li>{x}</li>" for x in t.split("|")) + "</ul>"


def sentences(t):
    """注記（。で区切った文）を箇条書きにする"""
    xs = [x for x in re.split(r"(?<=。)", t) if x.strip()]
    return "".join(f"<li>{x.rstrip('。')}</li>" for x in xs)


def sec(title, lead, inner, quip=""):
    q = ""   # 1位の宿をくり返す一言はやめた（文字を減らす。2026/11/12）。統計の一言（中央値の差など）は lead に入れる
    cls = "rsec when" if 'class="wl"' in inner else "rsec"
    return f'<section class="{cls}"><h2>{title}</h2>{lines(lead)}{q}{inner}</section>'


def area_nos(a): return [no for no, h in H.items() if h["area"] == a]


def write(slug, s):
    # 季節の特集など、期間が過ぎて宿の一覧が1つも出せないページは、検索に出さない（サイトマップからも外れる）。料金が戻れば自動で戻る
    if '<ol class="rl">' not in s and slug not in ("yasui-jiki",): s = s.replace('<meta name="robots" content="index,follow">', '<meta name="robots" content="noindex,follow">')
    os.makedirs(f"{OUT}/features/{slug}", exist_ok=True)
    open(f"{OUT}/features/{slug}/index.html", "w", encoding="utf-8").write(s)


made = []

# 1. 箱根・同じ5万円で、いちばん良い宿
rows = []
for no in area_nos("hakone"):
    ns = [x for x in nights(no) if 40000 <= x[1] <= 55000]
    if ns:
        d, v = min(ns, key=lambda x: (x[1], x[0]))
        rows.append((H[no]["avg"], H[no]["cnt"], no, d, v, len(ns)))
rows.sort(key=lambda r: (-r[0], -r[1]))
its = [item(i + 1, no, yen(v), f"いちばん安い日 {lab(d)}", f"5万円台で泊まれる日 {k}日", d) for i, (a, c, no, d, v, k) in enumerate(rows)]
q = f"1位の{esc(H[rows[0][2]]['name'])}は★{rows[0][0]:.2f}です。" if rows else ""
write("hakone-5man", page("hakone-5man", "hakone", "hakone-fuji-ship.jpg", "箱根・2人で5万円",
      "2人で5万円前後の箱根の宿（★の高い順）", "予算は2人で4〜5.5万円に固定。その中で、口コミの★がいちばん高い宿から並べました。",
      sec("口コミ★が高い順", "この先の半年で、2人4〜5.5万円の日がある宿だけ。", ol(its), q), "期間はこの先の半年。"))
made.append("hakone-5man")

# 2. 箱根・10万円の宿が、手の届く日
rows = []
for no in area_nos("hakone"):
    ns = nights(no)
    if len(ns) < 10: continue
    hi = max(ns, key=lambda x: x[1]); lo = min(ns, key=lambda x: (x[1], x[0]))
    if hi[1] >= 90000 and hi[1] > lo[1]:
        rows.append((1 - lo[1] / hi[1], no, hi, lo))
rows.sort(key=lambda r: -r[0])
its = [item(i + 1, no, yen(lo[1]), f"神日 {lab(lo[0])}", f"いちばん高い日（{lab(hi[0])}・{yen(hi[1])}）より <b>{hi[1] - lo[1]:,}円安い</b>", lo[0])
       for i, (p, no, hi, lo) in enumerate(rows)]
q = (f"1位の{esc(H[rows[0][1]]['name'])}は、同じ宿でも{rows[0][2][1] - rows[0][3][1]:,}円の差があります。" if rows else "")
write("hakone-10man", page("hakone-10man", "hakone", "hakone-torii.jpg", "箱根・2人で10万円の宿",
      "箱根の10万円の宿が安くなる日", "いちばん高い日が2人で9万円を超える宿だけ。その宿がいちばん下がる日と、下がり幅を並べました。",
      sec("値下がり幅の大きい順", "この先の半年で、いちばん高い日と神日の差。", ol(its), q), "期間はこの先の半年。"))
made.append("hakone-10man")

# 3. 熱海・熱海の宿、金曜泊がいちばん安い日
fri = {}
rows = []
for no in area_nos("atami"):
    ns = [x for x in nights(no) if x[0].weekday() == 4]
    for d, v in ns: fri.setdefault(d, []).append(v)
    if ns:
        d, v = min(ns, key=lambda x: (x[1], x[0]))
        sat = [x[1] for x in nights(no) if x[0].weekday() == 5]
        rows.append((v, no, d, round(statistics.mean(sat)) if sat else 0))
rows.sort(key=lambda r: r[0])
fr = [(lab(d), statistics.median(v), "") for d, v in sorted(fri.items()) if len(v) >= 5][:12]
its = [item(i + 1, no, yen(v), f"いちばん安い金曜 {lab(d)}", (f"土曜泊の平均より <b>{sa - v:,}円安い</b>" if sa > v else "土曜泊とほぼ同じ料金"), d)
       for i, (v, no, d, sa) in enumerate(rows)]
best = min(fr, key=lambda r: r[1]) if fr else None
body = ""
if fr: body += sec("金曜泊の料金", f"熱海の宿の、金曜泊の料金|いちばん安いのは<b>{best[0]}</b>", bars(fr))
body += sec("金曜泊が安い宿", "仕事終わりに出発して、土曜はゆっくり。金曜泊がいちばん安い日を宿ごとに。", ol(its),
            f"1位は{esc(H[rows[0][1]]['name'])}。金曜泊なら{yen(rows[0][0])}です。" if rows else "")
write("atami-5man", page("atami-5man", "atami", "atami-panorama.jpg", "熱海・金曜泊", "熱海の宿、金曜泊がいちばん安い日",
      "東京から新幹線で約40分。仕事のあとに行ける熱海で、金曜泊がいちばん安い日を探しました。", body, "金曜泊のみ。"))
made.append("atami-5man")

# 4. 熱海・熱海の海が見える宿の神日
SEA = ("オーシャンビュー", "海一望", "海を一望", "海が見え", "海を望", "相模湾", "海を見渡", "全室オーシャン", "海側", "海の見える", "初島")
rows = []
for no in area_nos("atami"):
    t = DET.get(no, "")
    if not any(k in t for k in SEA): continue
    ns = [x for x in nights(no) if x[0].year == KY and x[0].month == KM] or nights(no)
    if ns:
        d, v = min(ns, key=lambda x: (x[1], x[0]))
        rows.append((H[no]["avg"], no, d, v))
rows.sort(key=lambda r: -r[0])
its = [item(i + 1, no, yen(v), f"{KM}月の神日 {lab(d)}", "宿の紹介文に、海の眺めあり", d) for i, (a, no, d, v) in enumerate(rows)]
write("atami-10man", page("atami-10man", "atami", "atami-panorama.jpg", "熱海・海が見える宿", "熱海の海が見える宿の神日",
      f"宿の紹介文や設備に「オーシャンビュー」「相模湾一望」などの言葉がある宿だけ。★の高い順に、{KM}月の神日を並べました。",
      sec("口コミ★が高い順", "特別な一泊こそ、安い日に。", ol(its, 6), f"{len(rows)}軒とも、海の見える宿です。" if rows else ""),
      "「海が見える」は楽天トラベルの宿の紹介文・設備情報をもとにしています。部屋によって眺めは異なります。"))
made.append("atami-10man")

# 5. 草津・冬の草津の宿がいちばん安い週
weeks = {}
per = {}
for no in area_nos("kusatsu"):
    for d, v in nights(no):
        if d.month in (12, 1, 2, 3):
            wk = d - dt.timedelta(days=d.weekday())
            weeks.setdefault(wk, {}).setdefault(no, []).append(v)
wr = []
for wk in sorted(weeks):
    mins = [min(v) for v in weeks[wk].values()]
    if len(mins) >= 5: wr.append((wk, statistics.median(mins)))
body = ""
if wr:
    bw = min(wr, key=lambda r: r[1])[0]
    body += sec("週ごとの料金", f"12〜3月の、週ごとの料金|いちばん安いのは<b>{bw.month}/{bw.day}からの週</b>",
                bars([(f"{w.month}/{w.day}〜", v, "") for w, v in wr]))
    rows = []
    for no, vs in weeks[bw].items():
        ds = [(d, v) for d, v in nights(no) if bw <= d < bw + dt.timedelta(days=7)]
        if ds:
            d, v = min(ds, key=lambda x: (x[1], x[0])); rows.append((v, no, d))
    rows.sort()
    its = [item(i + 1, no, yen(v), f"{bw.month}/{bw.day}からの週の神日 {lab(d)}", "", d) for i, (v, no, d) in enumerate(rows)]
    body += sec("その週に泊まるなら", "いちばん安い週の、宿ごとの神日。", ol(its))
write("kusatsu-winter", page("kusatsu-winter", "kusatsu", "kusatsu-yubatake.jpg", "草津・冬", "冬の草津の宿がいちばん安い週",
      "12〜3月の草津の宿の料金を、週ごとに比べました。", body, "12〜3月のうち、料金データのある期間。"))
made.append("kusatsu-winter")

# 6. 由布院・2泊するならこの2日。
rows = []
for no in area_nos("yufuin"):
    ns = dict(nights(no)); best = None; frisat = None
    for d, v in ns.items():
        n2 = ns.get(d + dt.timedelta(days=1))
        if not n2: continue
        tot = v + n2
        if best is None or tot < best[0]: best = (tot, d)
        if d.weekday() == 4 and (frisat is None or tot < frisat): frisat = tot
    if best: rows.append((best[0], no, best[1], frisat))
rows.sort()
its = [item(i + 1, no, yen(t), f"{lab(d)}〜2泊（2名合計）", (f"金・土の2泊より <b>{fs - t:,}円安い</b>" if fs and fs > t else ""), d, 2)
       for i, (t, no, d, fs) in enumerate(rows)]
q = ""
if rows and rows[0][3] and rows[0][3] > rows[0][0]:
    q = f"1位の{esc(H[rows[0][1]]['name'])}は、金土の2泊と比べて{rows[0][3] - rows[0][0]:,}円安くなります。"
write("yufuin-2haku", page("yufuin-2haku", "yufuin", "yufuin-kinrinko-sunny.jpg", "由布院・連泊", "由布院で2泊の合計が安い日",
      "せっかくの由布院は、ゆっくり2泊。2泊の合計がいちばん安くなる2日を、宿ごとに探しました。",
      sec("2泊の合計が安い順", "続けて2泊できる日だけで計算しています。", ol(its), q), "2泊とも同じ最安プランで計算した目安です。連泊プランで変わることがあります。"))
made.append("yufuin-2haku")

# 7. 別府・1人1万円台で泊まれる別府の宿
rows = []
for no in area_nos("beppu"):
    ns = [x for x in nights(no) if x[1] < 40000]
    if ns:
        d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((v, no, d, len(ns)))
rows.sort()
its = [item(i + 1, no, f"1人 {yen(v // 2)}", f"{lab(d)}泊（2名で{yen(v)}）", f"1人2万円未満の日 {k}日", d) for i, (v, no, d, k) in enumerate(rows)]
write("beppu-1man", page("beppu-1man", "beppu", "beppu-chinoike.jpg", "別府・1人1万円台", "1人1万円台で泊まれる別府の宿",
      "★4.3以上で、2食付き。それでも1人2万円を切る日がある宿を、安い順に並べました。",
      sec("1人あたりの料金が安い順", f"{len(rows)}軒が、1人1万円台の日あり。", ol(its, 8)), "1人あたり＝2名合計÷2。"))
made.append("beppu-1man")

# 8. 鬼怒川・鬼怒川の宿、平日でいちばん安い日
import jp_holidays
def rest(d): return d.weekday() >= 5 or bool(jp_holidays.name(d)) or nyr(d)
wd = {}
rows = []
for no in area_nos("kinugawa"):
    ns = [x for x in nights(no) if x[0].weekday() in (6, 0, 1, 2, 3)]
    for d, v in ns: wd.setdefault(WD[d.weekday()], []).append(v)
    sat = [x[1] for x in nights(no) if x[0].weekday() == 5]
    if ns:
        d, v = min(ns, key=lambda x: (x[1], x[0]))
        rows.append((v, no, d, round(statistics.mean(sat)) if sat else 0))
rows.sort()
body = ""
wr = [(f"{k}曜泊", statistics.median(wd[k]), "") for k in "日月火水木" if len(wd.get(k, [])) >= 5]
if wr:
    bk = min(wr, key=lambda r: r[1])
    body += sec("曜日ごとの料金", f"鬼怒川の宿の、曜日ごとの料金（日〜木曜泊）|いちばん安いのは<b>{bk[0]}</b>", bars(wr))
its = [item(i + 1, no, yen(v), f"平日の神日 {lab(d)}", (f"土曜泊の平均より <b>{sa - v:,}円安い</b>" if sa > v else ""), d) for i, (v, no, d, sa) in enumerate(rows)]
body += sec("平日に泊まるなら、この宿・この日", "日〜木曜泊だけで、宿ごとにいちばん安い日。", ol(its),
            f"1位の{esc(H[rows[0][1]]['name'])}は、平日なら{yen(rows[0][0])}です。" if rows else "")
write("kinugawa-heijitsu", page("kinugawa-heijitsu", "kinugawa", "kinugawa-cover.jpg", "鬼怒川・平日", "鬼怒川の宿、平日でいちばん安い日",
      "週末は混む鬼怒川も、平日は安くなります。日曜〜木曜の宿泊だけで、いちばん安い日を探しました。", body, "日〜木曜泊のみ。"))
made.append("kinugawa-heijitsu")

# 9. 下呂・下呂の食事の評価が高い宿の神日
rows = []
for no in area_nos("gero"):
    ns = nights(no)
    if ns and MEAL.get(no):
        d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((MEAL[no], no, d, v))
rows.sort(key=lambda r: (-r[0], r[3]))
its = [item(i + 1, no, yen(v), f"神日 {lab(d)}", f"食事の評価 ★{m:.2f}", d) for i, (m, no, d, v) in enumerate(rows)]
write("gero-gohan", page("gero-gohan", "gero", "gero-cover.jpg", "下呂・ごはん", "下呂の食事の評価が高い宿の神日",
      "飛騨牛の宿が多い下呂。楽天トラベルの口コミで「食事」の評価が高い順に、それぞれの神日を並べました。",
      sec("食事の評価が高い順", "口コミの「食事」の点数（5点満点）。", ol(its, 6),
          f"1位の{esc(H[rows[0][1]]['name'])}は、食事★{rows[0][0]:.2f}。神日なら{yen(rows[0][3])}です。" if rows else ""),
      "食事の評価は楽天トラベルの口コミの「食事」の平均点です。"))
made.append("gero-gohan")

# 10. 登別・大きな宿ほど、安い？
rows = []
for no in area_nos("noboribetsu"):
    ns = nights(no)
    if ns and ROOMS.get(no):
        d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((ROOMS[no], no, d, v))
rows.sort(key=lambda r: -r[0])
body = ""
if len(rows) >= 4:
    big = [r[3] for r in rows if r[0] >= 100]; small = [r[3] for r in rows if r[0] < 100]
    if big and small:
        mb, ms = statistics.median(big), statistics.median(small)
        gap = abs(mb - ms) / max(mb, ms)
        ans = ("ほとんど変わらない" if gap < 0.05 else ("大きな宿のほうが安い" if mb < ms else "小さな宿のほうが安い"))
        body += sec("比べた結果：" + ans, f"客室100室以上の宿{len(big)}軒と、100室未満の宿{len(small)}軒の神日の料金|差は<b>約{abs(mb - ms):,.0f}円</b>",
                    bars([("100室以上", mb, ""), ("100室未満", ms, "")]))
its = [item(i + 1, no, yen(v), f"神日 {lab(d)}", f"客室数 {r}室", d) for i, (r, no, d, v) in enumerate(rows)]
body += sec("客室数の多い順", "宿の大きさと、それぞれの神日。", ol(its, 9))
write("noboribetsu-size", page("noboribetsu-size", "noboribetsu", "noboribetsu-jigokudani-day.jpg", "登別・宿の大きさ", "登別の宿の客室数と神日の料金",
      "地獄谷の湯けむりの町、登別。客室の数と神日の料金に関係があるのか、★4.3以上の宿で比べました。宿の数が少ないので、傾向の目安です。", body, "客室数は楽天トラベルの施設情報です。"))
made.append("noboribetsu-size")

# 11. 有馬・連休でも安い日。
def in_long(d):
    """d泊が、3日以上続く休み（土日・祝日）の中の夜か。"""
    if not (rest(d) and rest(d + dt.timedelta(days=1))): return None
    a = b = d
    while rest(a - dt.timedelta(days=1)): a -= dt.timedelta(days=1)
    while rest(b + dt.timedelta(days=1)): b += dt.timedelta(days=1)
    return (a, b) if (b - a).days >= 2 else None
blocks = {}
rows = []
for no in area_nos("arima"):
    best = None
    for d, v in nights(no):
        bl = in_long(d)
        if not bl: continue
        blocks.setdefault(bl, []).append(v)
        if best is None or v < best[1]: best = (d, v, bl)
    if best: rows.append((best[1], no, best[0], best[2]))
rows.sort()
body = ""
br = [(f"{a.month}/{a.day}〜{b.month}/{b.day}", statistics.median(v), "") for (a, b), v in sorted(blocks.items()) if len(v) >= 5]
if br:
    bb = min(br, key=lambda r: r[1])
    body += sec("連休ごとの料金", f"有馬の宿の、連休ごとの料金|いちばん安いのは<b>{bb[0]}</b>の連休", bars(br))
its = [item(i + 1, no, yen(v), f"連休中の神日 {lab(d)}", f"{a.month}/{a.day}〜{b.month}/{b.day}の連休", d) for i, (v, no, d, (a, b)) in enumerate(rows)]
body += sec("連休でも安い宿", "3日以上続く休みの中の日だけで、宿ごとにいちばん安い日。", ol(its),
            f"1位の{esc(H[rows[0][1]]['name'])}は、連休中でも{yen(rows[0][0])}です。" if rows else "")
write("arima-renkyu", page("arima-renkyu", "arima", "arima-view.jpg", "有馬・連休", "有馬の宿、連休中でも安い日",
      "連休はどこも高い。それでも、有馬には連休中に安くなる日がある。3連休以上の日だけで、いちばん安い日を探しました。", body,
      "連休＝土日・祝日が3日以上続く休み。年末年始は除きます。"))
made.append("arima-renkyu")

# ---- 京都・沖縄・札幌（1泊朝食付きで比べるエリア）
def month_min(no, y, m):
    v = [p for d, p in nights(no) if d.year == y and d.month == m]
    return (min(v), [d for d, p in nights(no) if d.year == y and d.month == m and p == min(v)][0]) if v else (0, None)


def med_by_month(nos):
    out = []
    for y, m in sorted({(d.year, d.month) for no in nos for d, _ in nights(no)}):
        # 料金を取れている日が少ない月（先の月は数日おきにしか取らない）は、宿ごとの最安が高めに出るので数えない
        mins = [month_min(no, y, m)[0] for no in nos if sum(1 for d, _ in nights(no) if d.year == y and d.month == m) >= 8]
        mins = [x for x in mins if x]
        if len(mins) >= 5: out.append((y, m, statistics.median(mins), len(mins)))
    # 料金を出している宿が少ない月（半年先など）は、一部の宿だけの数字になるので外す。
    # 宿が8割以上そろう月だけ（3か月そろわなければ6割）。エリアページの「安い時期」と同じ決め方（2026/12/1）
    if not out: return out
    top = max(r[3] for r in out)
    for thr in (0.8, 0.6):
        keep = [r for r in out if r[3] >= thr * top]
        if len(keep) >= 3: break
    return [r[:3] for r in keep]


# 12. 京都・京都の宿、11月と1月の料金差
KYO = area_nos("kyoto")
mm = med_by_month(KYO)
body = ""
if mm:
    lo = min(mm, key=lambda r: r[2]); hi = max(mm, key=lambda r: r[2])
    body += sec("月ごとの料金", f"京都の宿の、月ごとの神日の料金|いちばん安い月：<b>{lo[1]}月</b>|いちばん高い月：<b>{hi[1]}月</b>",
                bars([(f"{m}月", v, "") for y, m, v in mm]))
rows = []
ny = TODAY.year if TODAY.month <= 11 else TODAY.year + 1
for no in KYO:
    a, da = month_min(no, ny, 11); b, db = month_min(no, ny + 1, 1)
    if a and b and a > b: rows.append((a - b, no, a, b, db))
rows.sort(key=lambda r: -r[0])
its = [item(i + 1, no, yen(b), f"1月の神日 {lab(db)}", f"11月の神日（{yen(a)}）より <b>{g:,}円安い</b>", db) for i, (g, no, a, b, db) in enumerate(rows)]
body += sec("11月と1月で、差が大きい宿", "同じ宿の、11月の神日と1月の神日の差。", ol(its),
            f"1位の{esc(H[rows[0][1]]['name'])}は、1月にずらすと{rows[0][0]:,}円安くなります。" if rows else "")
write("kyoto-koyo", page("kyoto-koyo", "kyoto", "kyoto-kiyomizu-autumn.jpg", "京都・紅葉と冬", "京都の宿、11月と1月の料金差",
      "京都がいちばん高いのは紅葉の11月。同じ宿に1月に泊まると、いくら安くなるのかを比べました。", body,
      "11月は残りの日、1月は料金を取れている日で比べた目安です。"))
made.append("kyoto-koyo")

# 13. 京都・朝ごはんの★が高い宿。
rows = []
for no in KYO:
    ns = nights(no)
    if ns and MEAL.get(no):
        d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((MEAL[no], no, d, v))
rows.sort(key=lambda r: (-r[0], r[3]))
its = [item(i + 1, no, yen(v), f"神日 {lab(d)}", f"朝食を含む食事の評価 ★{m:.2f}", d) for i, (m, no, d, v) in enumerate(rows)]
write("kyoto-asagohan", page("kyoto-asagohan", "kyoto", "kyoto-inari.jpg", "京都・朝ごはん", "京都の朝食の評価が高い宿",
      "京都の宿は朝食付きで比べています。だから朝ごはんの評価は大事。楽天トラベルの口コミで「食事」の評価が高い順に、それぞれの神日を並べました。",
      sec("食事の評価が高い順", "口コミの「食事」の点数（5点満点）。", ol(its, 8),
          f"1位の{esc(H[rows[0][1]]['name'])}は、食事★{rows[0][0]:.2f}。神日なら2人で{yen(rows[0][3])}です。" if rows else ""),
      "食事の評価：楽天トラベルの口コミの「食事」の平均点（朝食・夕食を含む）。"))
made.append("kyoto-asagohan")

# 14. 京都・★4.6以上で、1人1万円台。
rows = []
for no in KYO:
    if H[no]["avg"] < 4.6: continue
    ns = [x for x in nights(no) if x[1] < 40000]
    if ns:
        d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((v, no, d, len(ns)))
rows.sort()
its = [item(i + 1, no, f"1人 {yen(v // 2)}", f"{lab(d)}泊（2名で{yen(v)}）", f"1人2万円未満の日 {k}日", d) for i, (v, no, d, k) in enumerate(rows)]
write("kyoto-46", page("kyoto-46", "kyoto", "kyoto-inari.jpg", "京都・★4.6以上", "1人1万円台で泊まれる、京都の★4.6以上の宿",
      "口コミ★4.6以上は、京都でもひと握り。その中で、1人2万円を切る日がある宿を安い順に並べました。",
      sec("1人あたりの料金が安い順", f"{len(rows)}軒に、1人1万円台の日があります。", ol(its, 8), f"★4.6以上は、京都の★4.3以上の宿{len(KYO)}軒のうち{sum(1 for no in KYO if H[no]['avg'] >= 4.6)}軒です。" if rows else ""),
      "1人あたり＝2名合計÷2。"))
made.append("kyoto-46")

# 15. 沖縄・いちばん安い月は？
OKI = ["naha", "onna", "chatan", "miyako", "ishigaki"]
ONOS = [no for a in OKI for no in area_nos(a)]
mm = med_by_month(ONOS)
body = ""
if mm:
    lo = min(mm, key=lambda r: r[2]); hi = max(mm, key=lambda r: r[2])
    body += sec("月ごとの料金", f"沖縄の宿（那覇・恩納・北谷・宮古島・石垣）の、月ごとの神日の料金|いちばん安い月：<b>{lo[1]}月</b>",
                bars([(f"{m}月", v, "") for y, m, v in mm]))
    rows = []
    for no in ONOS:
        a, da = month_min(no, hi[0], hi[1]); b, db = month_min(no, lo[0], lo[1])
        if a and b and a > b: rows.append((a - b, no, a, b, db))
    rows.sort(key=lambda r: -r[0])
    its = [item(i + 1, no, yen(b), f"{AREA_JA[H[no]['area']]}・{lo[1]}月の神日 {lab(db)}", f"{hi[1]}月の神日（{yen(a)}）より <b>{g:,}円安い</b>", db) for i, (g, no, a, b, db) in enumerate(rows)]
    body += sec(f"{lo[1]}月にずらすと安くなる宿", f"同じ宿の、{hi[1]}月と{lo[1]}月の神日の差。", ol(its),
                f"1位の{esc(H[rows[0][1]]['name'])}は、{lo[1]}月にずらすと{rows[0][0]:,}円安くなります。" if rows else "")
write("okinawa-month", page("okinawa-month", "naha", "ishigaki-bay.jpg", "沖縄・時期", "沖縄の宿がいちばん安い月",
      "この先半年の料金で、沖縄の宿の神日を月ごとに比べました。", body,
      "この先半年の料金で比べています（夏の料金は含みません）。", place="沖縄", place_href="areas/naha/"))
made.append("okinawa-month")

# 16. 沖縄・沖縄の離島と本島の神日の比較
body = ""
ar = []
for a in OKI:
    ks = [min(nights(no), key=lambda x: x[1])[1] for no in area_nos(a) if nights(no)]
    if len(ks) >= 5: ar.append((AREA_JA[a], statistics.median(ks), ""))
if ar: body += sec("エリアごとの神日", "エリアごとの、神日の料金（この先半年）", bars(ar))
rows = []
for a in ("miyako", "ishigaki"):
    for no in area_nos(a):
        ns = nights(no)
        if ns:
            d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((v, no, d))
rows.sort()
its = [item(i + 1, no, yen(v), f"{AREA_JA[H[no]['area']]}・神日 {lab(d)}", "", d) for i, (v, no, d) in enumerate(rows)]
q = ""
if ar:
    isl = [r for r in ar if r[0] in (AREA_JA["miyako"], AREA_JA["ishigaki"])]; main = [r for r in ar if r not in isl]
    if isl and main:
        ai = statistics.mean(r[1] for r in isl); am = statistics.mean(r[1] for r in main)
        q = (f"離島の神日は、本島より平均{ai - am:,.0f}円高くなっています。" if ai > am else f"離島の神日は、本島より平均{am - ai:,.0f}円安くなっています。")
body += sec("離島（宮古島・石垣）の神日が安い宿", "★4.3以上の離島の宿を、神日の安い順に。", ol(its, 8), q)
write("okinawa-ritou", page("okinawa-ritou", "ishigaki", "ishigaki-kabira.jpg", "沖縄・離島と本島", "沖縄の離島と本島の神日の比較",
      "宮古島・石垣の離島と、那覇・恩納・北谷の本島。宿がいちばん安い日の料金で比べました。", body,
      "航空券は含みません。", place="沖縄", place_href="areas/ishigaki/"))
made.append("okinawa-ritou")

# 17. 札幌・さっぽろ雪まつりの週と前後の週の料金（2027年2月4日〜11日・公式発表）
YK = (dt.date(2027, 2, 4), dt.date(2027, 2, 10))
SP = area_nos("sapporo")
wk = [("前の週", dt.date(2027, 1, 28), dt.date(2027, 2, 3)), ("雪まつり", YK[0], YK[1]),
      ("あとの週", dt.date(2027, 2, 12), dt.date(2027, 2, 18))]
body = ""
br = []
for lb, a, b in wk:
    vs = [min([p for d, p in nights(no) if a <= d <= b] or [0]) for no in SP]; vs = [x for x in vs if x]
    if len(vs) >= 5: br.append((lb, statistics.median(vs), ""))
if len(br) == 3:
    body += sec("週ごとの料金", "札幌の宿の、週ごとの料金|前の週：1/28〜2/3泊|雪まつり：2/4〜2/10泊|あとの週：2/12〜2/18泊", bars(br),
                f"雪まつりの週は、前の週より{br[1][1] - br[0][1]:,.0f}円{'高くなっています' if br[1][1] > br[0][1] else '安くなっています'}。")
rows = []
for no in SP:
    ns = nights(no)
    aft = [x for x in ns if wk[2][1] <= x[0] <= wk[2][2]] + [x for x in ns if wk[0][1] <= x[0] <= wk[0][2]]
    dur = [x for x in ns if YK[0] <= x[0] <= YK[1]]
    if aft and dur:
        d, v = min(aft, key=lambda x: (x[1], x[0])); dv = min(x[1] for x in dur)
        rows.append((dv - v, no, d, v, dv))
rows.sort(key=lambda r: -r[0])
its = [item(i + 1, no, yen(v), f"前後の週の神日 {lab(d)}", (f"雪まつり中（{yen(dv)}）より <b>{g:,}円安い</b>" if g > 0 else "雪まつり中とほぼ同じ料金"), d) for i, (g, no, d, v, dv) in enumerate(rows)]
body += sec("前後の週にずらすと、安くなる宿", "同じ宿の、雪まつり期間中のいちばん安い日と、前後の週のいちばん安い日の差。", ol(its),
            "")
write("sapporo-yukimatsuri", page("sapporo-yukimatsuri", "sapporo", "sapporo-snow.jpg", "札幌・雪まつり", "さっぽろ雪まつりの週と前後の週の料金",
      "2027さっぽろ雪まつりは2月4日（木）〜11日（木・祝）。その週と前後の週で、宿の料金を比べました。", body,
      "会期はさっぽろ雪まつり実行委員会の発表（2027年2月4日〜11日）。先の日付は料金を取る間隔が空くため、取れている日で比べた目安です。"))
made.append("sapporo-yukimatsuri")

# 18. 札幌・1人1万円以下で泊まれる、★4.3以上の宿。
rows = []
for no in SP:
    ns = [x for x in nights(no) if x[1] <= 14000]
    if ns:
        d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((v, no, d, len(ns)))
rows.sort()
its = [item(i + 1, no, f"1人 {yen(v // 2)}", f"{lab(d)}泊（2名で{yen(v)}）", f"1人7千円以下の日 {k}日", d) for i, (v, no, d, k) in enumerate(rows)]
write("sapporo-1man", page("sapporo-1man", "sapporo", "sapporo-odori-blue.jpg", "札幌・1人7千円以下", "1人7千円以下で泊まれる札幌の宿",
      f"★4.3以上・朝食付き|<b>1人7千円（2人で1万4千円）以下</b>の日がある宿|札幌の{len(SP)}軒のうち<b>{len(rows)}軒</b>（安い順）",
      sec("1人あたりの料金が安い順", f"{len(rows)}軒に、1人7千円以下の日があります。", ol(its, 8)),
      "1人あたり＝2名合計÷2。"))
made.append("sapporo-1man")

# 19. 街なかの温泉ホテル：2名で2万円未満（1泊朝食）になる日がある宿（2026/11/9 戦略部屋の依頼。タグ「温泉に入れるホテル」と同じ判定）
from tagdefs import machi_onsen
MO_MAX = 19999
rows = []
for no in H:
    if not machi_onsen(no): continue
    ns = [x for x in nights(no) if x[1] <= MO_MAX]
    if ns:
        d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((v, no, d, len(ns)))
rows.sort()
_mo_all = sum(1 for no in H if machi_onsen(no) and nights(no))
_cities = {}
for v, no, d, k in rows: _cities[H[no]["area"]] = _cities.get(H[no]["area"], 0) + 1
_top = "・".join(AREA_JA[a] for a, _ in sorted(_cities.items(), key=lambda x: -x[1])[:4])
its = [item(i + 1, no, yen(v), f"{AREA_JA[H[no]['area']]}・{lab(d)}泊・2名1泊朝食", f"2万円未満の日 {k}日", d) for i, (v, no, d, k) in enumerate(rows)]
write("machi-onsen-2man", page("machi-onsen-2man", "tokyo", "tokyo-skytree.jpg", "街なかの温泉・2名で2万円未満", "2人で2万円未満。街なかで温泉に入れるホテルの神日。",
      f"東京・大阪・京都・札幌など、街のエリア|天然温泉に入れる★4.3以上のホテル{_mo_all}軒|そのうち<b>2名1泊朝食で2万円未満</b>の日がある<b>{len(rows)}軒</b>（安い順）",
      sec("安い順", f"{len(rows)}軒（多い街：{_top}）。", ol(its, 10),
          (f"1位の{esc(H[rows[0][1]]['name'])}は、{lab(rows[0][2])}泊なら2人で{yen(rows[0][0])}です。" if rows else "")),
      "温泉に入れるホテル：設備に「温泉」、または紹介文に「天然温泉」などとある宿。温泉ではない大浴場だけの宿は入れていません。料金は2名1泊朝食付きの合計・税込。",
      place="街なかの温泉ホテル", place_href="tags/onsen/"))
made.append("machi-onsen-2man")

# ---- 既存エリアの2本目以降
import re as _re
def wk_sat(no):
    """(土曜泊の平均, 日〜木曜泊の平均)。どちらかが2日未満なら None。"""
    ns = nights(no)
    sa = [v for d, v in ns if d.weekday() == 5]; wk = [v for d, v in ns if d.weekday() in (6, 0, 1, 2, 3)]
    return (statistics.mean(sa), statistics.mean(wk)) if len(sa) >= 2 and len(wk) >= 2 else None


def kami(no):
    ns = nights(no)
    return min(ns, key=lambda x: (x[1], x[0])) if ns else None


# 19. 箱根・露天風呂付き客室、土曜と平日でいくら違う？
ROTEN = r"露天風呂付|露天付|客室露天|部屋付.{0,3}露天|専用露天"
rows = []
for no in area_nos("hakone"):
    if not _re.search(ROTEN, DET.get(no, "")): continue
    ws = wk_sat(no); k = kami(no)
    if ws and k: rows.append((ws[0] - ws[1], no, ws, k))
rows.sort(key=lambda r: -r[0])
its = [item(i + 1, no, yen(k[1]), f"神日 {lab(k[0])}", f"日〜木曜泊の平均（{yen(ws[1])}）は、土曜泊の平均（{yen(ws[0])}）より <b>{g:,.0f}円安い</b>", k[0]) for i, (g, no, ws, k) in enumerate(rows) if g > 0]
body = ""
if rows:
    gs = [r[0] for r in rows]
    body += sec("土曜泊と日〜木曜泊の料金の差", f"露天風呂付き客室のある箱根の宿{len(rows)}軒|土曜泊は、日〜木曜泊より<b>約{statistics.median(gs):,.0f}円高い</b>", "", "")
body += sec("平日に泊まると差が大きい宿", "土曜泊の平均と、日〜木曜泊の平均の差が大きい順。", ol(its),
            f"1位の{esc(H[rows[0][1]]['name'])}は、平日にすると平均{rows[0][0]:,.0f}円安くなります。" if its else "")
write("hakone-rotenburo", page("hakone-rotenburo", "hakone", "hakone-torii.jpg", "箱根・露天風呂付き客室", "箱根の露天風呂付き客室、土曜と平日の料金差",
      "露天風呂付き客室は、箱根でも人気が高い。土曜泊と日〜木曜泊で、同じ宿の料金がどれだけ違うかを比べました。", body,
      "「露天風呂付き客室」は楽天トラベルの宿の紹介文・設備情報をもとにしています。表示の料金は露天風呂付きの部屋とは限りません。"))
made.append("hakone-rotenburo")

# 20. 熱海・何曜日に泊まると安い？
WDJ = "月火水木金土日"
byw = {}
for no in area_nos("atami"):
    for d, v in nights(no): byw.setdefault(d.weekday(), []).append(v)
wr = [(f"{WDJ[w]}曜泊", statistics.median(byw[w]), "") for w in (6, 0, 1, 2, 3, 4, 5) if len(byw.get(w, [])) >= 10]
body = ""
if wr:
    lo = min(wr, key=lambda r: r[1]); hi = max(wr, key=lambda r: r[1])
    body += sec("曜日ごとの料金", f"熱海の宿の、曜日ごとの料金|いちばん安いのは<b>{lo[0]}</b>|いちばん高い{hi[0]}より<b>約{hi[1] - lo[1]:,.0f}円安い</b>", bars(wr))
    lw = [k for k, w in enumerate(WDJ) if f"{w}曜泊" == lo[0]][0]
    rows = []
    for no in area_nos("atami"):
        ns = [x for x in nights(no) if x[0].weekday() == lw]
        if ns:
            d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((v, no, d))
    rows.sort()
    its = [item(i + 1, no, yen(v), f"いちばん安い{lo[0]} {lab(d)}", "", d) for i, (v, no, d) in enumerate(rows)]
    body += sec(f"{lo[0]}が安い宿", f"{lo[0]}だけで、宿ごとにいちばん安い日。", ol(its), f"{lo[0]}は、土曜泊より約{hi[1] - lo[1]:,.0f}円安い。")
write("atami-youbi", page("atami-youbi", "atami", "atami-panorama.jpg", "熱海・曜日", "熱海の宿の曜日ごとの料金",
      "同じ熱海の宿でも、泊まる曜日で料金は変わる。この先半年の料金を、曜日ごとに比べました。", body, "期間はこの先の半年。"))
made.append("atami-youbi")

# 21. 由布院・いちばん安い月は？
YNOS = area_nos("yufuin")
mm = med_by_month(YNOS)
body = ""
if mm:
    lo = min(mm, key=lambda r: r[2]); hi = max(mm, key=lambda r: r[2])
    body += sec("月ごとの料金", f"由布院の宿の、月ごとの神日の料金|いちばん安い月：<b>{lo[1]}月</b>|いちばん高い月：<b>{hi[1]}月</b>", bars([(f"{m}月", v, "") for y, m, v in mm]))
    rows = []
    for no in YNOS:
        a, da = month_min(no, hi[0], hi[1]); b, db = month_min(no, lo[0], lo[1])
        if a and b and a > b: rows.append((a - b, no, a, b, db))
    rows.sort(key=lambda r: -r[0])
    its = [item(i + 1, no, yen(b), f"{lo[1]}月の神日 {lab(db)}", f"{hi[1]}月の神日（{yen(a)}）より <b>{g:,}円安い</b>", db) for i, (g, no, a, b, db) in enumerate(rows)]
    body += sec(f"{lo[1]}月にずらすと安くなる宿", f"同じ宿の、{hi[1]}月と{lo[1]}月の神日の差。", ol(its),
                f"1位の{esc(H[rows[0][1]]['name'])}は、{lo[1]}月にずらすと{rows[0][0]:,}円安くなります。" if rows else "")
write("yufuin-month", page("yufuin-month", "yufuin", "yufuin-kinrinko.jpg", "由布院・時期", "由布院の宿がいちばん安い月",
      "朝霧の金鱗湖は、秋から冬が見ごろ。宿がいちばん安いのはいつなのか、この先半年の料金を月ごとに比べました。", body, "この先半年の料金で比べています。"))
made.append("yufuin-month")

# 22. 別府・土曜でも、ほぼ平日。
rows = []
for no in area_nos("beppu"):
    ws = wk_sat(no); k = kami(no)
    if ws and k: rows.append((ws[0] - ws[1], no, ws, k))
rows.sort(key=lambda r: (r[0], r[3][1]))
its = [item(i + 1, no, yen(k[1]), f"神日 {lab(k[0])}", (f"土曜泊の平均（{yen(ws[0])}）は、日〜木曜泊の平均より {g:,.0f}円高い" if g > 0 else "土曜泊の平均のほうが、日〜木曜泊の平均より安い"), k[0]) for i, (g, no, ws, k) in enumerate(rows)]
q = ""
if rows:
    q = (f"1位の{esc(H[rows[0][1]]['name'])}は、土曜と平日の差が{max(0, rows[0][0]):,.0f}円です。"
         f"別府の{len(rows)}軒では、土曜泊は平日より約{statistics.median(r[0] for r in rows):,.0f}円高い。")
write("beppu-doyou", page("beppu-doyou", "beppu", "beppu-chinoike.jpg", "別府・土曜泊", "土曜泊でも料金が上がりにくい別府の宿",
      "温泉地は、土曜泊が高くなりがち|土日しか休めない人向けに、<b>土曜泊と日〜木曜泊の差が小さい順</b>",
      sec("土曜の値上がりが小さい順", "土曜泊の平均と、日〜木曜泊の平均の差。", ol(its, 8), q), "期間はこの先の半年。"))
made.append("beppu-doyou")

# 23. 伊豆高原・ペットと泊まれる宿の神日。
pet = []; other = []
for no in area_nos("izukogen"):
    k = kami(no)
    if not k: continue
    (pet if "ペット同宿可" in FAC.get(no, "") else other).append((k[1], no, k[0]))
pet.sort(); body = ""
if pet and other:
    mp, mo = statistics.median(v for v, _, _ in pet), statistics.median(v for v, _, _ in other)
    body += sec("ペットと泊まれる宿と、ほかの宿の料金", f"伊豆高原の★4.3以上の宿|<b>ペット可の{len(pet)}軒</b>と、ほかの{len(other)}軒の神日の料金",
                bars([("ペット可", mp, ""), ("それ以外", mo, "")]),
                ("ほとんど変わりません。" if abs(mp - mo) / max(mp, mo) < 0.05 else (f"ペット可の宿のほうが{mp - mo:,.0f}円高くなっています。" if mp > mo else f"ペット可の宿のほうが{mo - mp:,.0f}円安くなっています。")))
its = [item(i + 1, no, yen(v), f"神日 {lab(d)}", "ペットと泊まれる", d) for i, (v, no, d) in enumerate(pet)]
body += sec("ペットと泊まれる宿・神日の安い順", "楽天トラベルの設備に「ペット同宿可」がある宿。", ol(its, 8))
write("izukogen-pet", page("izukogen-pet", "izukogen", "izukogen-jogasaki.jpg", "伊豆高原・ペット", "ペットと泊まれる伊豆高原の宿の神日",
      "ペットと行く旅先として人気の伊豆高原。★4.3以上で、ペットと泊まれる宿の神日を並べました。", body,
      "「ペット同宿可」は楽天トラベルの設備情報です。泊まれる動物の種類・大きさ、ペット可の部屋の数・料金は宿ごとに違います。予約の前に宿のページで確かめてください。"))
made.append("izukogen-pet")

# 24. 軽井沢・高級ホテルが下がる日。
rows = []
for no in area_nos("karuizawa"):
    ns = nights(no)
    if len(ns) < 10: continue
    med = statistics.median(v for _, v in ns)
    if med < 60000: continue
    d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((1 - v / med, no, med, d, v))
rows.sort(key=lambda r: -r[0])
its = [item(i + 1, no, yen(v), f"神日 {lab(d)}", f"ふだんの料金（{yen(med)}）より <b>{p * 100:.0f}%安い</b>", d) for i, (p, no, med, d, v) in enumerate(rows)]
write("karuizawa-luxury", page("karuizawa-luxury", "karuizawa", "karuizawa-kumoba-pond.jpg", "軽井沢・高級ホテル", "軽井沢の高級ホテルが安くなる日",
      "ふだんは2人で6万円を超える軽井沢のホテル・旅館。その宿がいちばん下がる日と、いつもとの差を並べました。",
      sec("ふだんより安くなる順", f"ふだんの料金が6万円以上の宿{len(rows)}軒|神日に安くなる割合が大きい順", ol(its),
          f"1位の{esc(H[rows[0][1]]['name'])}は、神日なら、ふだんより{rows[0][0] * 100:.0f}%安い。" if rows else ""), "ふだんの料金＝この先半年の料金の、真ん中の値（中央値）。"))
made.append("karuizawa-luxury")

# 25. 城崎・かにの季節は、いくら高い？
KNOS = area_nos("kinosaki")
mm = med_by_month(KNOS)
body = ""
if mm:
    lo = min(mm, key=lambda r: r[2]); hi = max(mm, key=lambda r: r[2])
    body += sec("月ごとの料金", f"城崎の宿の、月ごとの神日の料金|いちばん安い月：<b>{lo[1]}月</b>|いちばん高い月：<b>{hi[1]}月</b>", bars([(f"{m}月", v, "") for y, m, v in mm]))
rows = []
for no in KNOS:
    k = [(d, v) for d, v in nights(no) if d.month in (11, 12, 1, 2, 3)]
    if k:
        d, v = min(k, key=lambda x: (x[1], x[0])); rows.append((v, no, d))
rows.sort()
its = [item(i + 1, no, yen(v), f"かにの季節の神日 {lab(d)}", f"食事の評価 ★{MEAL.get(no, 0):.2f}", d) for i, (v, no, d) in enumerate(rows)]
body += sec("かにの季節に、いちばん安く泊まれる宿", "11〜3月だけで、宿ごとにいちばん安い日。", ol(its, 8))
write("kinosaki-kani", page("kinosaki-kani", "kinosaki", "kinosaki-willow-day.jpg", "城崎・かにの季節", "かにの季節（11〜3月）に城崎の宿が安い日",
      "松葉がにの季節（11月〜3月）は、城崎がいちばんにぎわう時期。その中でいちばん安く泊まれる日を探しました。", body,
      "表示の料金は2食付きの最安プランで、かに料理のプランとは限りません。"))
made.append("kinosaki-kani")

# 26. 伊東・1人1万円台で泊まれる伊東の宿
rows = []
for no in area_nos("ito"):
    ns = [x for x in nights(no) if x[1] < 40000]
    if ns:
        d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((v, no, d, len(ns)))
rows.sort()
its = [item(i + 1, no, f"1人 {yen(v // 2)}", f"{lab(d)}泊（2名で{yen(v)}）", f"1人2万円未満の日 {k}日", d) for i, (v, no, d, k) in enumerate(rows)]
write("ito-1man", page("ito-1man", "ito", "ito-okawa-river-day.jpg", "伊東・1人1万円台", "1人1万円台で泊まれる伊東の宿",
      "★4.3以上で、2食付き。それでも1人2万円を切る日がある伊東の宿を、安い順に並べました。",
      sec("1人あたりの料金が安い順", f"伊東の★4.3以上の宿{len(area_nos('ito'))}軒のうち{len(rows)}軒に、1人1万円台の日があります。", ol(its, 8)), "1人あたり＝2名合計÷2。"))
made.append("ito-1man")

# ---- ハイクラスの宿が、下がる日（エリア別・憧れの宿）
def hc_rows(keys):
    rows = []
    for a in keys:
        for no in area_nos(a):
            if not is_hc(no, a): continue
            k = kami(no); u = usual_price(no)
            if k and u > k[1]: rows.append((1 - k[1] / u, no, u, k))
    rows.sort(key=lambda r: -r[0])
    return rows


def hc_page(slug, keys, place, img, h1, lead, quip_tail, place_href=None):
    rows = hc_rows(keys)
    b = is_b(keys[0])
    its = [item(i + 1, no, yen(k[1]), f"神日 {lab(k[0])}", f"ふだんの料金（{yen(u)}）より <b>{u - k[1]:,}円安い</b>", k[0]) for i, (p, no, u, k) in enumerate(rows)]
    th = HC_MIN[1 if b else 2] // 10000
    q = (f"1位の{esc(H[rows[0][1]]['name'])}は、神日なら、ふだんより{rows[0][0] * 100:.0f}%安い。" if rows else "")
    body = sec("ふだんより安くなる順", f"ふだんの料金が2名{th}万円以上の宿{len(rows)}軒|神日に安くなる割合が大きい順", ol(its, 8), q)
    write(slug, page(slug, keys[0], img, place + "・ハイクラス", h1, lead, body,
                     f"ハイクラス＝ふだんの料金（この先半年の真ん中の値）が2名{th}万円以上の宿（{'1泊朝食付き' if b else '1泊2食付き'}）。ふだんの料金＝その真ん中の値。",
                     place=place, place_href=place_href))
    made.append(slug)


hc_page("hc-hakone", ["hakone"], "箱根", "hakone-torii.jpg", "箱根のハイクラスの宿が安くなる日",
        "ふだんは2名9万円を超える箱根の宿。その宿がいちばん下がる日と、いつもとの差を並べました。", "憧れの宿は、日を選べば手が届く。")
hc_page("hc-kyoto", ["kyoto"], "京都", "kyoto-kiyomizu-autumn.jpg", "京都のハイクラスのホテルが安くなる日",
        "ふだんは2名6万円を超える京都のホテル・旅館（朝食付き）。いちばん下がる日と、いつもとの差を並べました。", "紅葉の季節を外すと、差はさらに大きい。")
hc_page("hc-karuizawa", ["karuizawa"], "軽井沢", "karuizawa-kumoba-pond.jpg", "軽井沢のハイクラスの宿が安くなる日",
        "ふだんは2名9万円を超える軽井沢の宿。いちばん下がる日と、いつもとの差を並べました。", "森の中の一泊が、ぐっと近くなる。")
hc_page("hc-okinawa", ["onna", "naha", "chatan", "miyako", "ishigaki", "nanbu"], "沖縄", "onna-beach-sunny.jpg", "沖縄のハイクラスのリゾートが安くなる日",
        "ふだんは2名6万円を超える沖縄のリゾート・ホテル（朝食付き）。いちばん下がる日と、いつもとの差を並べました。", "海の見える部屋は、日を選んで。", place_href="areas/onna/")
# 憧れの宿：全国の食事付きのハイクラス宿
hc_page("akogare", [a for a in sorted({h["area"] for h in H.values()}) if not is_b(a)], "全国", "hakone-fuji-ship.jpg", "全国のハイクラスの宿が安くなる日",
        "全国の★4.3以上・食事付きで、ふだん2名9万円を超える宿|神日に安くなる割合が大きい順", "日を選ぶだけで、いつもの憧れが現実になる。", place_href="ranking/")

# ---- 空きが出にくい人気宿、いま空いている日（空きの少なさは毎日の料金データから。空きが増えたら自動で外れる）
from common import open_days
RARE_MAX = 40          # この先の空きがこの日数未満
def rare_rows(lane_b):
    rows = []
    for no, h in H.items():
        if is_b(h["area"]) != lane_b: continue
        if not ((h.get("cnt") or 0) >= 100 or is_hc(no, h["area"])): continue
        od = open_days(no); ns = nights(no)
        if not ns or od >= RARE_MAX: continue
        rows.append((od, no, ns))
    rows.sort(key=lambda r: (r[0], -(H[r[1]].get("cnt") or 0)))
    return rows

def rare_items(rows):
    out = []
    for i, (od, no, ns) in enumerate(rows):
        h = H[no]; info = INFO[str(no)]
        near = ns[0]; low = min(ns, key=lambda x: x[1])
        hp = f"../../hotels/{h['slug']}/" if h["slug"] in built else None
        name = f'<a class="rn" href="{hp}">{esc(h["name"])}</a>' if hp else f'<span class="rn">{esc(h["name"])}</span>'
        chips = "".join(f"<i>{lab(d)}</i>" for d, _ in ns[:4])
        more = f"<em>など{len(ns)}日</em>" if len(ns) > 4 else ""
        out.append(f"""<li class="ri rare fc">
  {fc_media(no, info, h["name"])}
  <span class="rk">{i + 1}</span>
  <div class="rb">
    {name}<span class="rm">{esc(h.get('loc',''))}｜★{h.get('avg',0):.2f}（{h.get('cnt',0):,}件）</span>
    {fc_osu(no)}
    <div class="rv"><span class="ak">この先半年で空いている日</span><b>{od}</b><span class="ak">日</span></div>
    <dl class="rare-d"><div><dt>いちばん近い空き</dt><dd><span>{lab(near[0])}</span><b>{yen(near[1])}</b></dd></div><div><dt>いちばん安い日</dt><dd><span>{lab(low[0])}</span><b>{yen(low[1])}</b></dd></div></dl>
    <div class="rare-days"><span>空いている日</span>{chips}{more}</div>
  </div>
  <a class="rgo" href="{esc(rk_link(no, near[0]))}"{bk_attr(no, near[0])} target="_blank" rel="noopener sponsored">楽天トラベルで見る</a>
</li>""")
    return out

r2, rb = rare_rows(False), rare_rows(True)
body = sec("食事付きの宿（夕食・朝食付き）", f"口コミ100件以上の人気宿・ハイクラスの宿|この先半年で<b>空きが{RARE_MAX}日未満</b>の<b>{len(r2)}軒</b>（空きの少ない順）", ol(rare_items(r2), 10),
           (f"1位の{esc(H[r2[0][1]]['name'])}は、この先半年で空きが{r2[0][0]}日です。" if r2 else ""))
if rb:
    body += sec("朝食付きの宿（街・リゾート）", f"京都・沖縄・北海道の街などの宿。同じ基準で{len(rb)}軒。", ol(rare_items(rb), 10))
write("aki-rare", page("aki-rare", "kusatsu", "kusatsu-yubatake-night.jpg", "空きが出にくい人気宿", "空きが出にくい人気宿の、空いている日",
      "いつ見ても埋まっている人気宿にも、ぽつんと空く日があります。毎日の料金データから、空きの少ない宿と、いま空いている日を並べました。空きはすぐ埋まるので、気になる日は早めに。",
      body, f"空き＝大人2名・1室で予約できるプランがある日（この先半年・毎日取り直し）。空きが{RARE_MAX}日以上に増えた宿は、自動でこのページから外れます。食事付きの宿は1泊2食付き、朝食付きの宿は1泊朝食付きの料金です。",
      place="全国", place_href="ranking/"))
made.append("aki-rare")

# ---- 自動でつくる特集（型×エリア）。条件と一覧は tools/autofeat.py（2026/11/10 本人OK）
import autofeat as AF
from tagarea import pages_for_area as _tag_pages


def af_related(area, me):
    """同じエリアのほかの特集・タグ×エリアのページへのリンク（同じ見た目の丸いリンク）"""
    nm = AREA_JA[area]
    li = [f'<li><a href="../{s}/">{esc(t.rstrip("。"))}</a></li>' for s, t in AF.area_features(area) if s != me]
    li += [f'<li><a href="../../tags/{s}/{area}/">{esc(n)}<small>{c}軒</small></a></li>' for s, n, q, c in _tag_pages(area)]
    if not li: return ""
    return f'<section class="rsec tg-sec"><h2>{esc(nm)}の、ほかの探し方</h2><ul class="tg-ar">{"".join(li)}</ul></section>'


for _a, _t in AF.AUTO:
    _sl = AF.slug(_a, _t); _nm = AREA_JA[_a]; _r = AF.evaluate(_a, _t); _n = _r["n"]; _pl = plan_l(_a)
    _h1 = AF.heading(_a, _t); _eb = f"{_nm}・{AF.TYPE_LABEL[_t]}"; _note = "期間はこの先の半年。"
    _title = _desc = None
    if not _r["ok"]:
        _lead = "いまの料金データでは、この特集の条件に当てはまる差が出ていません。毎日の料金で判定し直しています。"
        _body = sec("いまは、お休み中", "料金の差がはっきりしたら、自動で戻ります。", "")
        write(_sl, page(_sl, _a, AF.IMG[_a], _eb, _h1, _lead, _body + af_related(_a, _sl), _note, robots="noindex,follow"))
        continue
    if _t == "youbi":
        wr, lo, hi = _r["wr"], _r["lo"], _r["hi"]; pct = _r["gap"] * 100; gy = _r["yen"]
        _lead = (f"{_nm}の★4.3以上{_n}軒|いちばん安いのは<b>{WD[lo]}曜泊</b>|"
                 f"{WD[hi]}曜泊より<b>約{gy:,.0f}円（{pct:.0f}%）安い</b>")
        _title = f"{_nm}の曜日ごとの料金・安い曜日｜★4.3以上{_n}軒の曜日別の料金｜YASUMIBI"
        _desc = (f"{_nm}の★4.3以上・{_pl}の宿{_n}軒を泊まる曜日ごとに比べると、いちばん安いのは{WD[lo]}曜泊で、"
                 f"{WD[hi]}曜泊より約{gy:,.0f}円（{pct:.0f}%）安い。{WD[lo]}曜日のいちばん安い日を宿ごとに毎日更新。")
        rows = []
        for no in AF.area_nos(_a):
            ns = [x for x in nights(no) if x[0].weekday() == lo]
            sa = [v for d, v in nights(no) if d.weekday() == 5]
            if ns:
                d, v = min(ns, key=lambda x: (x[1], x[0])); rows.append((v, no, d, statistics.mean(sa) if sa else 0))
        rows.sort()
        its = [item(i + 1, no, yen(v), f"いちばん安い{WD[lo]}曜泊 {lab(d)}", (f"この宿の土曜泊の平均より <b>{sm - v:,.0f}円安い</b>" if sm > v else ""), d)
               for i, (v, no, d, sm) in enumerate(rows)]
        _body = sec("曜日ごとの料金", f"{_nm}の宿の、曜日ごとの料金（2名{plan_s(_a)}）",
                    bars([(f"{WD[w]}曜泊", wr[w], "") for w in (6, 0, 1, 2, 3, 4, 5)]))
        _body += sec(f"{WD[lo]}曜泊が安い宿", f"{WD[lo]}曜泊だけで、宿ごとにいちばん安い日。", ol(its, 8))
    elif _t == "5man":
        rows = _r["rows"]; a0 = rows[0]
        _lead = (f"{_nm}の★4.3以上で、2名4〜5.5万円（{_pl}）の日がある宿：<b>{len(rows)}軒</b>|"
                 f"★がいちばん高い宿：{esc(H[a0[2]]['name'])}（<b>★{a0[0]:.2f}</b>）|その宿の{lab(a0[3])}泊：<b>{yen(a0[4])}</b>")
        _title = f"5万円前後で泊まれる{_nm}の宿｜★4.3以上{len(rows)}軒を★の高い順に｜YASUMIBI"
        _desc = (f"{_nm}の★4.3以上・{_pl}の宿のうち、2名4〜5.5万円の日がある{len(rows)}軒を口コミの★が高い順に。"
                 f"1位は★{a0[0]:.2f}。5万円台で泊まれる日と、いちばん安い日を毎日更新。")
        its = [item(i + 1, no, yen(v), f"いちばん安い日 {lab(d)}", f"5万円台で泊まれる日 {k}日", d) for i, (a, c, no, d, v, k) in enumerate(rows)]
        _body = sec("口コミ★が高い順", f"この先の半年で、2名4〜5.5万円の日がある宿だけ。★は{rows[-1][0]:.2f}〜{a0[0]:.2f}。", ol(its, 8))
    elif _t == "2haku":
        rows = _r["rows"]; b0 = rows[0]; pct = _r["med"] * 100
        _lead = (f"{_nm}の★4.3以上の宿{len(rows)}軒|"
                 f"いちばん安い2泊は、金・土の2泊より<b>約{_r['yen']:,.0f}円（{pct:.0f}%）安い</b>|"
                 f"最安：{esc(H[b0[1]]['name'])}の{lab(b0[2])}から2泊・<b>{yen(b0[0])}</b>（2名・2泊の合計）")
        _title = f"{_nm}、2泊するならこの2日｜金土より{pct:.0f}%安い2泊を宿ごとに｜YASUMIBI"
        _desc = (f"{_nm}の★4.3以上・{_pl}の宿{len(rows)}軒で、2泊の合計がいちばん安くなる2日を宿ごとに。"
                 f"金・土の2泊より約{_r['yen']:,.0f}円（{pct:.0f}%）安い。毎日更新。")
        its = [item(i + 1, no, yen(t), f"{lab(d)}〜2泊（2名合計）", (f"金・土の2泊より <b>{f - t:,.0f}円安い</b>" if f > t else ""), d, 2)
               for i, (t, no, d, f) in enumerate(rows)]
        _body = sec("2泊の合計が安い順", "続けて2泊できる日だけで計算しています。", ol(its, 8))
        _note += "2泊とも同じ最安プランで計算した目安（連泊プランで変わることがあります）。金・土の2泊＝金曜から2泊の合計の真ん中の値（この先半年）。"
    elif _t == "doyou":
        rows = _r["rows"]; med = _r["med"] * 100
        _lead = (f"{_nm}の宿の土曜泊は、日〜木曜泊より<b>約{med:.0f}%高い</b>|"
                 f"土曜でも10%以内しか上がらない宿：<b>{len(rows)}軒</b>")
        _title = f"土曜でも安い、{_nm}の宿｜土曜の値上がり10%以内の{len(rows)}軒｜YASUMIBI"
        _desc = (f"{_nm}の★4.3以上・{_pl}の宿の土曜泊は、日〜木曜泊より約{med:.0f}%高い。土曜でも10%以内しか上がらない{len(rows)}軒と、"
                 f"いちばん安い土曜を毎日更新。土日しか休めない人へ。")
        def _up(u): r = round(u * 100); return f"+{r}%" if r > 0 else (f"−{-r}%" if r < 0 else "±0%")
        its = [item(i + 1, no, yen(v), f"いちばん安い土曜 {lab(d)}", (f"土曜泊の平均は、日〜木曜泊の平均より{round(up * 100)}%高い" if round(up * 100) > 0 else "土曜泊も、日〜木曜泊とほぼ同じ料金"), d)
               for i, (up, no, sm, wm, d, v) in enumerate(rows)]
        _body = sec("土曜でも値上がりが小さい宿", f"{_nm}で料金のある{_r['all']}軒のうち|土曜泊が、日〜木曜泊より<b>10%以内</b>しか高くない宿|並びは、いちばん安い土曜の料金が安い順", ol(its, 8))
        _note += "上がる割合＝土曜泊の平均÷日〜木曜泊の平均。"
    write(_sl, page(_sl, _a, AF.IMG[_a], _eb, _h1, _lead, _body + af_related(_a, _sl), _note, title=_title, desc=_desc))
    made.append(_sl)

# ---- データ特集：土曜と平日で、宿代はいくら違う？（2026/12/15。引用される数字のページ。毎日の料金から毎日作り直す。料金はためない）
def _plain_week(sat):
    """土曜 sat の週（日曜泊〜木曜泊・土曜泊・日曜泊）に、祝日も年末年始もないか"""
    if (sat.month == 12 and sat.day >= 20) or (sat.month == 1 and sat.day <= 12): return False   # 年末年始の前後の週は、ふだんの週にしない（連休ページと同じ考え方）
    return not any(jp_holidays.name(sat + dt.timedelta(days=k)) or nyr(sat + dt.timedelta(days=k)) for k in range(-6, 3))
def data_youbi():
    nos = [no for no, h in H.items() if not is_b(h["area"])]          # 2食付きの宿だけ（朝食付きのエリアは混ぜない）
    sats = []; d = max(TODAY + dt.timedelta(days=1), WINDOW_START)
    while d <= WINDOW_END - dt.timedelta(days=1):
        if d.weekday() == 5 and d - dt.timedelta(days=6) > TODAY and _plain_week(d): sats.append(d)
        d += dt.timedelta(days=1)
    per = {}   # 宿ごと：(土曜−その週のいちばん安い平日 の真ん中, 土曜÷平日 の真ん中, 土曜−日曜 の真ん中, いちばん差が大きい週)
    for no in nos:
        src = PRH.get(str(no), {}); g = []; r = []; su = []; wks = []
        for sa in sats:
            vs = int(src.get(sa.isoformat(), 0) or 0)
            if not vs: continue
            wk = [(int(src.get((sa - dt.timedelta(days=k)).isoformat(), 0) or 0), sa - dt.timedelta(days=k)) for k in range(2, 7)]
            wk = [x for x in wk if x[0]]
            if wk:
                v, wd = min(wk, key=lambda x: (x[0], x[1])); g.append(vs - v); r.append(vs / v); wks.append((vs - v, sa, vs, wd, v))
            vu = int(src.get((sa + dt.timedelta(days=1)).isoformat(), 0) or 0)
            if vu: su.append(vs - vu)
        if len(g) >= 4:
            mg = statistics.median(g)
            ex = min(wks, key=lambda w: (abs(w[0] - mg), w[1]))   # 例に出す週は、その宿のふだんの差にいちばん近い週（特別に高い土曜を例にしない）
            per[no] = (mg, statistics.median(r), statistics.median(su) if len(su) >= 4 else None, ex)
    return per, sats
_per, _sats = data_youbi()
if len(_per) >= 100:
    def _man(v):
        v = int(round(v, -2)); m, k = divmod(v, 10000)
        return (f"{m}万{k:,}円" if k else f"{m}万円") if m else f"{k:,}円"
    gs = [x[0] for x in _per.values()]; rs = [x[1] for x in _per.values()]; ss = [x[2] for x in _per.values() if x[2] is not None]
    G, R, S_ = statistics.median(gs), statistics.median(rs), statistics.median(ss)
    big = sum(1 for x in gs if x >= 10000) / len(gs)
    su_big = sum(1 for x in ss if x >= 5000) / len(ss)
    # エリア別（宿が8軒以上）
    by = {}
    for no, x in _per.items(): by.setdefault(H[no]["area"], []).append(x[0])
    ar = sorted([(AREA_JA.get(a, a), statistics.median(v), len(v), a) for a, v in by.items() if len(v) >= 8], key=lambda r: -r[1])
    s0, s1 = _sats[0], _sats[-1]
    ans = (f'<div class="rp-ans dt-ans"><ul>'
           f'<li>土曜泊は、その週のいちばん安い平日より<b>約{_man(G)}高い</b>（2名1泊2食・約{round((R - 1) * 100)}%高い）</li>'
           f'<li>土曜と平日で<b>1万円以上</b>違う宿：<b>{big * 100:.0f}%</b>（{len(gs):,}軒のうち{sum(1 for x in gs if x >= 10000):,}軒）</li>'
           f'<li>同じ週末の土曜泊→日曜泊にずらすと：<b>約{_man(S_)}安い</b>（5,000円以上安くなる宿 {su_big * 100:.0f}%）</li>'
           f'<li>差がいちばん大きいエリア：<b>{esc(ar[0][0])}</b>（約{_man(ar[0][1])}）</li></ul></div>')
    top = ar[:15]
    arl = bars([(a, v, "") for a, v, n, k in top], fmt=lambda v: f"約{_man(v)}").replace(' class="w lo"', ' class="w"')   # 15位は「安い」ではないので緑にしない
    rest_ = "".join(f'<li><span>{esc(a)}</span><b>約{_man(v)}</b></li>' for a, v, n, k in ar[15:])
    arsec = sec("エリア別：土曜と平日の差が大きい順", f"宿が8軒以上あるエリア（{len(ar)}エリア）の、土曜とその週のいちばん安い平日の差（2名1泊2食）。", arl
                + (f'<details class="rmore"><summary>{len(top) + 1}位から見る</summary><ol class="dt-rest" start="{len(top) + 1}">{rest_}</ol></details>' if rest_ else ""))
    hs = sorted(((x[0], no, x[3]) for no, x in _per.items()), key=lambda r: -r[0])[:10]
    its = [item(i + 1, no, yen(b[4]), f"平日 {lab(b[3])}", f"同じ週の土曜（{lab(b[1])}・{yen(b[2])}）より <b>{b[0]:,}円安い</b>", b[3]) for i, (g, no, b) in enumerate(hs)]
    body = (ans + arsec
            + sec("平日にずらすと差が大きい宿", "土曜とその週の平日の差が、ふだんから大きい宿。例は、その宿のふだんの差に近い週。", ol(its, 5)))
    from common import takai_cards as _tcs
    _tc = _tcs("../../")   # 街のホテルの高い日へ（2026/12/15 リンク元を足す）
    if _tc: body += sec("街のホテルには、曜日とは別に「高い日」がある", "雪まつりや大学入試と同じ時期など、ふだんの同じ曜日より大きく上がる日。街ごとに、ホテルが高い日と安い日をまとめました（1泊朝食付き）。", _tc)
    fine = (f'<p class="fine dt-fine">比べ方：楽天トラベルの、2名1室・1泊2食付きの、その日いちばん安いプラン（税込）。掲載している口コミ★4.3以上・2食付きの宿{len(gs):,}軒の、'
            f'{s0.month}/{s0.day}〜{s1.month}/{s1.day}の土曜{len(_sats)}週（祝日のある週・年末年始の前後は除く）の料金を、{TODAY.year}年{TODAY.month}月{TODAY.day}日に計算。'
            f'差は宿ごとに出し、全体はその真ん中の値。毎日計算しなおしています。宿の写真：楽天トラベル。</p>')
    _t = f"土曜と平日で、宿代はいくら違う？（2027年版）｜土曜は約{_man(G)}高い｜YASUMIBI"
    _d = (f"口コミ★4.3以上の宿{len(gs):,}軒の料金で比べると、土曜泊はその週のいちばん安い平日より約{_man(G)}（約{round((R - 1) * 100)}%）高い。"
          f"1万円以上違う宿は{big * 100:.0f}%。土曜→日曜にずらすと約{_man(S_)}安い。エリア別の差も、毎日の料金から計算しています。")
    import listdata as _L
    _img = next((_L.AREA_IMG[k] for a, v, n, k in ar if _L.AREA_IMG.get(k)), "hakone-fuji-ship.jpg")   # 差がいちばん大きいエリアの写真（無ければ次のエリア）
    _ia = next((a for a, v, n, k in ar if _L.AREA_IMG.get(k)), "箱根")
    write("doyou-heijitsu", page("doyou-heijitsu", "hakone", _img, "全国・データ", "土曜と平日で、宿代はいくら違う？（2027年版）",
          f"全国の口コミ★4.3以上の宿{len(gs):,}軒で、土曜泊とその週の平日を比べました。", body, "",
          place="全国", place_href="ranking/", title=_t, desc=_d, fine=fine,
          cover_sm=os.environ.get("DATA_COVER", "B") == "B", cover_alt=f"{_ia}の風景"))
    made.append("doyou-heijitsu")
    print("data youbi", len(gs), "G", G, "R", R, "S", S_, "big", big, "areas", len(ar), ar[:3], "sats", len(_sats), s0, s1)

# ---- 全国のまとめ：国内旅行が安い時期はいつ？（エリア別・この先半年）2026/12/15。エリアページの「安い時期」と同じ数字（area_facts）
from common import area_facts as _afacts, AREAS as _AREAS
def yasui_jiki():
    rows = []; rel = {}
    for a in _AREAS:
        nos = [h["no"] for h in HOTELS if h["area"] == a["key"]]
        if len(nos) < 5: continue
        f = _afacts(a["key"], nos)
        if not f or not f.get("lows"): continue
        # 今月は残りが少なく、これから予定を立てる月ではないので外す（月の後半なら。2026/12/15）
        ms = {k: v for k, (v, n, ok) in f["months"].items() if ok and not (k == (TODAY.year, TODAY.month) and TODAY.day > 10)}
        if len(ms) < 3: continue
        av = statistics.mean(ms.values())
        for k, v in ms.items(): rel.setdefault(k, []).append(v / av)
        od = sorted(ms, key=lambda k: (ms[k], k)); lo, hi = od[0], od[-1]
        lows = [lo[1]] + [k[1] for k in od[1:2] if ms[k] <= ms[lo] * 1.03]
        rows.append(dict(key=a["key"], nm=AREA_JA[a["key"]], region=a["region"], lows=lows, high=hi[1] if ms[hi] > ms[lo] else None,
                         mdiff=int(round((ms[hi] - ms[lo]) / 100.0)) * 100, n=len(nos)))
    return rows, rel
_yr, _yrel = yasui_jiki()
if len(_yr) >= 30:
    cnt = collections.Counter(r["lows"][0] for r in _yr)
    mons = sorted(_yrel)   # (年, 月)
    mrow = [(f"{m}月", statistics.median(_yrel[(y, m)]), "") for y, m in mons if len(_yrel[(y, m)]) >= 20]
    top_m, top_n = cnt.most_common(1)[0]
    hi_c = collections.Counter(r["high"] for r in _yr if r["high"]).most_common(1)[0]
    lo_rel = min(mrow, key=lambda x: x[1]); hi_rel = max(mrow, key=lambda x: x[1])
    ans = (f'<div class="rp-ans dt-ans"><ul>'
           f'<li>いちばん安い月がもっとも多いのは<b>{top_m}月</b>（{len(_yr)}エリアのうち{top_n}エリア）</li>'
           f'<li>全国の宿代は、{lo_rel[0]}がいちばん安く、{hi_rel[0]}より<b>約{round((1 - lo_rel[1] / hi_rel[1]) * 100)}%安い</b></li>'
           f'<li>いちばん高い月がもっとも多いのは{hi_c[0]}月（{hi_c[1]}エリア）</li></ul></div>')
    bar = bars([(lb, v * 100, "") for lb, v, _ in mrow], fmt=lambda v: f"{v:.0f}")
    msec = sec("月ごとの宿代（全国）", "エリアごとに、半年の平均を100としたときの月ごとの宿代。数字が小さいほど安い月です。", bar.replace(' class="w lo"', ' class="w lo"'))
    # エリア一覧（/areas/）は地方ごと。ここは「いちばん安い月」ごとにまとめる（◯月に安い旅行先、で探す人へ。/areas/ と同じ並びにしない）
    bym = {}
    for r in _yr: bym.setdefault(r["lows"][0], []).append(r)
    order_m = [m for _, m in mons]
    lst = ""
    for m in sorted(bym, key=lambda m: order_m.index(m) if m in order_m else 99):
        rs = sorted(bym[m], key=lambda r: (-r["mdiff"], r["nm"]))
        lis = "".join(f'<li><a href="../../areas/{r["key"]}/?ym={next(f"{y}-{mm:02d}" for y, mm in mons if mm == m)}"><span class="yj-n">{esc(r["nm"])}</span>'
                      f'<span class="yj-v">{("高い" + str(r["high"]) + "月より約" + format(r["mdiff"], ",") + "円安い") if r["high"] and r["mdiff"] >= 1000 else "月による差が小さい"}</span></a></li>' for r in rs)
        lst += f'<h3 class="gr-h">{m}月がいちばん安いエリア（{len(rs)}）</h3><ul class="yj-l">{lis}</ul>'
    body = (ans + msec + f'<section class="rsec"><h2>いちばん安い月ごとの、エリア</h2><p class="rlead">差は、いちばん高い月とくらべた宿代（2名・宿ごとの月のいちばん安い日の真ん中の値）。押すと、その月の安い日と宿が見られます。</p>{lst}'
            f'<p class="gd-next"><a href="../../areas/">地方ごとのエリア一覧（安い月と最安値）を見る →</a></p></section>')
    s0 = f"{mons[0][1]}月〜{mons[-1][1]}月"
    fine = (f'<p class="fine dt-fine">比べ方：楽天トラベルの、2名1室・1泊2食付き（街のエリアは1泊朝食付き）の、その日いちばん安いプラン（税込）。掲載している口コミ★4.3以上の宿の、'
            f'この先半年（{s0}・年末年始は除く）の料金で、宿ごとの「その月のいちばん安い日」の真ん中の値をエリアごとにくらべています。'
            f'{TODAY.year}年{TODAY.month}月{TODAY.day}日に計算・毎日計算しなおしています。料金が出ている宿が少ない月はくらべていません。</p>')
    _t = f"国内旅行が安い時期はいつ？エリア別の安い月（{s0}）｜{len(_yr)}エリアを毎日比較｜YASUMIBI"
    _d = (f"国内旅行の宿がいちばん安い月を、全国{len(_yr)}エリアの口コミ★4.3以上の宿の料金でくらべました。いちばん安い月がもっとも多いのは{top_m}月。"
          f"エリアごとの安い月と高い月を一覧に。楽天トラベルの料金から毎日更新。")
    write("yasui-jiki", page("yasui-jiki", "hakone", "hakone-fuji-ship.jpg", "全国・データ", "国内旅行が安い時期はいつ？（エリア別）",
          f"全国{len(_yr)}エリアの宿の料金を、この先半年（{s0}）の月ごとにくらべました。", body, "",
          place="全国", place_href="areas/", title=_t, desc=_d, fine=fine, cover_sm=True, cover_alt="箱根の風景"))
    made.append("yasui-jiki")
    print("yasui-jiki", len(_yr), "top", top_m, top_n, mrow)

print("specials built", made)
