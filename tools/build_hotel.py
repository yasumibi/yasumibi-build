"""Build hotel pages (draft: 天悠) into yasumibi-site/hotels/<slug>/ plus the /otoku/ stub."""
import json, os, datetime, html, hashlib, calendar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # このリポジトリ
OUT = os.environ.get("YB_OUT", os.path.join(os.path.dirname(ROOT), "yasumibi-site"))  # 公開用リポジトリ（隣に置く）
INFO = json.load(open(f"{ROOT}/data/hotel_info_20261021.json"))["hotels"]
try:   # 上の写真の縦横（tools/img_size.py が調べる）。ページに書いておくと、写真が届いても下がずれない
    IMG_WH = json.load(open(f"{ROOT}/data/img_sizes.json"))
except FileNotFoundError:
    IMG_WH = {}
WD = "日月火水木金土"
AFF = "589faade.b97f81b7.589faadf.010fa421"


def pack_link(no, arr, d):
    """楽天トラベルの宿ページの「航空券+宿泊（ANA）」と同じ形。宿・泊まる日（翌日に帰る）・大人2名1室。
    出発は楽天と同じく東京（羽田）にして、開いた先で変えてもらう（空にすると赤い注意が出る画面になる）。
    開いた先の「JALから探す」で、同じ宿・日程のままJALに切り替えられる。hotel.js の packLink と同じ"""
    import urllib.parse as _u
    b = d + datetime.timedelta(days=1)
    q = (f"fDptab=1&suOtona=2&suTomariHeya=1&noTomariHotel={no}"
         f"&dHatuToujyouYy={d.year}&dHatuToujyouMm={d.month}&dHatuToujyouDd={d.day}&dTyakuToujyouYy={b.year}&dTyakuToujyouMm={b.month}&dTyakuToujyouDd={b.day}"
         f"&dCheckInYy={d.year}&dCheckInMm={d.month}&dCheckInDd={d.day}&dCheckOutYy={b.year}&dCheckOutMm={b.month}&dCheckOutDd={b.day}"
         f"&cdHatuKuukou=HND&cdTyakuKuukou={arr}&cdHatuKuukouHukuro={arr}&cdTyakuKuukouHukuro=HND")
    u = "https://package.travel.rakuten.co.jp/anafrt/hotel/searchHotelExecute?" + q
    e = _u.quote(u, safe="")
    return f"https://hb.afl.rakuten.co.jp/hgc/{AFF}/?pc={e}&m={e}"


def short_rev(t, n=48):
    """口コミの抜き出しを短くする（長い文は読みにくいので。2026/11/17）。n字以内の、文の切れ目（。！!）で切る"""
    if len(t) <= n: return t.rstrip("。")
    cut = max((t.rfind(c, 0, n) for c in "。！!？?"), default=-1)
    return (t[:cut] if cut >= 20 else t[:n]).rstrip("。、")


def pack_note(d):
    w = "月火水木金土日"[d.weekday()]
    return f"{d.month}/{d.day}({w})泊・2名・羽田発で開きます（空港は変更できます）"
# 楽天アフィリエイトの公式素材（楽天カードの券面だけ・200x200）。加工せず縮めて表示する。
RK_FACE = ("https://hbb.afl.rakuten.co.jp/hsb/58adb89a.1783e5b6.58ad7ff2.3c792b49/?me_id=2101008&me_adv_id=373425&t=pict",
           "https://hb.afl.rakuten.co.jp/hsc/58adb89a.1783e5b6.58ad7ff2.3c792b49/?link_type=pict&ut=eyJwYWdlIjoic2hvcCIsInR5cGUiOiJwaWN0IiwiY29sIjoxLCJjYXQiOiIxIiwiYmFuIjozNzM0MjUsImFtcCI6ZmFsc2V9")


def logo_html(base, href=None):
    href = base if href is None else href
    return (f'<a class="brand" href="{href}" aria-label="YASUMIBI ホーム">'
            f'<img class="lg-l" src="{base}assets/img/logo.png" alt="YASUMIBI" width="714" height="120">'
            f'</a>')   # 暗い色のロゴは使っていない（ダークモードなし）。読み込まないよう外した

def esc(s): return html.escape(str(s), quote=True)
def yen(v): return "¥{:,}".format(v)
def wd(y, m, d): return WD[(datetime.date(y, m, d).weekday() + 1) % 7]

_BUILT = set()   # この回にページを作った宿


def ver(*files):
    h = hashlib.md5()
    for f in files: h.update(open(f"{OUT}/assets/{f}", "rb").read())
    return h.hexdigest()[:8]

HEAD = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="{robots}">
<title>{title}</title>
<meta name="description" content="{desc}">
{og}<link rel="canonical" href="https://yasumibi.com/{canon}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..900&display=swap" media="print" onload="this.media='all'"><noscript><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,400..900&display=swap"></noscript>
<link rel="stylesheet" href="{base}assets/site.css?v={v1}">
<link rel="stylesheet" href="{base}assets/hotel.css?v={v2}">
<link rel="icon" href="{base}assets/img/favicon-48.png" sizes="48x48" type="image/png"><link rel="icon" href="{base}assets/img/favicon-192.png" sizes="192x192" type="image/png">
<link rel="apple-touch-icon" href="{base}assets/img/apple-touch-icon.png">\n<link rel="manifest" href="{base}manifest.webmanifest">\n<meta name="theme-color" content="#ffffff">\n<meta name="apple-mobile-web-app-title" content="YASUMIBI">
</head>
<body class="app">
"""

def footer(base):
    return f"""<div class="wrap"><footer class="site">
  <nav aria-label="サイト情報"><a href="{base}about/">YASUMIBIについて</a><a href="{base}about/#operator">運営者情報</a><a href="{base}privacy/">プライバシーポリシー</a><a href="{base}disclosure/">広告の掲載について</a></nav>
  <div>本サイトは楽天アフィリエイトを利用しています。掲載している料金は調べた時点のもので、予約時の料金と異なる場合があります。</div>
  <div><a href="https://webservice.rakuten.co.jp/" target="_blank" rel="noopener">Supported by Rakuten Developers</a>　© YASUMIBI</div>
</footer></div>
"""

def tabbar(base, cur):
    items = [("home", "ホーム", f"{base}", '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>'),
             ("area", "エリア", f"{base}#kamibi", '<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>'),
             ("date", "日付", f"{base}#kamibi", '<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>'),
             ("otoku", "さらに安く", f"{base}otoku/", '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v9M9.5 9.5h4a1.8 1.8 0 0 1 0 3.6h-3a1.8 1.8 0 0 0 0 3.6h4"/>')]
    a = "".join(f'<a href="{h}"{" aria-current=\"page\"" if k == cur else ""} class="t-{k}"><svg viewBox="0 0 24 24" aria-hidden="true">{p}</svg><span>{t}</span></a>' for k, t, h, p in items)
    return f'<nav class="tabbar" aria-label="メニュー">{a}</nav>'

import sys as _sys; _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import summary_rows, is_b, plan_s, plan_l, COND_PLAN, usual_price, is_hc, place_of, lowest_upcoming, WD_JA, summary_text, ev_bar_line
from common import CARD_CAMP, CARD_BONUS, camp_html, camp_live, camp_ok
from common import FETCHED, PRH, fa_label, fa_range, PRICE_NOTE, TODAY, parking_text
from common import AREAS, gw_link
from tagarea import pages_for_hotel
from common import tabbar, footer, site_header, og_meta, load_area, logo_html, CARD_AFF, SLUG, jan_min, MONTHS, DEFAULT_YM, KY, KM, ASOF_BY_AREA, ASOF, AREA_JA, month_prices
AREA = load_area()

# ------------------------------------------------------------------ all hotels
TIER_JA = {"mid": "2名で5万円前後", "high": "2名で10万円前後"}
FEAT = {("hakone","mid"):"hakone-5man",("hakone","high"):"hakone-10man",("atami","mid"):"atami-5man",("atami","high"):"atami-10man"}
import urllib.parse
v1 = ver("site.css"); v2 = ver("hotel.css", "hotel.js")
base = "../../"

def months_for(h):
    out = []
    for (y, m) in MONTHS:
        nd = calendar.monthrange(y, m)[1]
        out.append(dict(y=y, m=m, days=nd, p=month_prices(h["no"], y, m)))
    return out, (ASOF_BY_AREA.get(h["area"]) or ASOF)

def peer_li(h):
    v = jan_min(h["p"]); ds = [i + 1 for i, x in enumerate(h["p"]) if x == v]
    dl = "・".join(f"{KM}/{d}({wd(KY, KM, d)})" for d in ds[:2]) + (f"など{len(ds)}日" if len(ds) > 2 else "")
    return (f'<li><a href="../{SLUG[h["no"]][0]}/"><img class="pth" src="{esc(INFO.get(str(h["no"]),{}).get("thumb",""))}" alt="" loading="lazy" width="72" height="48"><span class="pn">{esc(SLUG[h["no"]][1])}<small>{esc(h["loc"])}・★{h["avg"]:.2f}</small></span>'
            f'<span class="pv">{yen(v)}<small>神日 {dl}</small></span></a></li>')


# ---- 楽天トラベル HotelDetailSearch（2026-10-21取得）
import re as _re
INTRO = {  # 宿の紹介文：期間限定の告知・順位の主張は省いて、宿の言葉のまま短く
 1727:"明治11年創業の箱根のクラシックホテル。", 7666:"旅館甲子園優勝の宿。", 15488:"熱海の老舗旅館で、心休まる寛ぎの時間をごゆっくりお過ごしください。",
 19786:"女性に優しい美肌の湯が自慢の縁結びの宿。", 75291:"全室源泉掛け流し半露天付き。こだわりの大人の隠れ家。",
 149439:"楽天ゴールドアワード＆日本の宿アワード受賞。新鮮な海の幸懐石。", 158501:"箱根の絶景を眺めるインフィニティ温泉と、全客室温泉露天風呂付き客室。",
 196679:"2026年3月31日グランドオープン。熱海の特等席に誕生したホテル。JR熱海駅より徒歩8分。"}
HILITE = {16108:"全客室露天風呂付き",151465:"全23室に源泉かけ流しの露天風呂",158501:"全客室露天風呂付き",165555:"全室露天風呂付き",
 149477:"全室露天風呂付き",75291:"全室半露天風呂付き",179729:"全室天然温泉風呂付き",1970:"源泉かけ流し",50826:"13種の湯処",7669:"日本庭園"}
SKIP_FAC = {"ファックス送信可","E-Mail送信可","モーニングコール","宅配便","パソコン利用可","自動販売機","禁煙ルーム","喫煙ルーム","綿棒","全館禁煙"}
PROMO = _re.compile(r"クーポン|セール|限定|OFF|ＯＦＦ|％|%|円[〜～]|ポイント|割引|特典|プレゼント|空室|残り|わずか|No\.?1|ＮＯ|NO\.?1|ランキング|受賞|アワード|キャンペーン|予約|最安|お得")
def promo_clean(t):
    """宿の紹介文から、期間限定の告知・順位・値引きの言葉を含むかたまりを外す。"""
    segs = [x.strip(" 　・") for x in _re.split(r"[★☆◆◇■□【】！!♪◎●]|\s{2,}", t or "")]
    keep = [x for x in segs if x and not PROMO.search(x)]
    s = "　".join(keep).strip()
    return s if len(s) >= 8 else ""
DET = {}
for ln in open(f"{ROOT}/data/hotel_detail_20261021.tsv", encoding="utf-8"):
    c = ln.rstrip("\n").split("\t")
    no = int(c[0]); rt = [float(x) for x in c[3].split(",")]
    ur = c[8]
    dm = _re.search(r"(\d{4})-(\d{2})-(\d{2}) \d{2}:\d{2}:\d{2}投稿", ur)
    body = _re.sub(r"\s*\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}投稿\s*$", "", ur)
    body = _re.sub(r"(クチコミの詳細はこちらから.*|他の画像やクチコミの.*|クチコミの詳…)$", "", body).rstrip("… ").rstrip()
    fac = [x.strip() for x in c[9].split("、")]
    fac = [x for x in fac if x and len(x) <= 12 and not _re.search(r"[。：:【＜※]", x) and x not in SKIP_FAC][:10]
    DET[no] = dict(ra=float(c[1] or 0), rc=int(c[2] or 0), rt=rt, ci=c[4], co=c[5], rn=int(c[6] or 0), intro=INTRO.get(no, promo_clean(c[7])),
                   rev=body, rdate=(f"{int(dm.group(2))}月{int(dm.group(3))}日" if dm else ""), fac=fac, hi=HILITE.get(no, ""))
RT_LABEL = ["サービス", "立地", "部屋", "設備・アメニティ", "風呂", "食事"]
NO_AREA = {h["no"]: h["area"] for h in AREA["hotels"]}
AREA_RT = {}
for _a in set(NO_AREA.values()):
    _rs = [DET[n]["rt"] for n, a in NO_AREA.items() if a == _a and n in DET]
    AREA_RT[_a] = [round(sum(r[i] for r in _rs if r[i]) / max(1, sum(1 for r in _rs if r[i])), 2) for i in range(6)] if _rs else [0] * 6


def strengths(no):
    """エリアの★4.3以上の宿の平均より0.1以上高い項目（高い順に2つまで）。"""
    d = DET.get(no); a = NO_AREA.get(no)
    if not d or not a: return []
    av = AREA_RT[a]
    gap = sorted(((d["rt"][i] - av[i], RT_LABEL[i]) for i in range(6) if d["rt"][i] and av[i]), reverse=True)
    return [l for g, l in gap if g >= 0.1][:2]

def feat_html(no, name, base_link_aff):
    d = DET.get(no)
    if not d: return ""
    rv_u = f"https://review.travel.rakuten.co.jp/hotel/voice/{no}/"
    rv_link = f"https://hb.afl.rakuten.co.jp/hgc/{AFF}/?pc={urllib.parse.quote(rv_u, safe='')}&m={urllib.parse.quote(rv_u, safe='')}"
    top = max(d["rt"])
    av = AREA_RT.get(NO_AREA.get(no), [0] * 6)
    bars = "".join(f'<li{" class=\"tp\"" if v == top else ""}><span class="rl">{l}</span><span class="rb"><i style="width:{v/5*100:.1f}%"></i>{f'<em style="left:{a/5*100:.1f}%" title="エリア平均 {a:.2f}"></em>' if a else ''}</span><span class="rv">{v:.2f}</span></li>' for l, v, a in zip(RT_LABEL, d["rt"], av) if v)
    st = strengths(no); an = AREA_JA.get(NO_AREA.get(no), "")
    st_html = (f'<p class="strong"><b>この宿の強み</b>{"・".join(st)}<small>（{an}の★4.3以上の平均より高い）</small></p>' if st
               else f'<p class="strong"><b>この宿の評価</b>どの項目も、{an}の★4.3以上の宿の平均に近い</p>')
    hi = f'<span class="hi">{esc(d["hi"])}</span>' if d["hi"] else ""
    fac = "".join(f"<li>{esc(x)}</li>" for x in d["fac"])
    rev_html = (f"""<figure class="rev">
          <figcaption>最近の口コミ{('（' + d['rdate'] + '投稿）') if d['rdate'] else ''}</figcaption>
          <blockquote><p>{esc(short_rev(d['rev']))}…</p></blockquote>
          <a href="{esc(rv_link)}" target="_blank" rel="noopener sponsored">口コミをもっと読む（楽天トラベル）<span aria-hidden="true">→</span></a>
        </figure>""" if d["rev"] else "")
    return f"""
        {('<blockquote class="intro"><p>' + esc(d['intro']) + '</p><cite>宿の紹介文より（楽天トラベル）</cite></blockquote>') if d['intro'] else ''}
        <ul class="facts">{('<li>' + hi + '</li>') if hi else ''}<li><span>客室数</span><b>{d['rn']}室</b></li><li><span>チェックイン</span><b>{d['ci']}</b></li><li><span>チェックアウト</span><b>{d['co']}</b></li></ul>
        <div class="rate">
          <div class="rate-hd"><h3>泊まった人の評価</h3><span><b>{d['ra']:.2f}</b>／5（{d['rc']:,}件）</span></div>
          {st_html}
          <ul class="bars">{bars}</ul>
          <p class="bars-lg"><i></i>{an}の★4.3以上の宿の平均</p>
        </div>
{rev_html}
        {('<div class="fac"><h3>館内の施設</h3><ul>' + fac + '</ul></div>') if fac else ''}"""

# キャンペーンの期限を過ぎたら、2.5倍の注記は出さない（毎日の更新で切り替わる）
OT_RATE = (f'<li>エントリーして楽天カードで事前決済：国内宿泊のポイント2.5倍</li><li>楽天カード以外で払う：1倍</li><li>2.5倍の対象：{CARD_CAMP["book_end_ja"]}までの予約・{CARD_CAMP["out_last_ja"]}チェックアウトまで</li>'
           if camp_live() else "<li>楽天カードで事前決済すると、ポイントが多くもらえます（100円につき1ポイント）</li>")
OT_NOTE = "（要エントリー・2.5倍。特典分は税抜で計算）" if camp_live() else "（カード通常分）"
CAMP_NOTE = (f'2.5倍の条件：予約前のエントリーと、楽天カードでの事前決済。対象：{CARD_CAMP["book_end_ja"]}までの予約・{CARD_CAMP["out_last_ja"]}チェックアウトまで。特典分は税抜料金で計算。'
             if camp_live() else "")
CAMP_COND = f'（要エントリー。2.5倍は{CARD_CAMP["out_last_ja"]}チェックアウトまで）' if camp_live() else ""

built = 0
for meta in AREA["hotels"]:
    if str(meta["no"]) not in INFO: continue   # 写真・アクセスがまだ無い宿は、施設情報を取ってから作る
    slug, name, full = SLUG[meta["no"]]
    months, asof = months_for(meta)
    H = dict(slug=slug, no=meta["no"], name=name, full=full, area=AREA_JA[meta["area"]], ak=meta["area"], sub=meta["loc"], tier=TIER_JA[meta["tier"]],
             avg=meta["avg"], cnt=meta["cnt"], asof=asof, aff=AFF, months=months)
    # 泊まる日ごとの取得日時（楽天の規約：1時間に1回より少ない更新なので、料金のそばに更新日時を出す）
    _fe = FETCHED.get(meta["area"], {}); _pr = PRH.get(str(meta["no"]), {})
    H["fa"] = {k: fa_label(v) for k, v in _fe.items() if k in _pr}
    info = INFO[str(meta["no"])]
    H["thumb"] = info.get("thumb", ""); H["areaKey"] = meta["area"]; H["loc"] = meta["loc"]
    PS, PL = plan_s(meta["area"]), plan_l(meta["area"]); H["plan"] = PS
    _u = usual_price(meta["no"])   # ハイクラス：この先半年の料金の中央値が高い宿にだけラベル
    HCL = (f'<span class="hcl">ハイクラス<small>いつもは2名{_u / 10000:.1f}万円</small></span>' if is_hc(meta["no"], meta["area"]) else "")
    # 「同じ日に安い、近くの宿」はやめた（2026/11/17：この宿を見に来た人に、ほかの宿をすすめない）。そのデータ（H["alts"]）も出さない
    _iu = f"https://travel.rakuten.co.jp/HOTEL/{meta['no']}/{meta['no']}.html"
    info_link = f"https://hb.afl.rakuten.co.jp/hgc/{AFF}/?pc={urllib.parse.quote(_iu, safe='')}&m={urllib.parse.quote(_iu, safe='')}"
    dmi = next((i for i, mm in enumerate(months) if (mm["y"], mm["m"]) == DEFAULT_YM), 0)
    # 最初に開く月：その宿の「半年でいちばん安い日」がある月（2026/11/24 決定）。見出しの神日・下の「安い日」・検索結果の説明文の金額をそろえる。
    # すぐ先の日は予定を立てにくいので、今日から14日より先の日から探す。無ければ今日以降、それも無ければ（満室）いつもの月（約75日先）
    _cut = TODAY + datetime.timedelta(days=14)
    def _fmin(mm, frm):
        vs = [v for i, v in enumerate(mm["p"][:mm["days"]]) if v and datetime.date(mm["y"], mm["m"], i + 1) >= frm]
        return min(vs) if vs else 0
    for _frm in (_cut, TODAY):
        _c = [(_fmin(mm, _frm), i) for i, mm in enumerate(months) if _fmin(mm, _frm)]
        if _c: dmi = min(_c)[1]; break
    H["dm"] = dmi
    H["camp"] = dict(bookEnd=CARD_CAMP["book_end"], outLast=CARD_CAMP["out_last"], bonus=CARD_BONUS)
    m0 = months[dmi]
    # カレンダーは JS で描くので、先に高さを取っておく（最初の画面に上げたので、ずれ＝CLS を出さない）
    _rows = -(-(((datetime.date(m0["y"], m0["m"], 1).weekday() + 1) % 7) + m0["days"]) // 7)
    _calh = 26 + _rows * 58
    # 今日以前の日は数えない（まとめ・題名の「いちばん安い日」と同じ。2026/12/1 見出しは11日・まとめは10日と食い違っていた）
    _ok0 = lambda i: datetime.date(m0["y"], m0["m"], i + 1) > TODAY
    mn0 = min([v for i, v in enumerate(m0["p"]) if v and _ok0(i)] or [0])
    # 最初の表示の中身を、HTMLに先に書いておく（2026/11/16。スマホではJSが動く前に一度描かれ、あとから文字が入って下がずれていた＝CLS）。
    # 中身は hotel.js の renderHero・renderBar と同じ（JSはあとで同じものを書き直す）
    _lab0 = lambda d: f'{m0["m"]}/{d}({WD[(datetime.date(m0["y"], m0["m"], d).weekday() + 1) % 7]})'
    if mn0:
        _ds = [i + 1 for i, v in enumerate(m0["p"]) if v == mn0 and _ok0(i)]
        k_days0 = f'{m0["m"]}月 ' + "・".join(_lab0(d) for d in _ds[:3]) + (f"など{len(_ds)}日" if len(_ds) > 3 else "泊")
        k_price0 = f"¥{mn0:,}"
        _sat = [v for i, v in enumerate(m0["p"]) if v and _ok0(i) and datetime.date(m0["y"], m0["m"], i + 1).weekday() == 5
                and not ((m0["m"] == 12 and i + 1 >= 29) or (m0["m"] == 1 and i + 1 <= 3))]
        _sa = round(sum(_sat) / len(_sat)) if _sat else 0
        _gap = _sa - mn0 if _sa > mn0 else 0
        hsv0 = ('<a href="#sv-h">' + (f"土曜より <b>{_gap:,}円安い</b>" if _gap else "この日は神日") + "<span>／</span>"
                f'楽天カード入会で <b>+{CARD_BONUS:,}円分</b> <span aria-hidden="true">›</span></a>')
        _iso = f'{m0["y"]}-{m0["m"]:02d}-{_ds[0]:02d}'; _fa = H["fa"].get(_iso, "")
        svp0 = (f'{_lab0(_ds[0])}泊（神日）・2名{PS}・税込 <b>¥{mn0:,}</b>'
                + (f'<small class="fa">{_fa}取得（楽天トラベル）<a href="{base}{PRICE_NOTE}">料金について</a></small>' if _fa else ""))
        _x = mn0 // 100 + ((mn0 * 10 // 11) // 200 if camp_ok(datetime.date(m0["y"], m0["m"], _ds[0])) else 0)
        bw0 = f'{esc(H["name"])}｜{_lab0(_ds[0])}泊・2名・{PS}・神日'; ba0 = f"¥{mn0:,}"; br0 = f"楽天カードなら+{_x:,}円分"
    else:
        bw0 = ba0 = br0 = ""
        k_days0 = f'{m0["m"]}月は{"朝食付き" if PS == "1泊朝食" else "2食付き"}プランの空室がありません'; k_price0 = "—"; hsv0 = ""; svp0 = ""
    kd = [i + 1 for i, v in enumerate(m0["p"]) if v == mn0 and _ok0(i)]
    # 楽パック（航空券＋宿）：飛行機で行くエリアだけ（areas.json の pack＝ANAの到着空港）。料金は出さない（2026/11/17）
    _pk = next((a.get("pack") for a in AREAS if a["key"] == meta["area"]), None)
    pack_html = ""
    if _pk:
        H["pk"] = _pk
        _d0 = datetime.date(m0["y"], m0["m"], kd[0]) if mn0 else None
        pack_html = f"""
      <section class="pk" aria-labelledby="pk-h"{'' if _d0 else ' hidden'}>
        <div class="pk-hd"><h2 id="pk-h">飛行機で行くなら</h2><span class="pr">PR</span></div>
        <p class="pk-t">ANA・JALの航空券と、この宿をまとめて予約（楽天トラベルの楽パック）</p>
        <p class="pk-n" id="pk-n">{pack_note(_d0) if _d0 else ""}</p>
        <a class="pk-go" id="pk-go" href="{pack_link(meta["no"], _pk, _d0) if _d0 else "#"}" target="_blank" rel="sponsored noopener"><svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z"/></svg>航空券＋宿をまとめて探す</a>
      </section>"""
    pts0 = mn0 * 2 // 100
    diff0 = pts0 - mn0 // 100
    # パンくずは、どの宿も「ホーム › エリア › 宿」にそろえる（2026/11/20。前は箱根・熱海だけ特集だった。特集へは「この宿が載っている特集」から）
    crumb_area = f'{base}areas/{meta["area"]}/'
    _mine = jan_min(meta["p"])   # 同じエリアで、1月の神日が近い価格の宿を6軒
    peers = sorted([h for h in AREA["hotels"] if h["area"] == meta["area"] and h["no"] != meta["no"] and str(h["no"]) in INFO and jan_min(h["p"])],
                   key=lambda h: abs(jan_min(h["p"]) - _mine))[:6]
    peers.sort(key=lambda h: jan_min(h["p"]))
    peer_html = "".join(peer_li(h) for h in peers)
    room_html = (f'<figure class="room"><a href="{esc(info_link)}" target="_blank" rel="noopener sponsored"><img src="{esc(info["room"])}" alt="{esc(name)}の客室（楽天トラベル掲載写真）" loading="lazy"></a><figcaption>客室の一例（写真：楽天トラベル）</figcaption></figure>' if info.get("room") else "")
    kdl = "・".join(f"{m0['m']}/{d}({wd(m0['y'], m0['m'], d)})" for d in kd[:3])   # 最初に開く月（空室が無ければ別の月）に合わせる
    # 検索する人の言葉（宿名＋安い日・最安値）に合わせる。料金は毎日の更新で新しくなる
    _lo = lowest_upcoming(meta["no"])
    if _lo:
        title = f"{name}の安い日・最安値｜{place_of(meta)}・2名{PS}{yen(_lo[0])}〜｜YASUMIBI"
        desc = (f"{name}（{place_of(meta)}）の宿泊料金を、この先半年のすべての日で比べました。いちばん安いのは"
                f"{_lo[1].month}/{_lo[1].day}({WD_JA[_lo[1].weekday()]})泊の{yen(_lo[0])}（2名{PS}・税込）。楽天トラベルの料金から毎日更新。")
    else:
        title = f"{name}の安い日・最安値｜{place_of(meta)}｜YASUMIBI"
        desc = f"{name}（{place_of(meta)}）が安い日を、この先半年のすべての日で調べています。楽天トラベルの料金から毎日更新。"
    _pk = parking_text(meta["no"])   # 駐車場（宿の説明をそのまま。2026/12/24）
    _rows = summary_rows(meta["no"])   # 文章ではなく、数字が先に目に入る表にする（2026/11/10 案B）
    # 月ごとの料金を、HTMLの文字でも出す（2026/12/15。カレンダーはJSで描くので、日ごとの料金が文字になっていなかった）
    _fut = lambda mm: [(datetime.date(mm["y"], mm["m"], i + 1), v) for i, v in enumerate(mm["p"][:mm["days"]]) if v and datetime.date(mm["y"], mm["m"], i + 1) > TODAY]
    _all = [v for mm in months for _, v in _fut(mm)]
    # ④ まとめに「この先半年の料金」：宿名＋料金・値段で探す人に、幅で答える
    if _rows and _all:
        _rows = [("料金の幅", f"¥{min(_all):,}〜¥{max(_all):,}<small class=\"kv-s\">この先半年・2名{PS}</small>")] + _rows
    _dl = lambda d: f"{d.month}/{d.day}({WD_JA[d.weekday()]})"
    # GWの行（2026/12/15）：この宿のGW（4/29〜5/8の夜）でいちばん安い夜 → エリア×GWのページ（無ければ全国のGW）。宿は3か月以上前から選ぶので、GWまで出す
    _gl = gw_link(meta["area"])
    if _rows and _gl:
        _gv = [(int(PRH.get(str(meta["no"]), {}).get((_gl["n0"] + datetime.timedelta(days=i)).isoformat(), 0) or 0),
                _gl["n0"] + datetime.timedelta(days=i)) for i in range((_gl["n1"] - _gl["n0"]).days + 1)]
        _gv = [x for x in _gv if x[0] and x[1] > TODAY]
        if _gv:
            _gp, _gd = min(_gv, key=lambda x: (x[0], x[1]))
            _rows = _rows + [(f"{_gl['short']}でいちばん安い", f'<a class="kv-gw" href="{base}{_gl["url"]}">¥{_gp:,}　{_dl(_gd)}泊<small>{esc(_gl["nm"])}の日ごとの宿泊料金 ›</small></a>')]
    _ml = ""
    for mm in months:
        fs = _fut(mm)
        if not fs:
            if any(datetime.date(mm["y"], mm["m"], i + 1) > TODAY for i in range(mm["days"])):
                _ml += f'<dt>{mm["m"]}月</dt><dd>{"朝食付き" if PS == "1泊朝食" else "2食付き"}プランの空室がありません</dd>'
            continue
        lo3 = sorted(fs, key=lambda x: (x[1], x[0]))[:3]
        hv = max(v for _, v in fs); hi = [d for d, v in fs if v == hv][:2]
        _ml += (f'<dt>{mm["m"]}月</dt><dd><span class="ml-lo"><b>安い日</b>' + "、".join(f"{_dl(d)} ¥{v:,}" for d, v in lo3) + "</span>"
                + (f'<span class="ml-hi"><b>高い日</b>' + "、".join(f"{_dl(d)} ¥{hv:,}" for d in hi) + "</span>" if hv > lo3[0][1] else "") + "</dd>")
    # ② 「料金比較」：最初に開く月の中身を、HTMLに先に書いておく（hotel.js の renderRange と同じ中身。JSはあとで同じものを書き直す）
    _vs = [v for _, v in _fut(m0)]
    if _vs:
        _mn, _mx = min(_vs), max(_vs)
        _sv = [v for d, v in _fut(m0) if d.weekday() == 5 and not ((d.month == 12 and d.day >= 29) or (d.month == 1 and d.day <= 3))]
        _sa = round(sum(_sv) / len(_sv)) if _sv else 0
        _so = sum(1 for i in range(m0["days"]) if datetime.date(m0["y"], m0["m"], i + 1) > TODAY and not m0["p"][i])
        _d1 = next(d for d, v in _fut(m0) if v == _mn)
        _ex = _mn // 100 + ((_mn * 10 // 11) // 200 if camp_ok(_d1) else 0)
        range0 = (f'<div><div class="l">神日（最安）</div><div class="v ok">¥{_mn:,}</div><div class="d">楽天カードなら +{_ex:,}円分</div></div>'
                  f'<div><div class="l">最高</div><div class="v">¥{_mx:,}</div><div class="d">神日との差 {_mx - _mn:,}円</div></div>'
                  f'<div><div class="l">土曜の平均</div><div class="v{" up" if _sa > _mn else ""}">{f"¥{_sa:,}" if _sa else "—"}</div><div class="d">{f"神日より +{_sa - _mn:,}円" if _sa else ""}</div></div>'
                  f'<div><div class="l">満室・プランなし</div><div class="v">{_so}日</div><div class="d">{m0["days"]}日中</div></div>')
    else:
        range0 = f'<div><div class="l">満室・プランなし</div><div class="v">{m0["days"]}日</div><div class="d">この月は{PL}プランがありません</div></div>'
    # ③ 「予約へ」：最初に選ばれている日（神日）の楽天トラベルへ。JSが動かなくても押せるように
    if mn0:
        _a = datetime.date(m0["y"], m0["m"], _ds[0]); _b = _a + datetime.timedelta(days=1)
        _pu = (f"https://hotel.travel.rakuten.co.jp/hotelinfo/plan/{meta['no']}?f_nen1={_a.year}&f_tuki1={_a.month}&f_hi1={_a.day}"
               f"&f_nen2={_b.year}&f_tuki2={_b.month}&f_hi2={_b.day}&f_heya_su=1&f_otona_su=2")
        cta0 = f"https://hb.afl.rakuten.co.jp/hgc/{AFF}/?pc={urllib.parse.quote(_pu, safe='')}&m={urllib.parse.quote(_pu, safe='')}"
    else:
        cta0 = info_link
    _sum = (f'<section class="hsum" aria-labelledby="hsum-h"><h2 id="hsum-h">{esc(name)}の安い日</h2>'
            f'<dl class="kv">{"".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in _rows)}</dl>'
            f'<small>2名{PS}・税込。{fa_range(meta["area"], PRH.get(str(meta["no"]), {}).keys())}（楽天トラベル）。<a class="fa-l" href="{base}{PRICE_NOTE}">料金について</a></small></section>') if _rows else ""
    _ht = pages_for_hotel(meta["no"])   # この宿があてはまる「エリア×こだわり」のページへ
    _tags_html = ('<div class="htags"><h3>' + esc(H['area']) + 'で、同じこだわりの宿</h3><ul>'
                  + "".join(f'<li><a href="{base}tags/{s}/{meta["area"]}/">{esc(n)}<small>{c}軒</small></a></li>' for s, n, q, c in _ht) + "</ul></div>") if _ht else ""
    _wh = IMG_WH.get(info.get("img", ""))
    hero_wh = f' width="{_wh[0]}" height="{_wh[1]}"' if _wh else ""
    page = HEAD.format(robots="index,follow", title=esc(title), desc=esc(desc), canon=f"hotels/{H['slug']}/", base=base, v1=v1, v2=v2, og=og_meta(esc(title), esc(desc), f"hotels/{H['slug']}/",
            f"https://yasumibi.com/assets/og/{slug}.jpg" if os.path.exists(f"{OUT}/assets/og/{slug}.jpg") else None)) + f"""
    {site_header(base)}
    <div class="wrap">
      <nav class="crumb" aria-label="現在地"><a href="{base}">ホーム</a><span>›</span><a href="{base}areas/">エリア</a><span>›</span><a href="{crumb_area}">{H['area']}</a><span>›</span><b>{esc(H['name'])}</b></nav>
    </div>

    <main>
    <header class="hhero">
      <a class="hphoto" href="{esc(info_link)}" target="_blank" rel="noopener sponsored" aria-label="楽天トラベルで{esc(H['name'])}の写真と詳細を見る">
        <img src="{esc(info.get('thumb') or info.get('img',''))}"{hero_wh}{(' data-hi="' + esc(info['img']) + '"') if info.get('thumb') and info.get('img') else ''} alt="{esc(H['name'])}の外観・館内（楽天トラベル掲載写真）" fetchpriority="high">
        <span class="credit">写真：楽天トラベル</span>
      </a>
      <div class="wrap">
        <div class="hcard">
          <div class="chips"><span class="star43"><i aria-hidden="true">★</i>{H['avg']:.2f}<small>口コミ{H['cnt']:,}件</small></span>{HCL}</div>
          <h1>{esc(H['name'])}{f"<small>{esc(H['full'])}</small>" if H['full'] != H['name'] else ""}</h1>
          <div class="hk">
            <div class="kl"><span class="tag">神日</span><span id="k-days">{k_days0}</span></div>
            <div class="kp"><span id="k-price" class="num">{k_price0}</span><span class="u">2名{PS}・税込</span></div>
          </div>
          <p class="hsv" id="hsv">{hsv0}</p>
          <div class="hact g2">
            <button type="button" class="fav" id="fav" aria-pressed="false" aria-label="お気に入り"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5s-7.5-4.6-9.2-9.3C1.6 7.8 3.9 4.5 7.3 4.5c2 0 3.6 1.1 4.7 2.7 1.1-1.6 2.7-2.7 4.7-2.7 3.4 0 5.7 3.3 4.5 6.7-1.7 4.7-9.2 9.3-9.2 9.3z"/></svg><span>お気に入り</span></button>
            <a class="hgo" id="h-cta" href="{esc(cta0)}" target="_blank" rel="noopener sponsored">楽天トラベルで予約へ</a>
          </div>
        </div>
        <section class="blk hcal-top" aria-labelledby="calh">
        <div class="sh"><h2 id="calh">神日カレンダー</h2><span class="j">日付を押すと料金が下に出ます</span></div>
        <div class="mtabs" role="tablist" aria-label="月">{''.join(f'<button type="button" role="tab" data-mi="{i}" aria-selected="{str(i==dmi).lower()}">{mm["m"]}月</button>' for i, mm in enumerate(months))}{'' if len(months) >= 5 else '<span class="soon">ほかの月は準備中</span>'}</div>
        <div class="pills" role="group" aria-label="泊まる曜日">
          <button type="button" data-wd="all" aria-pressed="true">すべて</button>
          <button type="button" data-wd="sat" aria-pressed="false">土曜</button>
          <button type="button" data-wd="wk" aria-pressed="false">平日</button>
        </div>
        <div class="hcal" id="hcal" style="min-height:{_calh}px"></div>
        <div class="legend cal-lg"><span><i class="lg-min"></i>神日</span><span><i class="lg-t1"></i>+15%まで</span><span><i class="lg-t2"></i>+35%まで</span><span><i class="lg-t3"></i>それ以上</span><span><i class="lg-so"></i>満室</span></div>
      </section>
      </div>
    </header>

    <div class="wrap">
      {_sum}<!--xf-b-->
      <section class="sv" aria-labelledby="sv-h"><details class="sv-d">
    <summary class="sv-hd"><h2 id="sv-h">この宿をいちばん安く泊まるには</h2><span class="pr">PR</span><span class="sv-sub">楽天カードの特典・事前決済のポイント</span></summary>
    <p class="sv-price" id="sv-price">{svp0}</p>
    <div id="sv-card"></div>
    <a class="sv-go" href="{base}rakuten-card/">楽天カードについて詳しく見る <span aria-hidden="true">→</span></a>
  </details></section>{pack_html}



      <section class="blk" aria-labelledby="prh">
        <div class="sh"><h2 id="prh">近くの宿の安い日</h2><span class="j">{H['area']}・同じ価格帯の宿（{KY}年{KM}月）</span></div>
        <ul class="peers">{peer_html}</ul>
      </section>

      <section class="blk" aria-labelledby="rgh">
        <div class="sh"><h2 id="rgh">料金比較</h2><span class="j" id="rg-month">{m0["y"]}年{m0["m"]}月泊</span></div>
        <div class="range" id="range">{range0}</div>
        {(f'<details class="ml"><summary>月ごとの安い日・高い日（{months[0]["m"]}月〜{months[-1]["m"]}月）</summary><dl class="mlist">' + _ml + '</dl></details>') if _ml else ''}
      </section>

      <section class="blk" aria-labelledby="fth">
        <div class="sh"><h2 id="fth">宿の特徴</h2></div>
        {feat_html(meta["no"], name, info_link)}
        <!--xf-a-->{_tags_html}
        {room_html}
        <dl class="acc"><dt>アクセス</dt><dd>{esc(info.get('access',''))}</dd><dt>最寄り駅</dt><dd>{esc(info.get('station',''))}</dd>{(f'<dt>駐車場</dt><dd>{esc(_pk)}</dd>') if _pk else ''}</dl>
        <p class="note">※宿の情報・評価・口コミは楽天トラベルの掲載内容です（2026年10月21日時点）。</p>
      </section>


      <ul class="cond">
        <li>料金：大人2名・1室・{PL}の最安プラン（2名合計・税込）</li>
        <li>楽天トラベルから取得。取得日時は日付を押すと出ます（<a href="{base}{PRICE_NOTE}">料金について</a>）</li>
        <li>予約の前に、最新の料金をご確認ください</li>
        <li>ポイント：楽天カードで事前決済したときに増える分の目安{CAMP_COND}</li>
        <li>宿の写真：楽天トラベル</li>
      </ul>
    </div>
    </main>
    """ + footer(base) + f"""
    <div class="bar" id="bar"{'' if mn0 else ' hidden'}>
      {ev_bar_line()}
      <div class="bi">
        <div class="bw" id="b-when">{bw0}</div>
        <div class="ba"><span id="b-amt">{ba0}</span><small id="b-real">{br0}</small></div>
      </div>
      <a class="bcta" id="b-cta" href="{esc(cta0)}" target="_blank" rel="noopener sponsored">予約へ</a>
    </div>
    {tabbar(base, "")}


    <script>window.HOTEL = {json.dumps(H, ensure_ascii=False, separators=(",", ":"))};</script>
    <script src="{base}assets/hotel.js?v={v2}"></script>
    </body></html>
    """
    os.makedirs(f"{OUT}/hotels/{slug}", exist_ok=True)
    open(f"{OUT}/hotels/{slug}/index.html", "w", encoding="utf-8").write(page)
    _BUILT.add(slug)
    # お気に入りの比較ページ用（その宿の料金だけの小さなデータ）
    H["place"] = place_of(meta)
    json.dump({k: H[k] for k in ("slug", "no", "name", "area", "areaKey", "loc", "place", "avg", "cnt", "thumb", "months", "aff", "plan")},
              open(f"{OUT}/hotels/{slug}/data.json", "w"), ensure_ascii=False, separators=(",", ":"))
    built += 1
mn0 = built; kd = []; pts0 = diff0 = 0

# ------------------------------------------------------------------ /otoku/
ob = "../"
TOPU = ob
v3 = ver("top.css", "otoku.css")
_ot, _od = "旅費を下げる3つの方法｜YASUMIBI", "神日に泊まる、楽天カードで払う、2枚目を選ぶ。旅費を下げる3つの方法と、楽天カードの還元の試算。"
ohead = HEAD.format(robots="index,follow", title=_ot, desc=_od, canon="otoku/", base=ob, v1=v1, v2=v2, og=og_meta(_ot, _od, "otoku/"))
ohead = ohead.replace('<body class="app">', f'<link rel="stylesheet" href="{ob}assets/top.css?v={v3}">\n<link rel="stylesheet" href="{ob}assets/otoku.css?v={v3}">\n</head>\n<body class="app top2 otk">').replace("</head>\n<link", "<link", 1)
otabs = tabbar(ob, "otoku")
otoku = ohead + f"""
{site_header(ob, "otoku")}

<main class="gin ok">
  <nav class="crumb" aria-label="現在地"><a href="{TOPU}">ホーム</a><span aria-hidden="true">›</span><span>さらに安く</span></nav>
  <header class="ok-hd">
    <h1>旅費をさらに安くする3つの方法</h1>
    <p>同じ宿でも、泊まる日と払い方で旅費は変わります。YASUMIBIがすすめるのは、この3つの順番です。</p>
  </header>

  <ol class="ksteps">
    <li>
      <span class="sn">01</span>
      <div class="sb">
        <h2>神日に泊まる</h2>
        <p>同じ宿でも、泊まる日で料金は大きく変わります。まずは、その月でいちばん安い日を選びます。</p>
        <a class="lk" href="{TOPU}#search">神日を探す<span aria-hidden="true">→</span></a>
      </div>
    </li>
    <li id="rakuten">
      <span class="sn">02</span>
      <div class="sb">
        <h2>楽天カードで払う</h2>
        <ul class="cond">{OT_RATE}<li>はじめての方：入会と利用で合計5,000ポイントの特典</li><li>ポイントは、宿泊料金とは別に戻ってきます</li></ul>
        <section class="calc2" aria-labelledby="ch">
          <div class="c-hd"><h3 id="ch">戻ってくるポイントを計算する</h3><span class="pr">PR</span></div>
          <label class="c-in" for="cv"><span>宿泊料金（2名分・税込）</span><span class="ci"><span aria-hidden="true">¥</span><input id="cv" inputmode="numeric" value="50,000" autocomplete="off"></span></label>
          <ol class="c-rows" id="cr" aria-live="polite"></ol>
          <div class="c-total"><span>戻ってくるポイント</span><b id="ct"></b></div>
          <ul class="c-note cond"><li>楽天カードで事前決済した場合{OT_NOTE}の目安</li><li>入会特典は、初めて楽天カードを作る方が対象</li><li>3,000ポイントは期間限定・3回以上の利用などが条件（{CARD_CAMP["checked"]}時点）</li></ul>
          <a class="c-apply" href="{CARD_AFF}" target="_blank" rel="nofollow sponsored noopener">楽天カードを申し込む（年会費無料）</a>
          <p class="c-fine">申し込み・審査・特典の条件は、楽天カードの公式ページでご確認ください。</p>
          <a class="ok-more" href="{ob}rakuten-card/">実際の宿での試算と、上位カードとの違いを見る →</a>
        </section>
      </div>
    </li>
    <li>
      <span class="sn">03</span>
      <div class="sb">
        <h2>2枚目のカードを選ぶ</h2>
        <p>旅以外の支払いにも、合うカードは人によって違います。宿の予約は楽天カード、ふだんの支払いはもう1枚、という分け方がおすすめです。</p>
        <a class="lk" href="{ob}cards/">カードを見る<span aria-hidden="true">→</span></a>
      </div>
    </li>
  </ol>

  <p class="ok-note">※ポイント率は通常分の目安です。キャンペーンや利用条件で変わることがあります。最新の条件は楽天の公式ページでご確認ください。</p>
</main>
""" + footer(ob) + otabs + """
<script>
(function(){const CE=Date.parse('""" + CARD_CAMP["book_end"] + """');   // キャンペーンの期限（過ぎたら特典分を足さない）
const i=document.getElementById('cv'),r=document.getElementById('cr'),t=document.getElementById('ct');
const n=(v)=>v.toLocaleString('ja-JP');
function f(){const v=parseInt((i.value||'').replace(/[^0-9]/g,''),10)||0;const tb=Math.floor(v*10/11),b=Math.floor(tb/100),x=Math.floor(v/100)+(Date.now()<CE?Math.floor(tb/200):0);
if(!v){r.innerHTML='<li><span>金額を入れてください</span></li>';t.textContent='—';return;}
r.innerHTML='<li><span>楽天カード以外で払っても（1倍）</span><b>'+n(b)+'円分</b></li>'+
'<li class="dn"><span>楽天カードで事前決済すると増える分</span><b>+'+n(x)+'円分</b></li>'+
'<li class="dn"><span>はじめての方：入会特典</span><b>+2,000円分</b></li>'+
'<li class="dn"><span>はじめての方：3回利用の特典（期間限定）</span><b>+3,000円分</b></li>';
t.textContent=n(b+x+5000)+'円分';}
i.addEventListener('input',f);i.addEventListener('blur',()=>{const v=parseInt((i.value||'').replace(/[^0-9]/g,''),10);if(v)i.value=n(v);});f();})();
</script>
</body></html>
"""
os.makedirs(f"{OUT}/otoku", exist_ok=True)
open(f"{OUT}/otoku/index.html", "w", encoding="utf-8").write(otoku)
print("hotel + otoku built", mn0, kd, pts0, diff0)

# いま掲載していない宿（空きが少ない・基準を下回った）のページは、古い料金を出さずに「休止中」にする（お気に入りや検索から来た人のため）
from common import HOTELS_ALL, HOTELS as _HS
_on = {h["no"] for h in _HS if h["slug"] in _BUILT}   # 実際にページを作った宿だけ（料金が取れず作らなかった宿は休止中に）
_rest = 0
for _h in HOTELS_ALL:
    if _h["no"] in _on: continue
    _d = f"{OUT}/hotels/{_h['slug']}"
    os.makedirs(_d, exist_ok=True)
    _an = AREA_JA.get(_h["area"], "")
    open(f"{_d}/index.html", "w", encoding="utf-8").write(f"""<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,follow">
<title>{esc(_h['name'])}｜いまは掲載を休んでいます｜YASUMIBI</title><link rel="stylesheet" href="/assets/site.css"></head>
<body><main style="max-width:640px;margin:0 auto;padding:48px 16px;line-height:1.8">
<h1 style="font-size:20px">{esc(_h['name'])}</h1>
<p>この宿は、いま掲載を休んでいます。</p><ul><li>理由：この先の空きが少ない、または掲載の基準を下回った</li><li>空きが戻れば、また自動で載ります</li></ul>
<p><a href="/areas/{_h['area']}/">{esc(_an)}の宿を見る</a>　／　<a href="/">トップへ</a></p>
</main></body></html>""")
    if os.path.exists(f"{_d}/data.json"): os.remove(f"{_d}/data.json")
    _rest += 1
# 宿の一覧から外れた宿（hotels.json に無い）のページも、古い料金を残さず「休止中」に（2026/11/12。過去の料金が出たままになっていた）
import re as _re
_known = {_h["slug"] for _h in HOTELS_ALL}
for _sl in sorted(os.listdir(f"{OUT}/hotels")):
    _p = f"{OUT}/hotels/{_sl}/index.html"
    if _sl in _known or not os.path.isfile(_p): continue
    _old = open(_p, encoding="utf-8").read()
    if 'content="noindex' in _old[:2000]: continue
    _m = _re.search(r"<title>([^｜<]+)", _old); _nm = _m.group(1).strip() if _m else "この宿"
    open(_p, "w", encoding="utf-8").write(f"""<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,follow">
<title>{esc(_nm)}｜いまは掲載していません｜YASUMIBI</title><link rel="stylesheet" href="/assets/site.css"></head>
<body><main style="max-width:640px;margin:0 auto;padding:48px 16px;line-height:1.8">
<h1 style="font-size:20px">{esc(_nm)}</h1>
<p>この宿は、いまは掲載していません。</p>
<p><a href="/">トップへ</a>　／　<a href="/search/">宿をさがす</a></p>
</main></body></html>""")
    if os.path.exists(f"{OUT}/hotels/{_sl}/data.json"): os.remove(f"{OUT}/hotels/{_sl}/data.json")
    _rest += 1
print("休止中のページ", _rest)
