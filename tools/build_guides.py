"""検索から入ってくる人向けの3ページを作る（毎日自動で作り直す）。

- /renkyu/2027/  2027年の連休カレンダー（祝日・有給を足した連休・その連休のいちばん安い日）
- /otoku-days/   楽天トラベルで、さらに安くなる日（5と0のつく日・スーパーSALE・楽天カード）
- /weekend/      今週末・来週末に泊まれる神日（直前）
"""
import os, sys, json, html, hashlib, statistics, datetime as dt, urllib.parse, calendar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import is_b, plan_s, plan_l, COND_PLAN, place_of, bk_attr, camp_live, CARD_CAMP, camp_link
from common import (site_header, tabbar, footer, og_meta, OUT, DATA, AREA_JA, HOTELS, PRH, ASOF,
                    WINDOW_START, WINDOW_END, TODAY, CARD_AFF)
import jp_holidays

AFF = "589faade.b97f81b7.589faadf.010fa421"
INFO = json.load(open(f"{DATA}/hotel_info_20261021.json"))["hotels"]
WD = "月火水木金土日"
H = {h["no"]: h for h in HOTELS if str(h["no"]) in INFO and not is_b(h["area"])}   # 2食付きの宿だけで比べる（朝食付きは混ぜない）
built = set(os.listdir(f"{OUT}/hotels")) if os.path.isdir(f"{OUT}/hotels") else set()


def esc(s): return html.escape(str(s), quote=True)
def yen(v): return "¥{:,}".format(int(v))
def lab(d): return f"{d.month}/{d.day}({WD[d.weekday()]})"
def day(n): return dt.timedelta(days=n)
def ver(*files):
    h = hashlib.md5()
    for f in files: h.update(open(f"{OUT}/assets/{f}", "rb").read())
    return h.hexdigest()[:8]


def aff(u):
    q = urllib.parse.quote(u, safe="")
    return f"https://hb.afl.rakuten.co.jp/hgc/{AFF}/?pc={q}&m={q}"


def rk_link(no, d):
    e = d + day(1)
    return aff(f"https://hotel.travel.rakuten.co.jp/hotelinfo/plan/{no}?f_nen1={d.year}&f_tuki1={d.month}&f_hi1={d.day}"
               f"&f_nen2={e.year}&f_tuki2={e.month}&f_hi2={e.day}&f_heya_su=1&f_otona_su=2")


def price(no, d):
    return int(PRH.get(str(no), {}).get(d.isoformat(), 0) or 0)


def sat_median(no):
    v = [int(p) for k, p in PRH.get(str(no), {}).items() if p and WINDOW_START.isoformat() <= k <= WINDOW_END.isoformat()
         and dt.date.fromisoformat(k).weekday() == 5]
    return statistics.median(v) if len(v) >= 4 else 0


def all_median(no):
    v = [int(p) for k, p in PRH.get(str(no), {}).items() if p and WINDOW_START.isoformat() <= k <= WINDOW_END.isoformat()]
    return statistics.median(v) if len(v) >= 10 else 0


def item(i, no, d, p, base, sub):
    h = H[no]; info = INFO[str(no)]
    hp = f"{base}hotels/{h['slug']}/" if h["slug"] in built else None
    name = f'<a class="rn" href="{hp}">{esc(h["name"])}</a>' if hp else f'<span class="rn">{esc(h["name"])}</span>'
    return f"""<li class="ri">
  <span class="rk">{i}</span>
  <img class="rt" src="{esc(info.get('thumb',''))}" alt="" loading="lazy" width="96" height="64">
  <div class="rb">
    {name}<span class="rm">{esc(place_of(h))}｜★{h.get('avg',0):.2f}</span>
    <div class="rv"><b>{yen(p)}</b><span>{lab(d)}泊・2名{plan_s(h['area'])}</span></div>
    {sub}
  </div>
  <a class="rgo" href="{esc(rk_link(no, d))}"{bk_attr(no, d)} target="_blank" rel="noopener sponsored">楽天トラベルで見る</a>
</li>"""


def page(path, title, desc, crumb, body, base, extra_js=""):
    v = ver("site.css"), ver("hotel.css"), ver("top.css", "otoku.css", "rank.css")
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="index,follow">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{og_meta(esc(title), esc(desc), path)}<link rel="canonical" href="https://yasumibi.com/{path}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..900&display=swap" media="print" onload="this.media='all'"><noscript><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..900&display=swap"></noscript>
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
<main class="gin ok rkp gd">
  <nav class="crumb" aria-label="現在地"><a href="{base}">ホーム</a><span aria-hidden="true">›</span><span>{esc(crumb)}</span></nav>
  {body}
</main>
""" + footer(base) + tabbar(base, "") + extra_js + "</body></html>\n"


def write(path, s):
    os.makedirs(f"{OUT}/{path}", exist_ok=True)
    open(f"{OUT}/{path}index.html", "w", encoding="utf-8").write(s)


# =====================================================================
# ① 2027年の連休カレンダー
# =====================================================================
Y = 2027


def nyr(d): return (d.month == 12 and d.day >= 29) or (d.month == 1 and d.day <= 3)
def hol(d): return jp_holidays.name(d) or ("年末年始" if nyr(d) else "")
def rest(d): return d.weekday() >= 5 or bool(hol(d))


def run_of(d):
    a = b = d
    while rest(a - day(1)): a -= day(1)
    while rest(b + day(1)): b += day(1)
    return a, b


def extend(a, b, k):
    """[a,b] を含み、平日を k 日まで休んで作れるいちばん長い連休 (始め, 終わり, 休む日)。"""
    best = (a, b, [])
    for s in range(0, 12):
        for e in range(0, 12):
            x, y = a - day(s), b + day(e)
            work = [x + day(i) for i in range((y - x).days + 1) if not rest(x + day(i))]
            if len(work) > k: continue
            ln, bl = (y - x).days + 1, (best[1] - best[0]).days + 1
            if ln > bl or (ln == bl and len(work) < len(best[2])): best = (x, y, work)
    return best


def nick(a, b):
    ds = [a + day(i) for i in range((b - a).days + 1)]
    if any(d.month == 5 and d.day in (3, 4, 5) for d in ds): return "ゴールデンウィーク"
    if any(nyr(d) for d in ds): return "年末年始"
    if any(d.month == 9 and hol(d) for d in ds) and (b - a).days >= 4: return "シルバーウィーク"
    names = sorted({hol(d) for d in ds if hol(d) and hol(d) != "振替休日"}, key=lambda n: min(d for d in ds if hol(d) == n))
    return "・".join(names)


def events():
    """祝日・年末年始を含む休みのかたまりごとに、有給0〜3日での最長連休。"""
    out = []; seen = set()
    d = dt.date(Y - 1, 12, 26)
    while d <= dt.date(Y, 12, 31):
        if hol(d) and d not in seen:
            a, b = run_of(d)
            for i in range((b - a).days + 1): seen.add(a + day(i))
            opts = [extend(a, b, k) for k in (1, 2, 3)]
            out.append(dict(a=a, b=b, n=(b - a).days + 1, opts=opts))
        d += day(1)
    # 同じ連休に行き着く、となりのかたまりはまとめる
    merged = []
    for e in out:
        if merged and any(o[0] <= merged[-1]["b"] + day(1) and o[1] >= merged[-1]["a"] for o in e["opts"][1:]) \
                and e["opts"][-1][:2] == merged[-1]["opts"][-1][:2]:
            m = merged[-1]
            if e["n"] > m["n"]: m.update(a=e["a"], b=e["b"], n=e["n"])
            m["opts"] = [max(x, y, key=lambda o: ((o[1] - o[0]).days, -len(o[2]))) for x, y in zip(m["opts"], e["opts"])]
            continue
        merged.append(e)
    return [e for e in merged if e["b"].year >= Y or e["b"] >= dt.date(Y, 1, 1)]


def good(o, n):
    """有給1日あたり、休みが2日以上のびる足し方だけをおすすめにする。"""
    return o[2] and (o[1] - o[0]).days + 1 - n >= 2 * len(o[2])


def strip(a, b, leaves):
    cells = ""; d = a
    while d <= b:
        k = "pl" if d in leaves else ("hd" if hol(d) else ("we" if d.weekday() >= 5 else ""))
        t = "有給" if d in leaves else (hol(d) or "休み")
        cells += f'<li class="{k}"><span class="rs-d">{d.month}/{d.day}</span><span class="rs-w">{WD[d.weekday()]}</span><span class="rs-t">{esc(t)}</span></li>'
        d += day(1)
    return f'<ol class="rstrip" aria-label="連休の日程">{cells}</ol>'


def cheapest_nights(a, b, n=3):
    nights = [a + day(i) for i in range((b - a).days) if WINDOW_START <= a + day(i) <= WINDOW_END and a + day(i) > TODAY]
    rows = []
    for no in H:
        pv = [(d, price(no, d)) for d in nights if price(no, d)]
        if pv:
            d, p = min(pv, key=lambda x: (x[1], x[0])); rows.append((p, d, no))
    rows.sort()
    return rows[:n], bool(nights)


def shows_from(d):
    """その日付の料金を出し始める月（掲載は今月から6か月分）。"""
    m = d.year * 12 + d.month - 1 - 5
    return f"{m // 12}年{m % 12 + 1}月" if m // 12 != TODAY.year else f"{m % 12 + 1}月"


RP = [   # slug, 呼び名, 見出しの呼び名, 表に出す夜（はじめ, おわり）, 祝日の日（この連休を指す日）
    dict(slug="nenmatsu-2026", nm="年末年始", h1="2026〜2027年の年末年始", key=dt.date(2026, 12, 31),
         n0=dt.date(2026, 12, 26), n1=dt.date(2027, 1, 4), ym="2027-01"),
    # 優先2（12/15）：表に出す夜は、有給を足していちばん長くなる連休の、はじめの夜から最後の前の夜まで（n0・n1 を書かないとき）
    dict(slug="seijin", nm="成人の日", h1="2027年の成人の日", key=dt.date(2027, 1, 11)),
    dict(slug="kenkoku", nm="建国記念の日", h1="2027年の建国記念の日", key=dt.date(2027, 2, 11)),
    dict(slug="tenno", nm="天皇誕生日", h1="2027年の天皇誕生日", key=dt.date(2027, 2, 23)),
    dict(slug="shunbun", nm="春分の日", h1="2027年の春分の日", key=dt.date(2027, 3, 21)),
    dict(slug="gw", nm="ゴールデンウィーク", h1="2027年のゴールデンウィーク", key=dt.date(2027, 5, 3),
         n0=dt.date(2027, 4, 29), n1=dt.date(2027, 5, 8), ym="2027-05"),
    # 優先3（12/15）：料金がまだ出ない連休は、連休の答え（何連休・有給の足し方）だけで先に出す。料金は出た日から自動で入る
    dict(slug="umi", nm="海の日", h1="2027年の海の日", key=dt.date(2027, 7, 19)),
    dict(slug="obon", nm="山の日・お盆", h1="2027年の山の日・お盆", key=dt.date(2027, 8, 11)),
    dict(slug="sw", nm="シルバーウィーク", h1="2027年のシルバーウィーク", key=dt.date(2027, 9, 20)),
    dict(slug="sports", nm="スポーツの日", h1="2027年のスポーツの日", key=dt.date(2027, 10, 11)),
    dict(slug="bunka", nm="文化の日", h1="2027年の文化の日", key=dt.date(2027, 11, 3)),
    dict(slug="kinro", nm="勤労感謝の日", h1="2027年の勤労感謝の日", key=dt.date(2027, 11, 23)),
    dict(slug="nenmatsu", nm="年末年始（2027〜28）", h1="2027〜2028年の年末年始", key=dt.date(2027, 12, 31)),
]


def ev_section(e, base, i):
    o1, o2, o3 = e["opts"]
    gains = [o for o in (o1, o2, o3) if good(o, e["n"])]
    best = max(gains, key=lambda o: ((o[1] - o[0]).days, -len(o[2]))) if gains else (e["a"], e["b"], [])
    bx, by, bl = best
    bn = (by - bx).days + 1
    nm = nick(min([e["a"]] + [o[0] for o in e["opts"]]), max([e["b"]] + [o[1] for o in e["opts"]]))
    if e["a"].month == 8: nm += "（お盆休みと重なる会社も）"
    note = '<p class="rnote2">※年末年始（12/29〜1/3）がお休みの会社の場合。</p>' if any(nyr(e["a"] + day(k)) for k in range(e["n"])) else ""
    opts = ""
    for k, o in enumerate((o1, o2, o3), 1):
        ln = (o[1] - o[0]).days + 1
        if not good(o, e["n"]) or (k > 1 and ln == ((e["opts"][k - 2][1] - e["opts"][k - 2][0]).days + 1) and good(e["opts"][k - 2], e["n"])): continue
        opts += f'<li><span class="k">有給{len(o[2])}日</span><b>{ln}連休</b><span class="d">{lab(o[0])}〜{lab(o[1])}（休む日：{"・".join(lab(x) for x in o[2])}）</span></li>'
    opts = f'<ul class="lv">{opts}</ul>' if opts else ""
    rows, inwin = cheapest_nights(bx, by)
    if rows:
        hot = '<h3 class="gd-h3">この連休で、いちばん安い日</h3><ol class="rl">' + "".join(
            item(j + 1, no, d, p, base, "") for j, (p, d, no) in enumerate(rows)) + "</ol>"
    elif by < TODAY:
        hot = ""
    elif not inwin or bx > WINDOW_END:
        hot = f'<p class="gd-soon">宿の料金は<b>{shows_from(bx)}ごろ</b>から、ここに出ます。</p>'
    else:
        hot = ""
    base_s = f"{e['n']}連休" if e["n"] >= 2 else "祝日"
    pg = next((c for c in RP if e["a"] <= c["key"] <= e["b"] or any(o[0] <= c["key"] <= o[1] for o in e["opts"])), None)
    if pg: hot += f'<p class="gd-next"><a href="{pg["slug"]}/">{esc(pg["nm"])}の日ごとの宿泊料金を見る →</a></p>'
    return f"""<section class="rsec rky gd-ev" id="e{e['a']:%m%d}">
  <h2><span class="rky-l">{esc(nm)}</span><span class="rky-n">{'最大' if bl else ''}{bn}連休</span></h2>
  <p class="rlead">{lab(e['a'])}〜{lab(e['b'])}｜そのままで<b>{base_s}</b>{f'。有給{len(bl)}日取得で<b>{bn}連休</b>' if bl else ''}</p>
  {strip(bx, by, set(bl))}{note}
  {opts}
  {hot}
</section>"""


def mini_cal(m, leaves):
    first = dt.date(Y, m, 1); n = calendar.monthrange(Y, m)[1]
    cells = '<li class="e"></li>' * ((first.weekday() + 1) % 7)   # 日曜はじまり
    for i in range(n):
        d = first + day(i)
        k = "pl" if d in leaves else ("hd" if hol(d) and not nyr(d) else ("su" if d.weekday() == 6 else ("sa" if d.weekday() == 5 else "")))
        t = f' title="{esc(hol(d))}"' if hol(d) and not nyr(d) else (' title="有給をおすすめ"' if d in leaves else "")
        cells += f'<li class="{k}"{t}>{d.day}</li>'
    return f'<div class="mc"><h3>{m}月</h3><ol class="mc-h"><li class="su">日</li><li>月</li><li>火</li><li>水</li><li>木</li><li>金</li><li class="sa">土</li></ol><ol class="mc-g">{cells}</ol></div>'


def hub_list(evs, pages):
    """ハブの「連休ごと」の短い一覧。有給の日数（1〜3日）で、何連休になるかを切りかえる（文字はすべてHTML、JSは選ぶだけ）"""
    lis = ""; cnt = {1: 0, 2: 0, 3: 0}
    for e in evs:
        pg = next((r for r in pages if r["ev"]["a"] == e["a"]), None)
        nm = pg["nm"] if pg else nick(e["a"], e["b"])
        base_s = f'{lab(e["a"])}〜{lab(e["b"])}・そのままで{e["n"]}連休' if e["n"] >= 2 else f'{lab(e["a"])}・祝日の1日だけ'
        ks = ""
        for k in (1, 2, 3):
            o = e["opts"][k - 1]; ln = (o[1] - o[0]).days + 1
            if ln >= 4 and e["a"].year == Y: cnt[k] += 1   # 2027年に始まる連休だけ数える（上のまとめと同じ）
            ks += (f'<span class="rh-k k{k}">有給{len(o[2])}日（{"・".join(f"{x.month}/{x.day}" for x in o[2])}）で<b>{ln}連休</b></span>' if o[2] and ln > e["n"]
                   else f'<span class="rh-k k{k}">有給を足しても、のびません</span>')
        if pg and pg["lo"] is not None and pg["lo"]["r"] < 0:
            pr = f'<span class="rh-p">宿がいちばん安い日：<span class="kd-y">{lab(pg["lo"]["d"])}</span> ふだんの土曜より約{-round(pg["lo"]["r"] * 100)}%安い</span>'
        elif pg and pg["lo"] is None:
            pr = f'<span class="rh-p rh-s">宿の料金は{shows_from(pg["n0"])}ごろから</span>'
        else:
            pr = ""
        inner = f'<span class="rh-n">{esc(nm)}</span><span class="rh-d">{base_s}</span>{ks}{pr}'
        lis += (f'<li><a href="{pg["slug"]}/">{inner}<span class="rh-ar" aria-hidden="true">›</span></a></li>' if pg else f'<li><div>{inner}</div></li>')
    sel = "".join(f'<button type="button" data-k="{k}" aria-pressed="{"true" if k == 1 else "false"}">{k}日</button>' for k in (1, 2, 3))
    cn = "".join(f'<span class="rh-k k{k}">2027年に、有給{k}日取得で4連休以上になるのは<b>{cnt[k]}回</b></span>' for k in (1, 2, 3))
    js = ("<script>(function(){var w=document.getElementById('rh');if(!w)return;var bs=w.querySelectorAll('.rh-sel button');"
          "bs.forEach(function(b){b.addEventListener('click',function(){w.setAttribute('data-k',b.dataset.k);"
          "bs.forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false')});});});})();</script>")
    return (f'<section class="rsec rhb" id="rh" data-k="1"><h2>2027年の連休と、宿が安い日</h2>'
            f'<div class="rh-sel" role="group" aria-label="有給を何日使える？"><span>有給を何日使える？</span>{sel}</div>'
            f'<p class="rh-c">{cn}</p><ul class="rh-l">{lis}</ul>'
            f'<p class="gd-next">季節の旅行：<a href="../../kisetsu/2027/sotsugyo/">卒業旅行（2〜3月）</a>・<a href="../../kisetsu/2027/haruyasumi/">春休み（3/20〜4/5）</a>の、日ごとの宿泊料金 →</p></section>'), js


def build_2027(pages):
    evs = events()
    leaves = set()
    for e in evs:
        g = [o for o in e["opts"] if good(o, e["n"])]
        if g: leaves.update(max(g, key=lambda o: ((o[1] - o[0]).days, -len(o[2])))[2])
    hs = sorted((d, n) for d, n in jp_holidays.holidays(Y).items())
    three = [e for e in evs if e["n"] >= 3 and e["a"].year == Y]
    plus1 = [e for e in evs if (e["opts"][0][1] - e["opts"][0][0]).days + 1 >= 4 and e["a"].year == Y]   # 下の一覧の「有給1日」と同じ数え方（12/15）
    longest = max(evs, key=lambda e: ((e["opts"][0][1] - e["opts"][0][0]).days, -e["a"].toordinal()))
    ln1 = (longest["opts"][0][1] - longest["opts"][0][0]).days + 1
    base = "../../"
    cal = "".join(mini_cal(m, leaves) for m in range(1, 13))
    tbl = "".join(f'<tr><td>{d.month}月{d.day}日（{WD[d.weekday()]}）</td><td>{esc(n)}</td></tr>' for d, n in hs)
    secs, js = hub_list(evs, pages)
    body = f"""<header class="ok-hd"><h1>2027年の連休カレンダー</h1>
  <ul class="ld"><li>祝日：<b>{len(hs)}日</b></li><li>そのままで3連休以上：<b>{len(three)}回</b></li><li>有給1日取得で4連休以上：<b>{len(plus1)}回</b></li><li>有給1日取得でいちばん長い連休：{esc(nick(longest['opts'][0][0], longest['opts'][0][1]))}の<b>{ln1}連休</b></li></ul></header>
{secs}
<section class="rsec"><h2>2027年のカレンダー</h2>
  <p class="mc-lg"><span class="hd">祝日</span><span class="pl">有給をおすすめする日</span></p>
  <div class="mcs">{cal}</div>
</section>
<section class="rsec"><h2>2027年の祝日一覧（{len(hs)}日）</h2><table class="gd-t"><tbody>{tbl}</tbody></table>
  <ul class="rnote2 cond"><li>内閣府「国民の祝日について」（令和9年）と同じ日付です</li><li>年末年始は、12/29〜1/3を休みとして計算しています</li></ul></section>
<p class="gd-next"><a href="{base}renkyu/">この先半年の、有給1日でつくれる連休を見る →</a></p>
<p class="fine">※★4.3以上＝楽天トラベルの口コミ評価4.3以上（口コミ50件以上。ハイクラスの宿は20件以上・★4.6以上）の宿。大人2名・1室・1泊2食付きの最安プラン（2名合計・税込）。料金は楽天トラベルの{esc(ASOF)}時点のもので、毎日更新しています。宿の料金は、今月から6か月先の分まで出しています。宿の写真：楽天トラベル</p>"""
    t = "2027年の連休カレンダー｜祝日一覧と、有給で何連休になるか｜YASUMIBI"
    dsc = f"2027年の祝日{len(hs)}日と3連休・GW・シルバーウィーク・年末年始を一覧に。有給を何日足すと何連休になるかと、その連休でいちばん安く泊まれる日（口コミ★4.3以上の宿）がわかります。"
    write("renkyu/2027/", page("renkyu/2027/", t, dsc, "2027年の連休カレンダー", body, base, js))
    print("2027 built", len(evs), "events,", len(three), "3連休+,", len(plus1), "plus1, longest", ln1)


# =====================================================================
# ② 楽天トラベルで、さらに安くなる日
# =====================================================================
FIVE0 = "https://travel.rakuten.co.jp/camp/50luxday/"
MATSURI = "https://travel.rakuten.co.jp/coupon/special/matsuri/"
# スーパーSALE（楽天トラベル）。実績は公表された日程、先の回は例年の時期からの予想。
SALES = [(dt.date(2026, 3, 4), dt.date(2026, 3, 20), "実績"), (dt.date(2026, 6, 4), dt.date(2026, 6, 20), "実績"),
         (dt.date(2026, 9, 4), dt.date(2026, 10, 1), "実績"), (dt.date(2026, 12, 4), dt.date(2026, 12, 28), "決定"),   # 12月は4日20時〜28日9:59（楽天トラベルの公式ページで確認 2026/12/5。先行は1日10時から）
         (dt.date(2027, 3, 4), dt.date(2027, 3, 20), "予想"), (dt.date(2027, 6, 4), dt.date(2027, 6, 20), "予想")]
CHECKED = "2026年10月"


# 楽天のキャンペーン日程を予想して載せるのは禁止（楽天アフィリエイトのルール）。公表された日程だけを使う（2026/11/20）
SALES_ON = [x for x in SALES if x[2] != "予想"]


# ほかのセール（楽天の発表どおり）
OTHER_SALES = [("楽天トラベル ブラックフライデー", dt.date(2026, 11, 19), dt.date(2026, 12, 1), "11/19(木) 10:00〜12/1(火) 9:59", "国内の宿：クーポン併用で最大30%オフ", "https://travel.rakuten.co.jp/special/blackfriday/")]


def bf_on(d):
    return any(a <= d <= b for _, a, b, *_ in OTHER_SALES)


def sale_on(d):
    for a, b, k in SALES_ON:
        if a <= d <= (b or a): return k
    return ""


def big_cal(y, m):
    first = dt.date(y, m, 1); n = calendar.monthrange(y, m)[1]
    cells = '<li class="e"></li>' * ((first.weekday() + 1) % 7)
    for i in range(n):
        d = first + day(i)
        cls = []
        if d.day % 5 == 0: cls.append("f0")
        s = sale_on(d)
        if s: cls.append("ss")
        if bf_on(d): cls.append("bf")
        if d < TODAY: cls.append("past")
        if d == TODAY: cls.append("td")
        if d.weekday() == 6 or hol(d): cls.append("su")
        elif d.weekday() == 5: cls.append("sa")
        tag = '<i>5と0</i>' if d.day % 5 == 0 else ""
        cells += f'<li class="{" ".join(cls)}" data-d="{d.isoformat()}"><b>{d.day}</b>{tag}</li>'
    return f'<div class="bc"><h3>{y}年{m}月</h3><ol class="mc-h"><li class="su">日</li><li>月</li><li>火</li><li>水</li><li>木</li><li>金</li><li class="sa">土</li></ol><ol class="bc-g">{cells}</ol></div>'


def build_otoku_days():
    base = "../"
    y2, m2 = (TODAY.year + (TODAY.month == 12), TODAY.month % 12 + 1)
    cals = big_cal(TODAY.year, TODAY.month) + big_cal(y2, m2)
    nxt = next(TODAY + day(i) for i in range(0, 7) if (TODAY + day(i)).day % 5 == 0 and (TODAY + day(i)).day <= 30)
    up = next(((a, b, k) for a, b, k in SALES_ON if (b or a) >= TODAY), None)
    sale_rows = "".join(f'<tr><td>{a.year}年{a.month}月</td><td>{f"{a.month}/{a.day}〜{b.month}/{b.day}" if b else f"{a.month}/{a.day} 20時〜（終わりは始まってから載せます）"}</td><td>{"開催済み" if b and b < TODAY else "開催中" if b and a <= TODAY <= b else "開催決定"}</td></tr>'
                        for a, b, k in SALES_ON)
    other_rows = "".join(f'<tr><td><a href="{camp_link(u)}" target="_blank" rel="noopener sponsored" data-ev="bf">{n}</a><br><small>{x}</small></td><td>{w}</td></tr>' for n, a, b, w, x, u in OTHER_SALES if b >= TODAY)
    other_sec = ('''<section class="rsec"><h2>ほかのセール</h2>
  <table class="gd-t od-t"><thead><tr><th>セール</th><th>期間</th></tr></thead><tbody>''' + other_rows + '''</tbody></table>
  <p class="rnote2">※割引率は「最大」の値です。宿やクーポンによって違います。出典：楽天グループの発表（2026/11/19）</p>
</section>
''') if other_rows else ""
    up_s = (f'次は<b>{up[0].month}月{up[0].day}日（{WD[up[0].weekday()]}）20時</b>から') if up else "<b>次の日程は発表待ち</b>"
    body = f"""<header class="ok-hd"><h1>楽天トラベルで、さらに安くなる日</h1>
  <p><b>泊まる日</b>は神日で決める。<b>予約する日</b>は「5と0のつく日」かスーパーSALE。<b>払う</b>のは楽天カード。この3つを重ねるのが、いちばん安い泊まり方です。</p></header>
<div class="od-now"><div><small>次の5と0のつく日</small><b id="od-next">{nxt.month}月{nxt.day}日（{WD[nxt.weekday()]}）</b><span id="od-left"></span></div>
  <div><small>楽天トラベル スーパーSALE</small><b>{up_s}</b></div></div>
<section class="rsec"><h2>予約するなら、この日</h2>
  <p class="od-lg"><span class="f0">5と0のつく日</span><span class="ss">スーパーSALE</span><span class="bf">ブラックフライデー</span></p>
  <div class="bcs">{cals}</div>
  <p class="rnote2">※カレンダーは「予約する日」です。泊まる日とは別に考えます。</p>
</section>
<section class="rsec od-steps"><h2>3つの重ね方</h2>
  <ol class="od-s">
    <li><span class="n">01</span><div><h3>泊まる日は、神日で決める</h3><p>同じ宿でも、日によって数万円ちがいます。まず、いちばん安い日（神日）を見つけます。</p><a class="od-a" href="{base}">神日を探す →</a></div></li>
    <li><span class="n">02</span><div><h3>予約は、5と0のつく日に</h3><ul class="cond"><li>毎月5・10・15・20・25・30日に、割引クーポンが出ます</li><li>クーポンを取ってから予約します</li><li>内容・対象の宿泊日は、回ごとに変わります</li></ul><a class="od-a" href="{esc(aff(FIVE0))}" target="_blank" rel="noopener sponsored">5と0のつく日のクーポンを見る →</a></div></li>
    <li><span class="n">03</span><div><h3>払うのは、楽天カードで事前決済</h3><ul class="cond"><li>楽天カードで事前決済：ポイント2倍</li>{'<li>予約前にエントリー：2.5倍（国内宿泊・' + CARD_CAMP['book_end_ja'] + 'までの予約）</li>' if camp_live() else ''}</ul><a class="od-a" href="{base}cards/">旅行に使うカードを比べる →</a></div></li>
  </ol>
</section>
{other_sec}<section class="rsec"><h2>スーパーSALE（年4回）</h2>
  <ul class="rlead ls"><li>2026年は<b>3月・6月・9月</b>に開催（どれも4日の夜から）</li><li>半額以下のセールプランが出ます</li><li>クーポンとも組み合わせられます</li></ul>
  <table class="gd-t od-t"><thead><tr><th>回</th><th>期間</th><th></th></tr></thead><tbody>{sale_rows}</tbody></table>
  <p class="rnote2">※楽天トラベルのSALEの期間です。楽天市場のSALEとは、終わりの日が違うことがあります。</p>
</section>
<section class="rsec"><h2>毎月の、ほかのクーポン</h2>
  <ul class="rlead ls"><li>毎月「クーポン祭」も開かれます</li><li>種類・条件は毎月変わるので、予約の前に確かめてください</li></ul>
  <p><a class="od-a" href="{esc(aff(MATSURI))}" target="_blank" rel="noopener sponsored">今月のクーポン祭を見る →</a></p>
</section>
<aside class="od-card"><p class="prtop"><span>PR</span></p>
  <h2>楽天トラベルで払うなら、楽天カード</h2>
  <p>年会費は永年無料。楽天トラベルの予約をカードで事前決済すると、ポイントが上乗せされます。</p>
  <a class="bcta" href="{esc(CARD_AFF)}" target="_blank" rel="noopener sponsored">楽天カードを見る</a>
</aside>
<p class="fine">※{CHECKED}時点で確認した内容です。キャンペーンの条件・期間・クーポンの内容は変わることがあります。予約の前に、楽天トラベルの公式ページで確認してください。</p>"""
    js = """<script>
(function(){var el=document.getElementById('od-next'),lf=document.getElementById('od-left');if(!el)return;
var n=new Date(Date.now()+9*3600e3),t=new Date(Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate()));
for(var i=0;i<8;i++){var d=new Date(t.getTime()+i*864e5),x=d.getUTCDate();if(x%5===0&&x<=30){var w='日月火水木金土'[d.getUTCDay()];
el.textContent=(d.getUTCMonth()+1)+'月'+x+'日（'+w+'）';lf.textContent=i===0?'今日です':'あと'+i+'日';break;}}
document.querySelectorAll('.bc-g li[data-d]').forEach(function(li){var d=li.getAttribute('data-d'),s=t.toISOString().slice(0,10);
li.classList.toggle('past',d<s);li.classList.toggle('td',d===s);});})();
</script>
"""
    t = "楽天トラベルで、さらに安くなる日｜5と0のつく日・スーパーSALEのカレンダー｜YASUMIBI"
    dsc = "楽天トラベルで安く予約できる日。毎月の5と0のつく日、年4回のスーパーSALE、楽天カードのポイントを、泊まる日（神日）と重ねて使う方法をカレンダーで。"
    write("otoku-days/", page("otoku-days/", t, dsc, "さらに安くなる日", body, base, js))
    print("otoku-days built")


# =====================================================================
# ③ 今週末・来週末に泊まれる神日
# =====================================================================
def weekend_list(d, n=8):
    rows = []
    for no in H:
        p = price(no, d)
        if not p: continue
        med = sat_median(no) if d.weekday() == 5 else all_median(no)
        if not med or p >= med: continue
        rows.append((-(med - p) / med, p, no, int(med)))
    rows.sort()
    return rows[:n]


def area_best(d):
    best = {}
    for no in H:
        p = price(no, d)
        if p and (H[no]["area"] not in best or p < best[H[no]["area"]][0]): best[H[no]["area"]] = (p, no)
    return best


def build_weekend():
    base = "../"
    sat0 = TODAY + day((5 - TODAY.weekday()) % 7)
    secs = ""
    for k, s in enumerate((sat0, sat0 + day(7))):
        lab_w = "今週末" if k == 0 else "来週末"
        nights = [x for x in (s - day(1), s, s + day(1)) if x >= TODAY and (x.weekday() in (4, 5) or hol(x + day(1)))]
        for d in nights:
            if d.weekday() == 6 and not hol(d + day(1)): continue
            if not any(price(no, d) for no in H): continue      # その日の料金をまだ取っていない
            rows = weekend_list(d)
            kind = "土曜" if d.weekday() == 5 else ("金曜" if d.weekday() == 4 else "連休中")
            ab = area_best(d)
            chips = "".join(f'<li><span>{esc(AREA_JA.get(a, a))}</span><b>{yen(p)}〜</b></li>'
                            for a, (p, no) in sorted(ab.items(), key=lambda x: x[1][0]))
            if rows:
                lst = '<ol class="rl">' + "".join(item(i + 1, no, d, p, base,
                    f'<div class="rk2">いつもの{kind}より <b>{yen(med - p)}</b> 安い（{int(-r * 100)}%）</div>')
                    for i, (r, p, no, med) in enumerate(rows)) + "</ol>"
            else:
                lst = '<p class="gd-soon">いつもより安い宿は、いまは見つかりませんでした。</p>'
            hd = f"・{esc(hol(d + day(1)))}の前" if hol(d + day(1)) else ""
            secs += f"""<section class="rsec wk" id="w{d:%m%d}">
  <h2><span class="rky-l">{lab_w}</span><span class="rky-n">{lab(d)}泊</span><span class="wk-k">{kind}{hd}</span></h2>
  <p class="rlead">いつもの{kind}より安くなっている宿（★4.3以上・空室のあるプランのみ）。</p>
  {lst}
  <details class="rmore"><summary>エリアごとの最安を見る</summary><ul class="wk-a">{chips}</ul></details>
</section>"""
    # 平日に休めるなら：この先14日
    wk = []
    for i in range(1, 15):
        d = TODAY + day(i)
        if rest(d + day(1)) or d.weekday() >= 5: continue
        for no in H:
            p = price(no, d); med = all_median(no)
            if p and med and p < med: wk.append(((p - med) / med, p, no, d, int(med)))
    wk.sort()
    used = set(); top = []
    for r in wk:
        if r[2] in used: continue
        used.add(r[2]); top.append(r)
        if len(top) == 6: break
    wday = '<ol class="rl">' + "".join(item(i + 1, no, d, p, base,
        f'<div class="rk2">この宿のふだんより <b>{yen(med - p)}</b> 安い（{int(-r * 100)}%）</div>')
        for i, (r, p, no, d, med) in enumerate(top)) + "</ol>" if top else ""
    if not secs: secs = '<section class="rsec"><p class="gd-soon">この2週間の週末の料金を取得しています。明日の更新から、ここに並びます。</p></section>'
    body = f"""<header class="ok-hd"><h1>今週末・来週末に泊まれる神日</h1>
  <ul class="ld"><li>この先2週間の週末で、<b>いつもの週末より安い</b>宿</li><li>★4.3以上の宿だけ・毎日更新</li></ul></header>
{secs}
<section class="rsec"><h2>平日に休めるなら（この先2週間）</h2>
  <p class="rlead">ふだんの料金と比べて、いちばん下がっている平日です。</p>{wday}</section>
<p class="gd-next"><a href="{base}renkyu/">有給1日でつくれる連休を見る →</a>　<a href="{base}otoku-days/">さらに安くなる日を見る →</a></p>
<p class="fine">※「いつもの土曜」＝その宿の、この先半年の土曜の料金の中央値。金曜・平日も同じように、その宿のふだんの料金と比べています。直前は空室が早く埋まります。予約の前に楽天トラベルで空室と料金を確認してください。★4.3以上＝楽天トラベルの口コミ評価4.3以上（口コミ50件以上。ハイクラスの宿は20件以上・★4.6以上）の宿。大人2名・1室・1泊2食付きの最安プラン（2名合計・税込）。料金は楽天トラベルの{esc(ASOF)}時点のものです。宿の写真：楽天トラベル</p>"""
    t = "今週末・来週末に泊まれる神日｜直前でも安い温泉宿｜YASUMIBI"
    dsc = "今週末・来週末に空室があって、いつもの週末より安くなっている口コミ★4.3以上の温泉宿を毎日更新。箱根・熱海・草津・由布院など、2名1泊2食付きの料金で比べられます。"
    write("weekend/", page("weekend/", t, dsc, "今週末・来週末の神日", body, base))
    print("weekend built", sat0)


# =====================================================================
# ①-2 連休ごとのページ（2026/12/15 決定：連休ページの作り直し案）
#   /renkyu/2027/<slug>/ 。「何連休？」の答えと、YASUMIBI にしかない「夜ごとの宿泊料金（ふだんの土曜とくらべて）」を出す
#   ふだんの土曜＝表に出す夜の前後にある、祝日でも連休でもない土曜（前2回・後2回。過ぎた日・料金がない日は、近い土曜で補う）
#   1軒ずつ「その夜の料金 ÷ ふだんの土曜（4回の中央値）」を出し、宿の中央値を％で見せる
# =====================================================================


def plain_sat(d):
    """祝日・年末年始・連休にかからない、ふつうの土曜（金曜も月曜も平日）"""
    if (d.month == 12 and d.day >= 20) or (d.month == 1 and d.day <= 6): return False   # 年末年始の前後は、ふだんの土曜にしない
    return d.weekday() == 5 and not hol(d) and not rest(d - day(1)) and not rest(d + day(2))


def usual_sats(n0, n1):
    """表の夜の前後の、ふつうの土曜を4回（料金が出ている日だけ）"""
    has = lambda d: d > TODAY and WINDOW_START <= d <= WINDOW_END
    bef = [n0 - day(i) for i in range(1, 120) if plain_sat(n0 - day(i)) and has(n0 - day(i))][:4]
    aft = [n1 + day(i) for i in range(1, 120) if plain_sat(n1 + day(i)) and has(n1 + day(i))][:4]
    pick = bef[:2] + aft[:2]
    rest_ = sorted(bef[2:] + aft[2:], key=lambda d: min(abs((d - n0).days), abs((d - n1).days)))
    while len(pick) < 4 and rest_: pick.append(rest_.pop(0))
    return sorted(pick)


def night_table(n0, n1):
    sats = usual_sats(n0, n1)
    nights = [n0 + day(i) for i in range((n1 - n0).days + 1)]
    rows = []
    for d in nights:
        rs = []; ps = []; cnt = 0
        for no in H:
            p = price(no, d)
            if not p: continue
            cnt += 1; ps.append(p)
            b = [price(no, s) for s in sats if price(no, s)]
            if len(b) >= 2: rs.append(p / statistics.median(b))
        r = statistics.median(rs) - 1 if len(rs) >= 30 else None
        rows.append(dict(d=d, r=r, cnt=cnt, med=statistics.median(ps) if ps else 0))
    return rows, sats


def pct(r):
    v = round(r * 100)
    return "±0%" if v == 0 else (f"+{v}%" if v > 0 else f"−{-v}%")


def nt_html(rows):
    ok = [x for x in rows if x["r"] is not None]
    lo = min(ok, key=lambda x: x["r"]) if ok else None
    th = td = ""
    for x in rows:
        d = x["d"]
        wk = " su" if d.weekday() == 6 or hol(d) else (" sa" if d.weekday() == 5 else "")
        if x["r"] is None:
            cls, v = " na", "—"
        else:
            cls = " lo" if x is lo else (" dn" if round(x["r"] * 100) < 0 else "")
            v = pct(x["r"])
        th += f'<th scope="col" class="{wk.strip()}">{d.month}/{d.day}<small>{WD[d.weekday()]}{"・祝" if hol(d) and not nyr(d) else ""}</small></th>'
        td += f'<td class="{cls.strip()}">{v}</td>'
    return (f'<div class="nt-w"><table class="nt"><caption class="sr">日ごとの宿泊料金（ふだんの土曜とくらべて）</caption>'
            f'<thead><tr><th scope="row">泊まる日</th>{th}</tr></thead><tbody><tr><th scope="row">ふだんの土曜とくらべて</th>{td}</tr></tbody></table></div>')


HC_ON = True   # 本人OK 2026/12/16
HC_BASE, HC_STAR = 70000, 4.5   # ハイクラス＝ふだんの土曜が2名1泊2食で¥70,000以上・口コミ★4.5以上（2026/12/16）


def hc_list(nights, sats, n=10):
    """ハイクラスだけど、連休中も値上がりしていない宿：連休の夜（休みの前の日）のいちばん安い日 ÷ その宿のふだんの土曜。上がり方の小さい順"""
    out = []
    for no, h in H.items():
        if h.get("avg", 0) < HC_STAR: continue
        b = [price(no, s) for s in sats if price(no, s)]
        if len(b) < 2 or statistics.median(b) < HC_BASE: continue
        bs = statistics.median(b)
        rs = [(price(no, d) / bs, d, price(no, d)) for d in nights if d > TODAY and price(no, d)]
        if rs: r, d, p = min(rs); out.append((r, -h.get("avg", 0), no, d, p, bs))
    out.sort()
    return [x for x in out if x[0] <= 1.10][:n]


def hc_say(r, bs):
    v = round((r - 1) * 100); b = f"ふだんの土曜 {yen(round(bs, -2))}"
    return f"{b}と同じ" if v == 0 else (f"{b}より{-v}%安い" if v < 0 else f"{b}より{v}%高いだけ")


def area_nights(n0, n1, top=12):
    """エリアごとに、この連休でいちばん安い夜（宿の料金の中央値がいちばん低い夜）"""
    nights = [n0 + day(i) for i in range((n1 - n0).days + 1) if n0 + day(i) > TODAY]
    by = {}
    for no, h in H.items(): by.setdefault(h["area"], []).append(no)
    out = []
    for a, nos in by.items():
        if len(nos) < 8: continue
        best = None
        for d in nights:
            ps = [price(no, d) for no in nos if price(no, d)]
            if len(ps) >= max(5, len(nos) // 3):
                m = statistics.median(ps)
                if best is None or m < best[1]: best = (d, m)
        if best: out.append((len(nos), a, best[0], best[1]))
    out.sort(reverse=True)
    return out[:top]


# ---- GWページの「GWで安く泊まれるエリア」（2026/12/15）。エリアごとに、宿ごとの その夜 ÷ その宿のふだんの土曜 の中央値
from common import LONG_HOLI, takai_list
GW_N0, GW_N1 = LONG_HOLI[0]["n0"], LONG_HOLI[0]["n1"]
GW_CORE = LONG_HOLI[0]["core"]   # 5連休の中の、混む日
# エリア×GWのページ（/renkyu/2027/gw/<エリア>/。tools/build_gw_area.py が作る）
from common import AREAS_GW


def area_gw_rows(nos, n0=GW_N0, n1=GW_N1, need=8):
    sats = usual_sats(n0, n1); rows = []
    for i in range((n1 - n0).days + 1):
        d = n0 + day(i); rs = []; cnt = 0
        for no in nos:
            p = price(no, d)
            if not p: continue
            cnt += 1
            b = [price(no, x) for x in sats if price(no, x)]
            if len(b) >= 2: rs.append(p / statistics.median(b))
        rows.append(dict(d=d, r=statistics.median(rs) - 1 if len(rs) >= need else None, cnt=cnt))
    return rows, sats


def gw_rank(h=None):
    """宿が8軒以上のエリアごとに：いちばん安い夜と割合、混む夜（GWは5/1〜5/4）の平均の割合"""
    h = h or LONG_HOLI[0]
    by = {}
    for x in HOTELS: by.setdefault(x["area"], []).append(x["no"])
    out = []
    for a, nos in by.items():
        if len(nos) < 8: continue
        rows, _ = area_gw_rows(nos, h["n0"], h["n1"])
        ok = [x for x in rows if x["r"] is not None]
        core = [x["r"] for x in ok if x["d"] in h["core"]]
        if not ok or len(core) < 3: continue
        lo = min(ok, key=lambda x: (x["r"], x["d"]))
        out.append(dict(area=a, lo=lo["d"], r=lo["r"], core=statistics.mean(core)))
    return out


def gw_rank_html(base, h=None):
    """GWで安く泊まれるエリア（2026/12/15 本人「ベストで」）：温泉地・観光地（1泊2食）と街（1泊朝食）を分ける。
    いっしょに並べると、出張が減ってGWに安くなる街のホテルが上を占めて、温泉地が見えなくなるため"""
    h = h or LONG_HOLI[0]
    rk = gw_rank(h)
    on = [x for x in rk if not is_b(x["area"])]; ct = [x for x in rk if is_b(x["area"])]
    if len(on) < 8: return ""
    href = lambda a: (f"{a}/" if a in AREAS_GW and os.path.isfile(f"{OUT}/renkyu/2027/{h['slug']}/{a}/index.html") else f"{base}areas/{a}/?ym={h['ym']}")
    cs = f"{h['core'][0].month}/{h['core'][0].day}〜{h['core'][-1].month}/{h['core'][-1].day}"
    def li(xs, f): return "".join(f'<li><a href="{href(x["area"])}"><span class="gr-n">{esc(AREA_JA.get(x["area"], x["area"]))}</span><span class="gr-v">{f(x)}</span></a></li>' for x in xs)
    v_lo = lambda x: f"{lab(x['lo'])}泊 <b class=\"dn\">土曜より約{-round(x['r'] * 100)}%安い</b>"
    def v_co(x):
        c = round(x["core"] * 100)
        return "<b>ふだんの土曜と同じくらい</b>" if abs(c) < 3 else (f"ふだんの土曜より<b class=\"up\">約{c}%高い</b>" if c > 0 else f"ふだんの土曜より<b class=\"dn\">約{-c}%安い</b>")
    lo8 = sorted(on, key=lambda x: (x["r"], x["area"]))[:8]
    co8 = sorted(on, key=lambda x: (x["core"], x["area"]))[:8]
    ct5 = sorted(ct, key=lambda x: (x["core"], x["area"]))[:5]
    bya = {x["area"]: x for x in rk}
    def _pv(a):   # エリアごとのページのカード：いちばん安い日と、ふだんの土曜とくらべた割合（2026/12/17）
        x = bya.get(a)
        if x and x.get("lo") and x["r"] <= -0.03: return f'<span class="ap-d">いちばん安い {lab(x["lo"])}泊</span><b class="dn">土曜より約{-round(x["r"] * 100)}%安い</b>'
        return f'<span class="ap-d">{h["short"]}の日ごとの宿泊料金</span>'
    from common import GW_GROUPS, GW_GROUP_OF
    _has = lambda a: os.path.isfile(f"{OUT}/renkyu/2027/{h['slug']}/{a}/index.html")
    _lst = []
    for a in AREAS_GW:   # まとめのページ（沖縄など）があれば、中のエリアのかわりに1枚で出す（2026/12/17）
        g = GW_GROUP_OF.get(a)
        x = g if g and _has(g) else a
        if x not in _lst and _has(x): _lst.append(x)
    if "okinawa" in GW_GROUPS and _has("okinawa") and "okinawa" in _lst: _lst.remove("okinawa"); _lst.insert(min(4, len(_lst)), "okinawa")   # 需要が大きいので前の方に
    def _pv2(a):
        if a not in GW_GROUPS: return _pv(a)
        rows, _ = area_gw_rows([x["no"] for x in HOTELS if x["area"] in GW_GROUPS[a][1]], h["n0"], h["n1"]); ok = [r for r in rows if r["r"] is not None]
        if not ok: return f'<span class="ap-d">{h["short"]}の日ごとの宿泊料金</span>'
        lo = min(ok, key=lambda r: (r["r"], r["d"]))
        return (f'<span class="ap-d">いちばん安い {lab(lo["d"])}泊</span><b class="dn">土曜より約{-round(lo["r"] * 100)}%安い</b>' if round(lo["r"] * 100) <= -3 else f'<span class="ap-d">{h["short"]}の日ごとの宿泊料金</span>')
    pg = "".join(f'<li><a href="{a}/"><span class="ap-n">{esc(GW_GROUPS[a][0] if a in GW_GROUPS else AREA_JA.get(a, a))}</span>{_pv2(a)}</a></li>' for a in _lst)
    return (f'<section class="rsec"><h2>{h["short"]}で安く泊まれるエリア</h2>'
            f'<p class="rlead">宿が8軒以上あるエリアを、ふだんの土曜（{h["short"]}の前後の、祝日や連休にかからない土曜）の料金とくらべました。</p>'
            f'<h3 class="gr-h">温泉地・観光地：安い日を選べば、とくに安いエリア</h3><ol class="gr-l">{li(lo8, v_lo)}</ol>'
            f'<h3 class="gr-h">温泉地・観光地：{cs}の混む日でも、上がりにくいエリア</h3><ol class="gr-l">{li(co8, v_co)}</ol>'
            + (f'<h3 class="gr-h">街のホテル：{cs}の混む日でも、上がりにくい街</h3><ol class="gr-l">{li(ct5, v_co)}</ol>' if len(ct5) >= 3 else "")
            + (f'<p class="rlead gr-tk">GW以外で、街のホテルが高い日・安い日：' + "・".join(f'<a href="{base}takai-hi/{x["area"]}/">{esc(x["nm"])}</a>' for x in _tk) + '</p>' if (_tk := takai_list()) else "")
            + f'<ul class="rlead ls"><li>割合は、エリアの宿ごとに、その日の料金とふだんの土曜の料金をくらべた中央値です</li>'
            f'<li>温泉地・観光地は1泊2食付き、街のホテルは1泊朝食付きの料金でくらべています</li></ul></section>'
            + (f'<section class="rsec"><h2>エリアごとの{h["short"]}のページ</h2><p class="rlead">いちばん安い日と、ふだんの土曜とくらべて何%安いか。</p><ul class="rp-ar ap">{pg}</ul></section>' if pg else ""))


def rp_page(cfg, prev, nxt):
    base = "../../../"
    # 連休そのもの（休みのかたまり）と、有給の足し方（ハブと同じ計算）
    ev = next(e for e in events() if e["a"] <= cfg["key"] <= e["b"] or any(o[0] <= cfg["key"] <= o[1] for o in e["opts"]))
    if cfg.get("n0"):
        n0, n1 = cfg["n0"], cfg["n1"]
    else:
        g = [o for o in ev["opts"] if (o[1] - o[0]).days + 1 > ev["n"]] + [(ev["a"], ev["b"], [])]
        n0 = min(o[0] for o in g)                                   # 足し方のどれかで休みになる夜を、ぜんぶ並べる
        n1 = max(max(o[1] for o in g) - day(1), n0 + day(1))
    rows, sats = night_table(n0, n1)
    ok = [x for x in rows if x["r"] is not None]
    lo = min(ok, key=lambda x: x["r"]) if ok else None
    hi = max(ok, key=lambda x: x["r"]) if ok else None
    opts = []; seen = {ev["n"]}   # 連休ごとのページでは、1日でも伸びる足し方はすべて出す（ハブは「1日で2日以上のびる」ものだけ）
    for o in ev["opts"]:
        ln = (o[1] - o[0]).days + 1
        if o[2] and ln not in seen: seen.add(ln); opts.append(o)
    nyr_note = any(nyr(ev["a"] + day(k)) for k in range(ev["n"]))
    # 答えのまとめ
    sm = (f'<li>そのままで：<b>{ev["n"]}連休</b>（{lab(ev["a"])}〜{lab(ev["b"])}）{"　※12/29〜1/3がお休みの場合" if nyr_note else ""}</li>' if ev["n"] >= 2
          else f'<li>そのままで：<b>祝日の1日だけ</b>（{lab(ev["a"])}）</li>')
    for o in opts:
        sm += f'<li>有給{len(o[2])}日取得で：<b>{(o[1] - o[0]).days + 1}連休</b>（{lab(o[0])}〜{lab(o[1])}）</li>'
    if lo is not None:
        sm += (f'<li>宿がいちばん安い日：<span class="kd-y">{lab(lo["d"])}泊</span> ふだんの土曜より<b>約{-round(lo["r"] * 100)}%安い</b></li>'
               if lo["r"] < 0 else f'<li>宿がいちばん安い日：<span class="kd-y">{lab(lo["d"])}泊</span>（ふだんの土曜と同じくらい）</li>')
        if hi is not lo and hi["r"] > 0:
            sm += f'<li>いちばん高い日：{lab(hi["d"])}泊 ふだんの土曜より約{round(hi["r"] * 100)}%高い</li>'
    else:
        sm += f'<li>宿の料金は<b>{shows_from(n0)}ごろ</b>から、ここに出ます</li>'
    # 夜ごとの表
    if ok:
        mx = max(x["cnt"] for x in rows)
        few = sorted([x for x in rows if x["cnt"] and x["cnt"] < mx * 0.8 and (rest(x["d"]) or rest(x["d"] + day(1)))], key=lambda x: x["cnt"])[:3]   # 満室が考えられるのは、休みの前の夜だけ
        fewn = (f'<li>{"・".join(lab(x["d"]) for x in sorted(few, key=lambda x: x["d"]))}は、料金が出ている宿が少なめです（満室が多いと見られます）</li>' if few else "")
        if few:   # 混みそうな日を答えの枠にも（「GW 混雑」で探す人へ。2026/12/16）
            sm += f'<li>混みそうな日（予想）：{"・".join(lab(x["d"]) + "泊" for x in sorted(few, key=lambda x: x["d"]))} 空室のある宿が少なめ</li>'
        nt = (f'<section class="rsec"><h2>日ごとの宿泊料金（ふだんの土曜とくらべて）</h2>{nt_html(rows)}'
              f'<ul class="rlead ls"><li>黄色の枠＝いちばん安い日、うすい緑＝ふだんの土曜より安い日</li><li class="sp-only">表は横にずらすと、全部の日が見られます</li>{fewn}</ul></section>')
    else:
        nt = ""   # 料金がまだ出ない連休：まとめの「宿の料金は◯月ごろから」の1行だけ
    # 有給の足し方（ハブと同じカードの形）
    best = max(opts, key=lambda o: ((o[1] - o[0]).days, -len(o[2]))) if opts else (ev["a"], ev["b"], [])
    lv = "".join(f'<li><span class="k">有給{len(o[2])}日</span><b>{(o[1] - o[0]).days + 1}連休</b><span class="d">{lab(o[0])}〜{lab(o[1])}（休む日：{"・".join(lab(x) for x in o[2])}）</span></li>' for o in opts)
    pl = (f'<section class="rsec gd-ev"><h2>有給の足し方</h2>{strip(best[0], best[1], set(best[2]))}'
          + (f'<ul class="lv">{lv}</ul>' if lv else "")
          + ('<p class="rnote2">※年末年始（12/29〜1/3）がお休みの会社の場合。</p>' if nyr_note else "") + "</section>")
    # この連休で、いちばん安い夜（宿）
    cr, inwin = cheapest_nights(n0, n1 + day(1), n=10)
    hot = ('<section class="rsec"><h2>この連休で、いちばん安い日（宿）</h2><p class="rlead">表の日の中で、宿ごとにいちばん安い日の料金です。</p><ol class="rl">'
           + "".join(item(j + 1, no, d, p, base, "") for j, (p, d, no) in enumerate(cr)) + "</ol></section>") if cr else ""
    # ハイクラスだけど、値上がりしていない宿（2026/12/16。安い順だと手頃なホテルばかり並ぶので、連休の夜に上がり方が小さい上質な宿に）
    hn = [ev["a"] + day(k) for k in range(ev["n"] - 1)] if ev["n"] >= 2 else []
    hc = hc_list(hn, sats) if hn and HC_ON else []
    if len(hc) >= 5:
        hot = (f'<section class="rsec"><h2>ハイクラスなのに、この連休も値上がりしていない宿</h2>'
               f'<p class="rlead">ふだんの土曜が2名¥{HC_BASE:,}以上・口コミ★{HC_STAR}以上の宿で、連休中（{lab(hn[0])}〜{lab(hn[-1])}泊）も料金が上がっていない順です。料金は、その日いちばん安いプランです（部屋・食事の内容はプランによって違います）。</p><ol class="rl">'
               + "".join(item(j + 1, no, d, p, base, f'<span class="rs">{hc_say(r, bs)}</span>') for j, (r, _, no, d, p, bs) in enumerate(hc)) + "</ol></section>")
    # エリア別
    ar = area_nights(n0, n1)
    arl = "".join(f'<li><a href="{base}areas/{a}/?ym={d:%Y-%m}">{esc(AREA_JA.get(a, a))}<span>{lab(d)}泊がいちばん安い</span></a></li>' for _, a, d, m in ar)
    ars = (f'<section class="rsec"><h2>エリアごとの、この連休でいちばん安い日</h2><ul class="rp-ar">{arl}</ul>'
           f'<p class="gd-next"><a href="{base}areas/">すべてのエリアを見る →</a></p></section>') if arl else ""
    _lh = next((h for h in LONG_HOLI if h["slug"] == cfg["slug"]), None)
    if _lh:   # GW・お盆は、エリアのいちばん安い日（12エリア）のかわりに「◯◯で安く泊まれるエリア」（料金が8エリア以上そろったら。2026/12/15）
        ars = gw_rank_html(base, _lh) or ars
    # データ特集へ（2026/12/15）
    if cfg["slug"] == "shunbun":   # 春分の日の連休 → 春休みのページへ（2026/12/15）
        ars += f'<p class="gd-next"><a href="{base}kisetsu/2027/haruyasumi/">春休み（3/20〜4/5）の、日ごとの宿泊料金を見る →</a></p>'
    if True:   # build_specials（あと）が毎日作るページ。公開の順番で、ここではまだ無いことがあるので、ファイルは確かめない
        ars += f'<p class="gd-next"><a href="{base}features/doyou-heijitsu/">土曜と平日で、宿泊料金はいくら違う？（全国の宿のデータ） →</a></p>'
    # ほかの連休へ
    nav = '<nav class="rp-nx" aria-label="ほかの連休">'
    if prev: nav += f'<a class="pv" href="../{prev["slug"]}/">‹ {esc(prev["nm"])}</a>'
    nav += f'<a class="hb" href="../">2027年の連休カレンダー</a>'
    if nxt: nav += f'<a class="nx" href="../{nxt["slug"]}/">{esc(nxt["nm"])} ›</a>'
    nav += "</nav>"
    sl = "・".join(f"{s.month}/{s.day}" for s in sats)
    if not ok:
        fine = (f'<p class="fine">※祝日は内閣府「国民の祝日について」（令和9年）と同じ日付です。{"年末年始は、12/29〜1/3を休みとして計算しています。" if nyr_note else ""}'
                f'宿の料金（口コミ★4.3以上の宿・2名1泊2食付き）は、今月から6か月先の分まで毎日更新していて、この連休は{shows_from(n0)}ごろから、日ごとの宿泊料金をここに出します。</p>')
    else:
        fine = (f'<p class="fine">※ふだんの土曜＝この連休の前後の、祝日や連休にかからない土曜（{sl}）。宿ごとに、その日の料金とふだんの土曜の料金を比べ、'
                f'掲載している口コミ★4.3以上の宿（2名1泊2食付き・その日いちばん安いプラン）全体の中央値を出しています。料金は楽天トラベルの{esc(ASOF)}時点のもので、毎日更新しています。宿の写真：楽天トラベル</p>')
    longest = max([ev["n"]] + [(o[1] - o[0]).days + 1 for o in opts])
    body = f"""<header class="ok-hd"><h1>{esc(cfg["h1"])}、何連休？宿がいちばん安い日は？</h1></header>
<div class="rp-ans"><ul>{sm}</ul></div>
{nt}
{pl}
{hot}
{ars}
{nav}
{fine}"""
    lo_t = (f"いちばん安い日は{lo['d'].month}/{lo['d'].day}" if lo is not None and lo["r"] < 0
            else "宿がいちばん安い日" if ok else "有給の足し方")
    t = f"{cfg['h1']}は何連休？有給で最大{longest}連休・{lo_t}｜YASUMIBI"
    dsc = (f"{cfg['h1']}は、そのままで{ev['n']}連休、有給を足すと最大{longest}連休。"
           + (f"口コミ★4.3以上の宿がいちばん安い日は{lab(lo['d'])}泊で、ふだんの土曜より約{-round(lo['r'] * 100)}%安い。" if lo is not None and lo["r"] < 0 else "")
           + ("日ごとの宿泊料金を、ふだんの土曜とくらべて毎日更新しています。" if ok else f"休む日の選び方と、{shows_from(n0)}ごろからは日ごとの宿泊料金もここに出します。"))
    path = f"renkyu/2027/{cfg['slug']}/"
    s = page(path, t, dsc, cfg["nm"], body, base)
    s = s.replace('<span aria-hidden="true">›</span><span>', f'<span aria-hidden="true">›</span><a href="../">2027年の連休</a><span aria-hidden="true">›</span><span>', 1)
    write(path, s)
    return dict(lo=lo, hi=hi, n=ev["n"], longest=longest, sats=sats, ev=ev, n0=n0, slug=cfg["slug"], nm=cfg["nm"])


def build_renkyu_pages():
    out = []
    for i, cfg in enumerate(RP):
        r = rp_page(cfg, RP[i - 1] if i else None, RP[i + 1] if i + 1 < len(RP) else None)
        out.append(r)
        print("renkyu page", cfg["slug"], "lo", r["lo"] and (r["lo"]["d"], round(r["lo"]["r"] * 100)), "sats", r["sats"])
    return out


# =====================================================================
# ①-3 季節の旅行のページ（/kisetsu/2027/<slug>/）2026/12/15。連休ページと同じ比べ方・色・注記
#   卒業旅行：2〜3月の夜ごとの宿泊料金（週ごとの表）。学生は平日も選べるので、平日でいちばん安い夜・週ごとの安い夜・エリア別
#   春休み：3/20〜4/5 の夜ごとの宿泊料金（連休ページと同じ1列の表）。春分の日の連休ページへつなぐ
# =====================================================================
def plain_sats_in(n0, n1):
    """期間の中の、ふつうの土曜（料金が出ている先の日だけ）"""
    return [n0 + day(i) for i in range((n1 - n0).days + 1)
            if plain_sat(n0 + day(i)) and n0 + day(i) > TODAY and WINDOW_START <= n0 + day(i) <= WINDOW_END]


def ratio_rows(nights, sats):
    """night_table と同じ計算（宿ごとに、その夜 ÷ その宿のふだんの土曜。宿全体の中央値）。くらべる土曜を渡す"""
    rows = []
    for d in nights:
        rs = []; cnt = 0
        for no in H:
            p = price(no, d)
            if not p: continue
            cnt += 1
            b = [price(no, x) for x in sats if price(no, x)]
            if len(b) >= 2: rs.append(p / statistics.median(b))
        rows.append(dict(d=d, r=statistics.median(rs) - 1 if len(rs) >= 30 else None, cnt=cnt))
    return rows


def weekday_night(d):
    """平日の夜（平日で、次の日が休みでない夜）"""
    return not rest(d + day(1)) and not hol(d)


def week_grid(rows, lo):
    """週ごとの表（日曜はじまり。1行が1週）。色は連休ページと同じ：いちばん安い夜だけ黄色、ほかの安い夜はうすい緑"""
    by = {x["d"]: x for x in rows}
    d0 = min(by); d0 -= day((d0.weekday() + 1) % 7)
    d1 = max(by)
    hd = "".join(f'<th scope="col" class="{"su" if i == 0 else "sa" if i == 6 else ""}">{w}</th>' for i, w in enumerate("日月火水木金土"))
    trs = ""; d = d0
    while d <= d1:
        tds = ""
        for k in range(7):
            x = by.get(d + day(k)); e = d + day(k)
            if not x:
                tds += '<td class="e"></td>'; continue
            if x["r"] is None:
                cls, v = "na", "—"
            else:
                cls = "lo" if x is lo else ("dn" if round(x["r"] * 100) < 0 else ""); v = pct(x["r"])
            tds += f'<td class="{cls}"><span class="wg-d">{e.month}/{e.day}{"<small>祝</small>" if hol(e) else ""}</span>{v}</td>'
        trs += f"<tr>{tds}</tr>"
        d += day(7)
    return (f'<div class="wg-w"><table class="wg"><caption class="sr">日ごとの宿泊料金（ふだんの土曜とくらべて）・週ごと</caption>'
            f'<thead><tr>{hd}</tr></thead><tbody>{trs}</tbody></table></div>')


KISETSU = [
    dict(slug="sotsugyo", nm="卒業旅行", h1="2027年の卒業旅行、宿がいちばん安い日は？", n0=dt.date(2027, 2, 1), n1=dt.date(2027, 3, 31), grid=True,
         lead="2027年2〜3月の日ごとの宿泊料金を、ふだんの土曜とくらべました。学生は平日も選べるので、平日でいちばん安い日もわかります。"),
    dict(slug="haruyasumi", nm="春休み", h1="2027年の春休み、宿がいちばん安い日は？", n0=dt.date(2027, 3, 20), n1=dt.date(2027, 4, 5), grid=False,
         lead="2027年3/20〜4/5の日ごとの宿泊料金を、ふだんの土曜とくらべました。"),
]


def kisetsu_page(cfg):
    base = "../../../"
    n0, n1 = cfg["n0"], cfg["n1"]
    nights = [n0 + day(i) for i in range((n1 - n0).days + 1)]
    if cfg["grid"]:
        sats = plain_sats_in(n0, n1)
        rows = ratio_rows(nights, sats)
    else:
        rows, sats = night_table(n0, n1)
    ok = [x for x in rows if x["r"] is not None]
    lo = min(ok, key=lambda x: (x["r"], x["d"])) if ok else None
    hi = max(ok, key=lambda x: (x["r"], x["d"])) if ok else None
    wk = [x for x in ok if weekday_night(x["d"])]
    lw = min(wk, key=lambda x: (x["r"], x["d"])) if wk else None
    say = lambda x: (f'ふだんの土曜より<b>約{-round(x["r"] * 100)}%安い</b>' if round(x["r"] * 100) < 0 else "ふだんの土曜と同じくらい")
    sm = ""
    if lo is not None:
        sm += f'<li>宿がいちばん安い日：<span class="kd-y">{lab(lo["d"])}泊</span> {say(lo)}</li>'
        if cfg["grid"] and lw is not None and lw is not lo:
            sm += f'<li>平日でいちばん安い日：<b>{lab(lw["d"])}泊</b> {say(lw)}</li>'
        if hi is not lo and round(hi["r"] * 100) > 0:
            sm += f'<li>いちばん高い日：{lab(hi["d"])}泊 ふだんの土曜より約{round(hi["r"] * 100)}%高い</li>'
    else:
        sm += f'<li>宿の料金は<b>{shows_from(n0)}ごろ</b>から、ここに出ます</li>'
    secs = ""
    if ok and cfg["grid"]:
        # 週ごとのいちばん安い夜（文字で）
        wl = ""; d = n0 - day((n0.weekday() + 1) % 7)
        while d <= n1:
            xs = [x for x in ok if d <= x["d"] < d + day(7)]
            if xs:
                m = min(xs, key=lambda x: (x["r"], x["d"]))
                wl += f'<li><span>{d.month}/{d.day}〜の週</span><b>{lab(m["d"])}</b><small>{pct(m["r"])}</small></li>'
            d += day(7)
        secs += (f'<section class="rsec"><h2>日ごとの宿泊料金（ふだんの土曜とくらべて）</h2>{week_grid(rows, lo)}'
                 f'<ul class="rlead ls"><li>黄色の枠＝いちばん安い日、うすい緑＝ふだんの土曜より安い日</li><li>1行が1週間（日曜泊〜土曜）です</li></ul></section>'
                 f'<section class="rsec"><h2>週ごとの、いちばん安い日</h2><ul class="wk-l">{wl}</ul></section>')
    elif ok:
        secs += (f'<section class="rsec"><h2>日ごとの宿泊料金（ふだんの土曜とくらべて）</h2>{nt_html(rows)}'
                 f'<ul class="rlead ls"><li>黄色の枠＝いちばん安い日、うすい緑＝ふだんの土曜より安い日</li><li class="sp-only">表は横にずらすと、全部の日が見られます</li></ul></section>')
    if not cfg["grid"]:
        secs += f'<p class="gd-next"><a href="../../../renkyu/2027/shunbun/">春分の日の3連休（3/20〜3/22）の日ごとの宿泊料金を見る →</a></p>'
    cr, _ = cheapest_nights(n0, n1 + day(1), n=10)
    if cr:
        secs += ('<section class="rsec"><h2>この期間で、いちばん安い日（宿）</h2><p class="rlead">宿ごとに、この期間でいちばん安い日の料金です。</p><ol class="rl">'
                 + "".join(item(j + 1, no, d, p, base, "") for j, (p, d, no) in enumerate(cr)) + "</ol></section>")
    ar = area_nights(n0, n1)
    arl = "".join(f'<li><a href="{base}areas/{a}/?ym={d:%Y-%m}">{esc(AREA_JA.get(a, a))}<span>{lab(d)}泊がいちばん安い</span></a></li>' for _, a, d, m in ar)
    if arl:
        secs += (f'<section class="rsec"><h2>エリアごとの、いちばん安い日</h2><ul class="rp-ar">{arl}</ul>'
                 f'<p class="gd-next"><a href="{base}areas/">すべてのエリアを見る →</a></p></section>')
    other = next(c for c in KISETSU if c is not cfg)
    secs += (f'<nav class="rp-nx" aria-label="ほかのページ"><a class="pv" href="../{other["slug"]}/">{esc(other["nm"])}の宿泊料金</a>'
             f'<a class="hb" href="{base}renkyu/2027/">2027年の連休カレンダー</a><a class="nx" href="{base}renkyu/2027/gw/">GWの宿泊料金 ›</a></nav>')
    sl = "・".join(f"{x.month}/{x.day}" for x in sats)
    fine = (f'<p class="fine">※ふだんの土曜＝{"この期間の" if cfg["grid"] else "この期間の前後の、"}祝日や連休にかからない土曜（{sl}）。宿ごとに、その日の料金とふだんの土曜の料金を比べ、'
            f'掲載している口コミ★4.3以上の宿（2名1泊2食付き・その日いちばん安いプラン）全体の中央値を出しています。料金は楽天トラベルの{esc(ASOF)}時点のもので、毎日更新しています。宿の写真：楽天トラベル</p>')
    body = (f'<header class="ok-hd"><h1>{esc(cfg["h1"])}</h1><p class="ld">{esc(cfg["lead"])}</p></header>'
            f'<div class="rp-ans"><ul>{sm}</ul></div>{secs}{fine}')
    lo_t = f"いちばん安い日は{lo['d'].month}/{lo['d'].day}" if lo is not None else "日ごとの宿泊料金"
    t = f"{cfg['h1'].replace('、宿がいちばん安い日は？', '')}、宿が安い日｜{lo_t}" + (f"・平日なら{lw['d'].month}/{lw['d'].day}" if cfg["grid"] and lw is not None and lw is not lo else "") + "｜YASUMIBI"
    dsc = (f"{cfg['lead']}" + (f"口コミ★4.3以上の宿がいちばん安い日は{lab(lo['d'])}泊で、ふだんの土曜より約{-round(lo['r'] * 100)}%安い。" if lo is not None and lo["r"] < 0 else "")
           + "毎日更新しています。")
    path = f"kisetsu/2027/{cfg['slug']}/"
    s = page(path, t, dsc, cfg["nm"], body, base)
    s = s.replace('<span aria-hidden="true">›</span><span>', f'<span aria-hidden="true">›</span><a href="{base}features/">特集</a><span aria-hidden="true">›</span><span>', 1)
    write(path, s)
    print("kisetsu", cfg["slug"], "lo", lo and (lo["d"], round(lo["r"] * 100)), "weekday", lw and (lw["d"], round(lw["r"] * 100)), "sats", sats)


build_2027(build_renkyu_pages())
for _c in KISETSU: kisetsu_page(_c)
build_otoku_days()
build_weekend()
