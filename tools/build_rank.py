"""エリア別の特集（/areas/<key>/）と全国ランキング（/ranking/）。料金データから毎日自動で作り直す。

指標（最初に開く月 KY/KM の料金で計算。年末年始は除く）
 - ずらし甲斐   ：土曜の平均 − 神日（その月の最安）。大きいほど、日をずらすと得。
 - 土曜ペナルティ：土曜の平均 ÷ 平日の平均。1.00に近いほど、土曜でも高くならない。
 - 神日の多さ   ：神日から+5%以内で泊まれる日数。多いほど日程を合わせやすい。
 - いつ行く？   ：エリアの宿の「月の最安」の中央値を、月ごとに並べる。
"""
import os, re, sys, json, html, hashlib, datetime, calendar, statistics, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tagarea import pages_for_area
from autofeat import area_features, nearby_features
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import img_v, cover_img, place_of, lowest_upcoming, bk_attr, area_summary, area_facts, WD_JA
KEEP_TITLE = {"kinugawa"}
# 題名・説明文で「◯◯温泉」と書くエリア（ひとつの温泉地の名前で、「◯◯温泉」で探されるところ。「・」で2つ並ぶエリアや街は付けない）
ONSEN = {"hakone", "atami", "kusatsu", "yufuin", "beppu", "arima", "kinosaki", "gero", "ito", "shuzenji", "kawaguchiko", "jozankei", "akan",
         "nasu", "ikaho", "shima", "yugawara", "isawa", "yuzawa", "okuhida", "wakura", "dogo", "kurokawa", "ibusuki", "zao", "naruko",
         "shiobara", "hanamaki", "bandaiatami", "iizaka", "higashiyama", "tsukioka", "unazuki", "awara", "nozawa", "hirugami", "izunagaoka",
         "yumura", "misasa", "kaike", "tamatsukuri", "yubara", "kirishima", "tokachigawa", "yunoyama", "nagato", "yuda", "tsuetate", "totsukawa"}   # 検索で上位（2026/10/29時点で2位）。タイトルを変えずに様子を見るエリア
from common import renkyu_near, AREAS_GW, gw_link
import find_high_days as _FH
_TAKAI = _FH.pages() if os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_takai.py")) else {}
# 題を「◯◯の格安ホテル・旅館」の形にするエリア（2026/12/15。W47〜W50で「格安・安い」型の表示が多く、「安い時期」型の表示が0のエリアから10）
KAKUYASU = {"ito", "takayama", "kobe", "hanamaki", "unazuki", "izukogen", "yumura", "yugawara", "kamakura", "takachiho"}   # 秋保は2名¥30,000〜で「格安」には高いので伊豆高原に（12/15 本人）
TAKAI_STYLE = os.environ.get("YB_TAKAI_STYLE", "A")   # 12/15 本人：まずは案A（最初の1画面の下に1行）。押された数を見て、案B（まとめの表に1行）に切りかえられる
from common import B_AREA_NAMES, B_AREA_LABEL, is_b, plan_s, plan_l, COND_PLAN, area_gap, man, area_cheap_wd
from common import (site_header, tabbar, footer, og_meta, OUT, DATA, AREAS, AREA_JA, HOTELS, MONTHS, KY, KM,
                    month_prices, ASOF_BY_AREA, ASOF, TODAY)

AFF = "589faade.b97f81b7.589faadf.010fa421"
INFO = json.load(open(f"{DATA}/hotel_info_20261021.json"))["hotels"]
WD = "日月火水木金土"
TOPN = 3


def esc(s): return html.escape(str(s), quote=True)
def yen(v): return "¥{:,}".format(int(v))
def lab(y, m, d): return f"{m}/{d}({WD[(datetime.date(y, m, d).weekday() + 1) % 7]})"
def ver(*files):
    h = hashlib.md5()
    for f in files: h.update(open(f"{OUT}/assets/{f}", "rb").read())
    return h.hexdigest()[:8]


def nyr(m, d): return (m == 1 and d <= 3) or (m == 12 and d >= 29)


def stats(no, y, m):
    p = month_prices(no, y, m)
    days = [(i + 1, v) for i, v in enumerate(p) if v and not nyr(m, i + 1) and datetime.date(y, m, i + 1) >= TODAY]
    if len(days) < 8: return None
    mn = min(v for _, v in days)
    kd = [d for d, v in days if v == mn]
    sat = [v for d, v in days if datetime.date(y, m, d).weekday() == 5]
    wk = [v for d, v in days if datetime.date(y, m, d).weekday() in (6, 0, 1, 2, 3)]
    near = sum(1 for _, v in days if v <= mn * 1.05)
    s = dict(no=no, mn=mn, kd=kd, near=near, ndays=len(days))
    if len(sat) >= 2 and wk:
        sa = statistics.mean(sat); wa = statistics.mean(wk)
        s.update(sa=round(sa), wa=round(wa), gap=round(sa - mn), pen=sa / wa)
    return s


def rk_link(no, y, m, d):
    a = datetime.date(y, m, d); b = a + datetime.timedelta(days=1)
    u = (f"https://hotel.travel.rakuten.co.jp/hotelinfo/plan/{no}?f_nen1={a.year}&f_tuki1={a.month}&f_hi1={a.day}"
         f"&f_nen2={b.year}&f_tuki2={b.month}&f_hi2={b.day}&f_heya_su=1&f_otona_su=2")
    q = urllib.parse.quote(u, safe="")
    return f"https://hb.afl.rakuten.co.jp/hgc/{AFF}/?pc={q}&m={q}"


H = {h["no"]: h for h in HOTELS if str(h["no"]) in INFO}
built_hotels = set(os.listdir(f"{OUT}/hotels")) if os.path.isdir(f"{OUT}/hotels") else set()


def item(i, s, sub, base, show_area=False):
    h = H[s["no"]]; info = INFO[str(s["no"])]
    hp = f"{base}hotels/{h['slug']}/" if h["slug"] in built_hotels else None
    kd = "・".join(lab(KY, KM, d) for d in s["kd"][:2]) + (f"など{len(s['kd'])}日" if len(s["kd"]) > 2 else "")
    name = f'<a class="rn" href="{hp}">{esc(h["name"])}</a>' if hp else f'<span class="rn">{esc(h["name"])}</span>'
    where = place_of(h) if show_area else h.get("loc", "")   # 「エリア・地区」。同じ名前は1回だけ
    return f"""<li class="ri">
  <span class="rk">{i}</span>
  <img class="rt" src="{esc(info.get('thumb',''))}" alt="" loading="lazy" width="96" height="64">
  <div class="rb">
    {name}<span class="rm">{esc(where)}｜★{h.get('avg',0):.2f}<i class="mb">{'朝食付き' if is_b(h['area']) else '2食付き'}</i></span>
    <div class="rp"><span class="lb">神日 {kd}</span><b>{yen(s['mn'])}</b></div>{f'<div class="rs">{sub}</div>' if sub else ''}
  </div>
  <a class="rgo" href="{esc(rk_link(s['no'], KY, KM, s['kd'][0]))}"{bk_attr(s['no'], datetime.date(KY, KM, s['kd'][0]))} target="_blank" rel="noopener sponsored">楽天トラベルで見る</a>
</li>"""


def ranking_block(rid, title, lead, rows, fmt, base, show_area=False, n=TOPN, quip=None):
    if not rows: return ""
    q = ""   # 1位の宿をくり返す一言はやめた（文字を減らす。2026/11/12）
    lis = "".join(item(i + 1, s, fmt(s), base, show_area) for i, s in enumerate(rows[:n]))
    more = ""
    if len(rows) > n:
        lis2 = "".join(item(i + 1, s, fmt(s), base, show_area) for i, s in enumerate(rows[n:n + 10], start=n))
        more = f'<details class="rmore"><summary>{n + 1}位から見る</summary><ol class="rl">{lis2}</ol></details>'
    return f"""<section class="rsec" id="{rid}" aria-labelledby="{rid}-h">
  <h2 id="{rid}-h">{title}</h2><p class="rlead">{lead}</p>{q}
  <ol class="rl">{lis}</ol>{more}
</section>"""


# 行の下の一言：何と比べて、いくら安い（高い）かを文で書く。記号（−・→・+0円）だけで伝えない。2026/11/12
F_GAP = lambda s: f"土曜の平均（{yen(s['sa'])}）より <b>{s['gap']:,}円安い</b>"
F_PEN = lambda s: ("土曜のほうが、平日より安い" if s["sa"] < s["wa"] else "土曜も、平日と同じ料金" if s["sa"] == s["wa"]
                   else f"土曜は、平日より <b class=\"up\">{s['sa'] - s['wa']:,}円高い</b>")
F_NEAR = lambda s: f"{s['ndays']}日のうち{s['near']}日が、神日に近い料金"


def _name(s): return esc(H[s["no"]]["name"])
Q_GAP = lambda s: f"1位の{_name(s)}は、土曜から神日にずらすと{s['gap']:,}円安くなります。"
Q_PEN = lambda s: (f"1位の{_name(s)}は、土曜でも、平日との差は{s['sa'] - s['wa']:,}円です。"
                   if s["sa"] > s["wa"] else f"1位の{_name(s)}は、土曜のほうが平日より安くなっています。")
Q_NEAR = lambda s: f"1位の{_name(s)}は、{s['ndays']}日のうち{s['near']}日が神日に近い料金です。"


F_COSPA = lambda s: ""   # ★と神日の料金は行に出ている
Q_COSPA = lambda s: f"1位の{_name(s)}は、★{H[s['no']]['avg']:.2f}で{yen(s['mn'])}（1人あたり{yen(s['mn'] // 2)}）です。"


def cospa(nos):
    """コスパ：口コミ★4.5以上の宿を、神日の料金が安い順に。"""
    ss = [s for s in (stats(no, KY, KM) for no in nos) if s and H[s["no"]].get("avg", 0) >= 4.5]
    return sorted(ss, key=lambda s: (s["mn"], -H[s["no"]]["avg"]))


def rank_sets(nos):
    ss = [s for s in (stats(no, KY, KM) for no in nos) if s]
    gap = sorted([s for s in ss if s.get("gap", 0) > 0], key=lambda s: -s["gap"])
    pen = sorted([s for s in ss if "pen" in s], key=lambda s: (s["sa"] - s["wa"], s["mn"]))
    near = sorted(ss, key=lambda s: (-s["near"], s["mn"]))
    return gap, pen, near


def when_block(af):
    """月ごとの料金：宿ごとの「その月のいちばん安い日」の中央値（年末年始は除く）。まとめの「安い月」と同じ数字（area_facts）。
    料金を出している宿が少ない月（半年先など）は、比べに入れず、薄く出して軒数を書く（2026/12/1）"""
    ms = (af or {}).get("months") or {}
    rows = [(y, m, v, n, ok) for (y, m), (v, n, ok) in ms.items()]
    full = [r for r in rows if r[4]]
    if len(full) < 2: return ""
    lo, hi = min(r[2] for r in full), max(r[2] for r in full)
    bars = ""
    for y, m, v, n, ok in rows:
        # 比べに入れない月は棒を出さない（短い棒＝安い、と見えないように）
        w = (max(8, min(100, 30 + 70 * (v - lo) / (hi - lo))) if hi > lo else 60) if ok else 0
        cls = (" lo" if v == lo else (" hi" if v == hi else "")) if ok else " few"
        bars += (f'<li class="w{cls}"><span class="wm">{m}月</span><span class="wb"><i style="width:{w:.0f}%"></i></span><b>{yen(v)}</b>'
                 + ("" if ok else f'<small class="wf">料金が出ている宿が少ない月（{n}/{af.get("n", n)}軒）</small>') + "</li>")
    best = min(full, key=lambda r: r[2]); worst = max(full, key=lambda r: r[2])
    return f"""<section class="rsec when" aria-labelledby="when-h">
  <h2 id="when-h">月ごとの料金</h2>
  <p class="rlead">いちばん安いのは<b>{best[1]}月</b>。{('いちばん高い' + str(worst[1]) + '月とは、1泊' + format(round(worst[2] - best[2]), ',') + '円の差。') if worst[2] > best[2] else ''}</p>
  <ul class="wl">{bars}</ul>
</section>"""


import listdata as L
AREA_IMG = L.AREA_IMG   # エリアの写真は listdata.py に1か所でまとめる
try: CREDITS = json.load(open(f"{OUT}/assets/img/credits.json"))
except Exception: CREDITS = {}


def cover(key, base):
    img = AREA_IMG.get(key)
    if not img: return ""
    c = CREDITS.get(img)
    cr = f'<span class="cv-cr">写真：{esc(c["artist"] or "Wikimedia Commons")}（{esc(c["license"])}・Wikimedia Commons{"・" + esc(c["edit"]) if c.get("edit") else ""}）</span>' if c else ""
    return f'<figure class="cv sm">{cover_img(base, img, f"{AREA_JA.get(key, key)}の風景", wide=True)}{cr}</figure>'   # 写真は細く（答えを最初の1画面に。2026/11/20 案3）


def page(path, title, desc, crumb, h1, lead, body, base, cv="", js="", cur="features"):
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
{site_header(base, cur)}
<main class="gin ok rkp">
  <nav class="crumb" aria-label="現在地">{crumb}</nav>
  {cv}<header class="ok-hd"><h1>{h1}</h1>{f"<p>{lead}</p>" if lead else ""}</header>
  {body}
  <p class="fine">※{COND_PLAN}（2名合計・税込）。{KY}年{KM}月の宿泊料金で計算（年末年始・過ぎた日は除く）。料金は楽天トラベルの{esc(ASOF)}時点のもので、毎日更新しています。宿の写真：楽天トラベル</p>
</main>
""" + footer(base) + tabbar(base, "") + js + "</body></html>\n"


def write(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(s)


made = []
AREA_ROWS = []   # エリア一覧（/areas/）用
by_area = {}
for h in H.values(): by_area.setdefault(h["area"], []).append(h["no"])
LJS = lambda base: f'<script src="{base}assets/list.js?v={ver("list.js")}" defer></script>\n'
_KY0, _KM0 = KY, KM
for a in AREAS:
    KY, KM = _KY0, _KM0
    nos = by_area.get(a["key"])
    if not nos or a["key"] not in L.AREA_MIN: continue      # 宿が1軒もないエリアは作らない
    base = "../../"
    nm = a["name"]
    # いちばん上に、このエリアの宿の一覧（絞り込み・並び替えつき）。その下にランキング（宿が5軒以上のとき）
    alab = f"{nm}温泉" if a["key"] in ONSEN else nm
    # 最初の見出しも題名と同じ問いに。街（朝食付きで比べるエリア）は「ホテル」で探されるので言い方を分ける
    ask = f"{nm}のホテルが安い時期" if is_b(a["key"]) else f"{alab}の安い時期"
    # 最初の見出し（◯◯の安い時期は？）への答えの文。毎日の料金から作る（AIの回答や検索で引用されやすいように、答えを先に書く）
    _as = area_summary(a["key"], alab, nos, f"2名{plan_s(a['key'])}・税込")
    _af = area_facts(a["key"], nos)
    def _yen(v): return f"¥{v:,}"
    _rows = []
    if _af.get("lows"):
        _rows.append(("安い月", "・".join(f"{m}月" for m in _af["lows"])))
        if _af["mdiff"] >= 1000: _rows.append(("高い月", f'{_af["high"]}月（安い月より{_yen(_af["mdiff"])}ほど高い）'))
    # 「曜日」の行（土曜と平日の差）は外す。土曜との差は、上の「土曜より安い日」（土曜と神日の差）に一本化（2026/11/20）
    for _k in ("ny", "gw"):
        if _k in _af:
            _x = _af[_k]
            _rows.append((_x["lab"], f'平日より{_yen(_x["diff"])}ほど高い' if _x["diff"] >= 1000 else "平日とほぼ同じ"))
    if _af.get("best"):
        _b = _af["best"]; _d = _b["d"]
        _rows.append(("いちばん安い日", f'{_d.month}/{_d.day}({WD_JA[_d.weekday()]})泊・{_yen(_b["v"])}（{_b["name"]}）'))
    _tbl = ('<dl class="asum">' + "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in _rows) + "</dl>") if len(_rows) >= 3 else ('<ul class="cond">' + "".join(f"<li>{esc(t.rstrip('。'))}</li>" for t in _as) + "</ul>")
    # まとめの表の「ゴールデンウィーク」の行を、エリア×GWのページへのリンクに（2026/12/15 回遊。今ある場所に入れる）
    _gl0 = gw_link(a["key"])
    if _gl0 and _gl0["area"] and _gl0["slug"] == "gw":
        if _gl0 and _gl0.get("area"):   # GWのページ（沖縄などはまとめのページ）があるときだけリンク（2026/1/3 リンク切れ）
            _tbl = re.sub(r"<dt>ゴールデンウィーク</dt><dd>([^<]*)</dd>", lambda m: f'<dt>ゴールデンウィーク</dt><dd><a class="tk-l" href="{base}{_gl0["url"]}">{m.group(1)} ›</a></dd>', _tbl, count=1)
    # 街の「ホテルが高い日・安い日」へ（2026/12/15）。案A：最初の1画面の下に1行／案B：このまとめの表に1行
    _tk = _TAKAI.get(a["key"])
    if _tk:
        _tr = f'{_tk["a"].month}/{_tk["a"].day}({WD_JA[_tk["a"].weekday()]})' + (f'〜{_tk["b"].month}/{_tk["b"].day}({WD_JA[_tk["b"].weekday()]})' if _tk["b"] != _tk["a"] else "")
        if TAKAI_STYLE == "B" and _tbl.startswith('<dl class="asum">'):
            _tbl = _tbl[:-len("</dl>")] + f'<dt>{_tk["kind"]}</dt><dd><a class="tk-l" href="{base}takai-hi/{a["key"]}/">{_tr}（ふだんの約{_tk["r"]:.1f}倍）›</a></dd></dl>'
    _sum = (f'<section class="hsum" aria-labelledby="asum-h"><details class="hsum-d"><summary><h2 id="asum-h">{esc(alab)}の安い時期のまとめ</h2></summary>{_tbl}'
            f'<small>{TODAY.month}/{TODAY.day}時点の楽天トラベルの料金（★4.3以上の{len(nos)}軒・2名{plan_s(a['key'])}・税込）から。差は宿ごとの料金の中央値です。「土曜より安い日」は、宿ごとの土曜の料金と、その宿のいちばん安い日との差（3連休の日曜・年末年始は除く）。毎日更新します。</small></details></section>') if _as else ""
    # 最初の1画面：日にちで変わる額と、比べている条件（2026/11/20 案3）。差が1万円未満のエリアは「変わりにくい」文面に
    _g = area_gap(nos); _ag = ""
    if _g:
        _lo = "・".join(f"{m}月" for m in (_af.get("lows") or [])[:2])
        _all = "すべて" if _g["cnt"] == _g["n"] else (f"{min(9, round(_g['cnt'] / _g['n'] * 10))}割" if _g["cnt"] else "ありません")   # 全部でないのに「10割」と出さない（2026/12/17）
        _big = _g["med"] >= 10000
        if _big and _g["cnt"] == _g["n"]:   # 言い回し（2026/12/17 本人の指摘「日にちで、って何？」）
            _hd = f'{esc(nm)}の宿は<mark>すべて</mark>、「泊まる日」次第で2人1万円以上安くなります。'
        elif _big and _g["cnt"]:
            _hd = f'{esc(nm)}の宿の<mark>{_all}</mark>は、「泊まる日」次第で2人1万円以上安くなります。'
        else:
            _hd = f'{esc(nm)}は、泊まる日を変えても料金が<mark>変わりにくい</mark>エリアです。'

        _k1 = (f'<div><dt>土曜より安い日（2名）</dt><dd class="g">約{man(_g["med"])}</dd></div>' if _big
               else f'<div><dt>土曜との差（2名）</dt><dd>約{man(_g["med"])}</dd></div>')
        _ag = (f'<div class="ag"><p class="ag-h">{_hd}</p><!--top1--><dl class="ag-k">{_k1}'
               f'<div><dt>1万円以上変わる宿</dt><dd>{_g["cnt"]}<small>／{_g["n"]}軒</small></dd></div>'
               + (f'<div><dt>安い時期</dt><dd>{_lo}</dd></div>' if _lo else "")
               + f'</dl><p class="ag-c">条件：2名1室・{plan_l(a["key"])}の、その日いちばん安いプラン／★4.3以上の宿だけ／毎日更新</p></div>')
    # 最初の1画面の下に、いちばん近い連休のページへ1行（2026/12/15）
    _rn = renkyu_near(OUT)
    _gl = gw_link(a["key"])
    if _gl and _gl["area"]:   # エリア×大型連休のページがあるエリアは、そこへ（GW→お盆。2026/12/15。宿は3か月以上前から選ぶ）
        _ag += (f'<p class="rp-near"><a href="{base}{_gl["url"]}"><span>{esc(_gl["nm"])}、宿がいちばん安い日は？'
                f'<small>{_gl["n0"].month}/{_gl["n0"].day}〜{_gl["n1"].month}/{_gl["n1"].day}の日ごとの宿泊料金（ふだんの土曜とくらべて）</small></span><span aria-hidden="true">›</span></a></p>')
    elif _rn:
        _ag += (f'<p class="rp-near"><a href="{base}{_rn["url"]}"><span>{esc(_rn["label"])}、宿がいちばん安い日は？'
                f'<small>全国の宿の、日ごとの宿泊料金（ふだんの土曜とくらべて）</small></span><span aria-hidden="true">›</span></a></p>')
    if _tk and TAKAI_STYLE == "A":
        _ag += (f'<p class="rp-near"><a href="{base}takai-hi/{a["key"]}/"><span>{esc(nm)}のホテルが{_tk["kind"]}：{_tr}（ふだんの約{_tk["r"]:.1f}倍）'
                f'<small>高い日・安い日を、ふだんの同じ曜日とくらべて</small></span><span aria-hidden="true">›</span></a></p>')
    _ym = L.pick_ym(_af.get("lows"))
    _ag = _ag.replace("<!--top1-->", L.top1_html(a["key"], base, _ym), 1)   # 一覧と同じ月の1位
    body = _ag + _sum + L.list_section(a["key"], base, ym=_ym)
    # 下のランキングも、一覧と同じ月の料金で比べる（2026/12/1。一覧はエリアの安い月で開くため）
    KY, KM = int(_ym[:4]), int(_ym[5:7])
    _tp = pages_for_area(a["key"])   # このエリアのタグ×エリアのページへのリンク（検索で入りやすいページに、サイトの中から道をつくる）
    if _tp:
        body += (f'<section class="rsec tg-sec" aria-labelledby="tgh"><h2 id="tgh">{esc(nm)}を、こだわりで探す</h2><ul class="tg-ar">'
                 + "".join(f'<li><a href="{base}tags/{s}/{a["key"]}/">{esc(n)}<small>{c}軒</small></a></li>' for s, n, q, c in _tp) + "</ul></section>")
    _fe = area_features(a["key"])   # このエリアの特集（手で作ったもの＋条件を満たしている自動の特集）
    if _fe:
        body += (f'<section class="rsec tg-sec" aria-labelledby="feh"><h2 id="feh">{esc(nm)}の特集</h2><ul class="tg-ar">'
                 + "".join(f'<li><a href="{base}features/{s}/">{esc(t.rstrip("。"))}</a></li>' for s, t in _fe) + "</ul></section>")
    else:   # 特集のないエリア：同じ地方のほかのエリアの特集と、全国の特集へ（2026/11/20 案4-A）
        _nh, _nf = nearby_features(a["key"])
        if _nf:
            body += (f'<section class="rsec tg-sec" aria-labelledby="feh"><h2 id="feh">{esc(_nh)}</h2><ul class="tg-ar">'
                     + "".join(f'<li><a href="{base}features/{s}/">{esc(t.rstrip("。"))}</a></li>' for s, t in _nf) + "</ul></section>")
    gap = pen = near = []
    if len(nos) >= 5:
        gap, pen, near = rank_sets(nos)
        body += when_block(_af)
        # ランキング4つは、タブで1つずつ見せる（2026/12/1。縦に4つ並べるとスマホで約2,500px。中身はページに残すので検索にも残る）
        _tabs = [("gap", "ずらすと安い", ranking_block("gap", "土曜から神日にずらすと安い宿", "土曜の平均料金と、神日の料金の差が大きい順。", gap, F_GAP, base, quip=Q_GAP)),
                 ("pen", "土曜も安い", ranking_block("pen", "土曜でも料金が上がりにくい宿", "土曜と平日の料金の差が小さい順。", pen, F_PEN, base, quip=Q_PEN)),
                 ("cospa", "★4.5で安い", ranking_block("cospa", "口コミ★4.5以上で、神日の料金が安い宿", "口コミ★4.5以上の宿を、神日の料金が安い順。", cospa(nos), F_COSPA, base, quip=Q_COSPA)),
                 ("near", "料金が安定", ranking_block("near", "日程を問わず、料金が安定している宿", "神日に近い料金の日が多い順。", near, F_NEAR, base, quip=Q_NEAR))]
        _tabs = [(k, t, h.replace('<section class="rsec"', '<section class="rsec rk4-p"').replace("<h2 ", "<h3 ").replace("</h2>", "</h3>")) for k, t, h in _tabs if h]
        if _tabs:
            body += (f'<section class="rsec rk4" id="rank" aria-labelledby="rank-h"><h2 id="rank-h">{esc(nm)}の宿ランキング</h2>'
                     f'<p class="rlead">{KM}月の宿泊料金で比べています。</p><div class="rk4-t" role="radiogroup" aria-label="ランキングの種類">'
                     + "".join(f'<input type="radio" name="rk4" id="rk4-{k}"{" checked" if i == 0 else ""}><label for="rk4-{k}">{t}</label>' for i, (k, t, _) in enumerate(_tabs))
                     + "</div>" + "".join(h for _, _, h in _tabs) + "</section>")
    # このエリアの宿をすべて（たたんだ一覧）。一覧・ランキングに出ない宿のページにも、検索エンジンがたどり着けるように（2026/11/16）
    _all = sorted((H[n] for n in nos if n in H and H[n]["slug"] in built_hotels), key=lambda h: (-h["avg"], h["name"]))
    if _all:
        body += (f'<details class="allh"><summary>{esc(nm)}の宿をすべて見る（{len(_all)}軒）</summary><ul>'
                 + "".join(f'<li><a href="{base}hotels/{h["slug"]}/">{esc(h["name"])}</a><small>★{h["avg"]:.2f}</small></li>' for h in _all)
                 + '</ul></details>')
    body += f'<section class="rsec ar-more" aria-labelledby="arm-h"><h2 id="arm-h">ほかのエリアも見る</h2>{L.tiles_row(base, first=a["region"], skip=a["key"])}</section>'
    # 検索する人の言葉（エリア＋宿が安い日）に合わせる。検索の順位がよいエリアは、順位が落ちないよう今のタイトルのまま（Search Consoleで確かめてから）
    _lows = [x for x in (lowest_upcoming(n) for n in nos) if x]
    # 「◯◯ 安い時期」で探す人の言葉に合わせる（2026/11/2 週次レポートの改善②）。食事条件は、そのエリアで比べている条件にする
    #   検索語は「◯◯温泉 安い時期」「◯◯ 旅館 安い」が多い → 「安い時期」「宿」「安い」と、温泉地は「◯◯温泉」を題名に入れる。最安値でクリックされやすく
    _wd = area_cheap_wd(nos) if _g else None
    _lo = "・".join(f"{m}月" for m in (_af.get("lows") or [])[:2])
    if a["key"] in KEEP_TITLE or not _lows:
        title = f"{nm}の宿・いちばん安い日（神日）｜★4.3以上の{len(nos)}軒・毎日更新｜YASUMIBI"
    elif _lo and _g:   # 答えを先頭に（2026/11/30 案A）。スマホの検索結果で見える前のほうに「いつ安いか」を入れる
        title = (f"{ask}は{_lo}｜" + (f"{_wd}が安い" if _g["med"] >= 10000 and _wd else "土曜でも料金が変わりにくい" if _g["med"] < 10000 else f"★4.3以上{len(nos)}軒を毎日比較") + "｜YASUMIBI")
    else:
        title = f"{ask}・{'いちばん安い日' if is_b(a['key']) else '宿がいちばん安い日'}（神日）｜★4.3以上{len(nos)}軒・2名{plan_s(a['key'])}¥{min(_lows)[0]:,}〜｜YASUMIBI"
    # 「◯◯ 格安ホテル」「◯◯ ホテル 安い」の表示が多く、「安い時期」の表示が少ないエリアだけ、題を検索の型に合わせる（2026/12/15 試し。2〜3週後に順位・クリックを比べる）
    _kk = a["key"] in KAKUYASU and _lows
    if _kk:
        _kn = ask.replace("の安い時期", "").replace("が安い時期", "")
        _kn = _kn[:-len("のホテル")] if _kn.endswith("のホテル") else _kn
        _ki = "ホテル" if is_b(a["key"]) else "ホテル・旅館"
        _p0, _d0 = min(_lows)
        title = f"{_kn}の格安{_ki}｜★4.3以上で2名¥{_p0:,}〜・安い日つき｜YASUMIBI"
    # 検索結果の説明文に、答え（安い時期・いちばん安い日）を先に出す（2026/11/16。「◯◯ 安い時期」で表示されてもクリックされていなかった）
    if _g and _lo:   # 検索結果の説明文：答え（安い時期・曜日）→ 日にちで変わる額 → 比べた範囲（2026/11/30 案A）
        _sub = ask.replace("の安い時期", "").replace("が安い時期", "")   # 有馬温泉／仙台のホテル
        _kind = "ホテル" if is_b(a["key"]) else "宿"
        _wp = {"土曜以外": "、土曜以外の泊まり", "平日": "、平日の泊まり"}.get(_wd, "") if _g["med"] >= 10000 else ""
        desc = (f"{_sub}がいちばん安いのは{_lo}{_wp}。"
                + (f"土曜より2名で約{man(_g['med'])}安い日があります。" if _g["med"] >= 10000 else f"土曜でも料金が変わりにくく、差は2名で約{man(_g['med'])}。")
                + f"★4.3以上の{_kind}{len(nos)}軒を、半年分すべての日で毎日比べています。")
    elif _g:   # 安い時期が出せないとき（前の文面）
        desc = (f"{alab}の★4.3以上の{'ホテル' if is_b(a['key']) else '宿'}{len(nos)}軒を、半年分すべての日で比べました。"
                + (f"土曜より、2名で約{man(_g['med'])}安い日があります。" if _g["med"] >= 10000 else f"土曜でも料金が変わりにくく、差は2名で約{man(_g['med'])}。")
                + f"2名{plan_s(a['key'])}・毎日更新。")
    else:
      desc = ("".join(_as[:2]) + f"★4.3以上の{len(nos)}軒の料金を毎日比べています。") if _as else \
           f"{alab}の★4.3以上・{plan_l(a['key'])}の宿{len(nos)}軒を、毎日の料金で比べて、月ごとにいちばん安い日（神日）を出しています。休みを、安い日に合わせるなら。"
    if _kk:
        desc = (f"{_kn}の格安{_ki}を、口コミ★4.3以上の{len(nos)}軒から安い順に。いちばん安いのは{_d0.month}/{_d0.day}({WD_JA[_d0.weekday()]})泊の2名¥{_p0:,}（{plan_l(a['key'])}・税込）。"
                + (f"安い時期は{_lo}。" if _lo else "") + "楽天トラベルの料金で毎日更新。")
    crumb = f'<a href="{base}">ホーム</a><span aria-hidden="true">›</span><a href="{base}areas/">エリア</a><span aria-hidden="true">›</span><span>{esc(nm)}</span>'
    write(f"{OUT}/areas/{a['key']}/index.html", page(f"areas/{a['key']}/", title, desc, crumb, (f"{esc(_kn)}の格安{_ki}" if _kk else esc(ask)) if a["key"] not in KEEP_TITLE else f"{esc(nm)}の宿がいちばん安い日",
                                                    ("" if _as else f"{esc(nm)}の★4.3以上の宿{len(nos)}軒。宿ごとに、いちばん安い日（神日）がわかります。毎日更新。"), body, base, cover(a["key"], base), LJS(base), "areas"))
    if gap or pen: made.append((a, len(nos), gap[:1]))
    AREA_ROWS.append((a, len(nos), _af.get("lows") or []))


# エリア一覧 /areas/（2026/11/20 案5-B）：地方ごとの表。エリア・県・軒数・安い月・2名の最安
KY, KM = _KY0, _KM0   # エリア一覧・全国ランキングは、いつもの月
_b = "../"
_by = {a["key"]: (a, n, lows) for a, n, lows in AREA_ROWS}
_regs = [r for r in L.REGIONS if any(a["region"] == r for a, _, _ in AREA_ROWS)]
_nav = '<ul class="ar-nav">' + "".join(f'<li><a href="#r{i}">{esc(r)}</a></li>' for i, r in enumerate(_regs)) + "</ul>"
def _arow(a, n, lows):
    lo = "・".join(f"{m}月" for m in lows[:2]) or "—"
    return (f'<tr><th scope="row"><a href="{_b}areas/{a["key"]}/">{esc(a["name"])}</a><small>{esc(a.get("pref", ""))}・{n}軒</small></th>'
            f'<td class="m">{lo}</td><td class="p">{yen(L.AREA_MIN[a["key"]])}〜<small>{L.meal_ja(a["key"])}</small></td></tr>')
_secs = "".join(
    f'<section class="ar-reg" id="r{i}" aria-labelledby="r{i}h"><h2 id="r{i}h">{esc(r)}</h2><table class="ar-tb"><thead><tr><th scope="col">エリア</th><th scope="col">安い月</th><th scope="col" class="p">2名・最安</th></tr></thead><tbody>'
    + "".join(_arow(*_by[a["key"]]) for a in L.LIVE if a["region"] == r and a["key"] in _by) + "</tbody></table></section>"
    for i, r in enumerate(_regs))
_tot = sum(n for _, n, _ in AREA_ROWS)
write(f"{OUT}/areas/index.html", page("areas/", f"エリアから探す｜全国{len(AREA_ROWS)}エリアの安い月と最安値｜YASUMIBI",
      f"全国{len(AREA_ROWS)}エリア・★4.3以上の宿{_tot:,}軒の、いちばん安い月と料金の一覧。温泉地も街のホテルも、安い日に休みを合わせるなら。毎日更新。",
      f'<a href="{_b}">ホーム</a><span aria-hidden="true">›</span><span>エリア</span>', "エリアから探す",
      f"全国{len(AREA_ROWS)}エリア・★4.3以上の宿{_tot:,}軒。エリアごとの、いちばん安い月と料金です。毎日更新。",
      _nav + _secs + f'<p class="gd-next"><a href="{_b}features/yasui-jiki/">国内旅行が安い時期はいつ？（月ごとの全国のまとめ）→</a></p>', _b, cur="areas"))

# 全国版：2食付きの宿と朝食付きの宿で、ランキングを分ける（違う条件の宿は同じ並びに入れない）
LANES = [dict(b=False, path="ranking/", base="../", name="2食付きの宿", other=("ranking/asa/", "朝食付きの宿")),
         dict(b=True, path="ranking/asa/", base="../../", name="朝食付きの宿", other=("ranking/", "食事付きの宿"))]
KY, KM = _KY0, _KM0
for L in LANES:
    allnos = [no for no in H if is_b(H[no]["area"]) == L["b"]]
    if not allnos: continue
    gap, pen, near = rank_sets(allnos)
    base = L["base"]
    mine = [(a, n, g) for a, n, g in made if is_b(a["key"]) == L["b"]]
    links = "".join(f'<li><a href="{base}areas/{a["key"]}/">{esc(a["name"])}<small>{n}軒</small></a></li>' for a, n, _ in mine)
    cond = "1泊朝食付き" if L["b"] else "1泊2食付き"
    sw = (f'<p class="gd-next">このページは<b>{cond}</b>の宿どうしで比べています。'
          f'<a href="{base}{L["other"][0]}">{L["other"][1]}のランキングを見る →</a></p>') if any(is_b(H[no]["area"]) != L["b"] for no in H) else ""
    body = sw
    body += ranking_block("gap", "全国・土曜から神日にずらすと安い宿", "土曜の平均料金と、神日の料金の差が大きい順。", gap, F_GAP, base, True, 5, quip=Q_GAP)
    body += ranking_block("pen", "全国・土曜でも料金が上がりにくい宿", "土曜と平日の料金の差が小さい順。", pen, F_PEN, base, True, 5, quip=Q_PEN)
    body += ranking_block("cospa", "全国・口コミ★4.5以上で、神日の料金が安い宿", "口コミ★4.5以上の宿を、神日の料金が安い順。", cospa(allnos), F_COSPA, base, True, 5, quip=Q_COSPA)
    body += f'<section class="rsec"><h2>エリア別のランキング</h2><div class="reg"><ul>{links}</ul></div></section>'
    tl = "全国の宿ランキング" if not L["b"] else "全国の宿ランキング（朝食付き）"
    crumb = (f'<a href="{base}">ホーム</a><span aria-hidden="true">›</span>' +
             (f'<a href="{base}ranking/">ランキング</a><span aria-hidden="true">›</span><span>朝食付きの宿</span>' if L["b"] else '<span>ランキング</span>'))
    write(f"{OUT}/{L['path']}index.html", page(L["path"], f"{tl}｜土曜からずらすと安い宿・土曜も安い宿・★4.5以上（{KY}年{KM}月）｜YASUMIBI",
          f"口コミ★4.3以上の宿（{cond}）の料金を全日調べて、日をずらすと安くなる宿、土曜でも高くならない宿をランキング。毎日更新。",
          crumb, "日をずらすと安くなる宿ランキング" if not L["b"] else "朝食付きの宿・日をずらすと安くなる宿ランキング",
          f"全国{len(mine)}エリア・{len(allnos)}軒（{cond}）、{KM}月の料金で比べました。毎日更新。", body, base))
print("rank built", [(a["key"], n) for a, n, _ in made])
