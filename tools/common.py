"""YASUMIBI 共通パーツ（全ページ同じヘッダー・PR表示・タブ・フッター・OG）。"""
import json, os, calendar, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # このリポジトリ
OUT = os.environ.get("YB_OUT", os.path.join(os.path.dirname(ROOT), "yasumibi-site"))  # 公開用リポジトリ（隣に置く）
SITE = "https://yasumibi.com/"
OG_IMG = SITE + "assets/img/og.png"


def logo_html(base, href=None):
    href = base if href is None else href
    return (f'<a class="brand" href="{href}" aria-label="YASUMIBI ホーム">'
            f'<img class="lg-l" src="{base}assets/img/logo.png" alt="YASUMIBI" width="714" height="120">'
            f'</a>')   # 暗い色のロゴは使っていない（ダークモードなし）。読み込まないよう外した


def site_header(base, cur=""):
    def a(key, href, label, extra=""):
        return f'<a href="{href}"{extra}{" aria-current=\"page\"" if key == cur else ""}>{label}</a>'
    nav = (a("areas", f"{base}#areas", "エリアから探す") + a("date", f"{base}#date", "日付から探す")
           + a("features", f"{base}features/", "特集") + a("fav", f"{base}favorites/", "お気に入り") + a("otoku", f"{base}otoku/", "さらに安く", ' class="ot"'))
    return f"""<header class="gh">
  <div class="gin">
    {logo_html(base)}
    <span class="gtag">安い日に、休みを合わせる。</span>
    <nav class="gnav" aria-label="メインメニュー">{nav}</nav>
  </div>
</header>
"""


def tabbar(base, cur):
    items = [("home", "ホーム", f"{base}", '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>'),
             ("area", "エリア", f"{base}#areas", '<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>'),
             ("date", "日付", f"{base}#date", '<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>'),
             ("fav", "お気に入り", f"{base}favorites/", '<path d="M12 20.5s-7.5-4.6-9.2-9.3C1.6 7.8 3.9 4.5 7.3 4.5c2 0 3.6 1.1 4.7 2.7 1.1-1.6 2.7-2.7 4.7-2.7 3.4 0 5.7 3.3 4.5 6.7-1.7 4.7-9.2 9.3-9.2 9.3z"/>'),
             ("otoku", "さらに安く", f"{base}otoku/", '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v9M9.5 9.5h4a1.8 1.8 0 0 1 0 3.6h-3a1.8 1.8 0 0 0 0 3.6h4"/>')]
    a = "".join(f'<a href="{h}"{" aria-current=\"page\"" if k == cur else ""} class="t-{k}"{" data-tab=\"date\"" if k == "date" else ""}><svg viewBox="0 0 24 24" aria-hidden="true">{p}</svg><span>{t}</span></a>' for k, t, h, p in items)
    return f'<nav class="tabbar" aria-label="メニュー">{a}</nav>'


def _asset_v(name):
    import hashlib
    try: return hashlib.md5(open(f"{OUT}/assets/{name}", "rb").read()).hexdigest()[:8]
    except Exception: return "0"


def footer(base):
    # 読みもの（特集・ランキングなど）は、宿・エリアのページからたどる道が少なかったので、全ページのフッターに入口を置く（2026/11/20）
    return f"""<div class="wrap"><footer class="site">
  <nav class="fr" aria-label="読みもの"><a href="{base}features/">特集</a><a href="{base}ranking/">ランキング</a><a href="{base}weekend/">今週末の神日</a><a href="{base}renkyu/">有給1日で連休</a><a href="{base}otoku-days/">さらに安くなる日</a><a href="{base}areas/">エリア一覧</a><a href="{base}tags/">こだわりで探す</a></nav>
  <nav aria-label="サイト情報"><a href="{base}about/">YASUMIBIについて</a><a href="{base}about/#operator">運営者情報</a><a href="{base}privacy/">プライバシーポリシー</a><a href="{base}disclosure/">広告の掲載について</a></nav>
  <div class="prnote">PR｜当サイトは広告（アフィリエイト）を利用しています。掲載している料金は調べた時点のもので、予約時の料金と異なる場合があります。</div>
  <div class="prnote">このサイトで掲載されている情報は、YASUMIBIの作成者により運営されています。価格、販売可能情報は、変更される場合があります。予約時に楽天トラベル（travel.rakuten.co.jp）に表示されている価格が、その宿泊に適用されます。</div>
  <div><a href="https://webservice.rakuten.co.jp/" target="_blank" rel="noopener">Supported by Rakuten Developers</a>　© YASUMIBI</div>
</footer></div><script src="{base}assets/ppl.js?v={_asset_v('ppl.js')}" defer></script>
"""


def og_meta(title, desc, path, img=None):
    return (f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="YASUMIBI 神日カレンダー">\n'
            f'<meta property="og:title" content="{title}">\n<meta property="og:description" content="{desc}">\n'
            f'<meta property="og:url" content="{SITE}{path}">\n<meta property="og:image" content="{img or OG_IMG}">\n'
            f'<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
            f'<meta name="twitter:card" content="summary_large_image">\n')


# ---- データ（yasumibi-data リポジトリを data/ に置く）
import datetime as _dt
DATA = f"{ROOT}/data"
JST = _dt.timezone(_dt.timedelta(hours=9))
TODAY = _dt.datetime.now(JST).date()

AREAS = json.load(open(f"{DATA}/areas.json"))            # エリアの一覧（key, name, region, 楽天のエリアコード）
AREA_JA = {a["key"]: a["name"] for a in AREAS}
# 食事の条件：基本は1泊2食付き。京都・沖縄・北海道の街など、2食付きの宿が少ないエリアは1泊朝食付きで比べる（areas.json の meal: 1）
MEAL = {a["key"]: int(a.get("meal", 2)) for a in AREAS}
B_AREA_NAMES = [a["name"] for a in AREAS if int(a.get("meal", 2)) == 1]
# 書き添える用の短い表記：地方の全エリアが朝食付きなら地方名（沖縄）、そうでなければエリア名（京都、札幌…）を「、」でつなぐ
_bl = []
for _r in dict.fromkeys(x["region"] for x in AREAS):
    _in = [x for x in AREAS if x["region"] == _r]
    _b = [x["name"] for x in _in if int(x.get("meal", 2)) == 1]
    if _b: _bl += [_r] if len(_b) == len(_in) else _b
B_AREA_LABEL = "、".join(_bl)


def is_b(area):
    """そのエリアが1泊朝食付きで比べるエリアか。"""
    return MEAL.get(area, 2) == 1


def plan_s(area):
    """短い表記：1泊2食／1泊朝食"""
    return "1泊朝食" if is_b(area) else "1泊2食"


def plan_l(area):
    """長い表記：1泊2食付き／1泊朝食付き"""
    return "1泊朝食付き" if is_b(area) else "1泊2食付き"


# 注記に使う条件の文（朝食付きのエリアがあれば、どこかを書き添える）
COND_PLAN = ("大人2名・1室・1泊2食付き" + ("（街のエリアは1泊朝食付き。くわしくは「YASUMIBIについて」）" if B_AREA_NAMES else "") + "の最安プラン")   # エリア名を40個並べると読めないので短く（2026/11/12）


def _add_months(y, m, k):
    m0 = y * 12 + (m - 1) + k
    return m0 // 12, m0 % 12 + 1


# 掲載する期間：今月から6か月分（毎月、自動で先へ進む）
_left = calendar.monthrange(TODAY.year, TODAY.month)[1] - TODAY.day + 1
_s = 0 if _left >= 14 else 1                     # 今月の残りが2週間未満なら来月から
MONTHS = [_add_months(TODAY.year, TODAY.month, _s + k) for k in range(6)]
# 最初に開く月：だいたい2〜3か月先（早めの予約を考える月）
_k = TODAY + _dt.timedelta(days=75)
DEFAULT_YM = (_k.year, _k.month) if (_k.year, _k.month) in MONTHS else MONTHS[0]
KY, KM = DEFAULT_YM
WINDOW_START = _dt.date(*MONTHS[0], 1)
_ly, _lm = _add_months(*MONTHS[-1], 1)
WINDOW_END = _dt.date(_ly, _lm, 1) - _dt.timedelta(days=1)

PRICE_DIR = os.environ.get("YB_PRICE_DIR") or f"{DATA}/prices"   # 試作で別の料金を使うとき（2026/12/17）


def price_file(area):
    return f"{PRICE_DIR}/{area}.json"


def load_prices():
    """エリアごとの料金ファイルをまとめて読む。{no(str): {date: price}}, {area: asof表示}, {area: asof日付}"""
    hotels, asof, asof_d = {}, {}, {}
    if os.path.isdir(PRICE_DIR):
        for fn in sorted(os.listdir(PRICE_DIR)):
            if not fn.endswith(".json"): continue
            d = json.load(open(f"{PRICE_DIR}/{fn}"))
            k = fn[:-5]
            hotels.update(d.get("hotels", {}))
            asof[k] = d.get("asof", ""); asof_d[k] = d.get("asof_date", "")
            FETCHED[k] = d.get("fetched", {})
    return hotels, asof, asof_d


FETCHED = {}   # {エリア: {泊まる日: 取得日時 "YYYY-MM-DDTHH:MM"（古い記録は "YYYY-MM-DD"）}}。楽天の規約に合わせ、料金のそばに取得日時を出すため
PRH, ASOF_BY_AREA, ASOF_DATE_BY_AREA = load_prices()


def fa_label(v):
    """取得日時の表示：「11/13 3:12」（時刻の記録がない古い分は「11/13」）。"""
    if not v: return ""
    y, m, d = v[:10].split("-"); t = v[11:16] if len(v) >= 16 else ""
    return f"{int(m)}/{int(d)}" + (f" {int(t[:2])}:{t[3:5]}" if t else "")


def fa_range(area, dates):
    """その日付たちの取得日時の範囲：「取得 11/10 4:01〜11/13 3:12」（同じなら1つ）。"""
    vs = sorted(v for v in (FETCHED.get(area, {}).get(k, "") for k in dates) if v)
    if not vs: return ""
    a, b = fa_label(vs[0]), fa_label(vs[-1])
    return f"取得 {a}" + (f"〜{b}" if b != a else "")


PRICE_NOTE = "about/#price-note"   # 「料金について」（楽天ウェブサービスの免責事項）
# サイト全体の「時点」は、いちばん古いエリアの取得日（正直に、古い方を出す）
_old = min((v, k) for k, v in ASOF_DATE_BY_AREA.items() if v) if any(ASOF_DATE_BY_AREA.values()) else ("", "")
ASOF = ASOF_BY_AREA.get(_old[1], "") or next(iter(ASOF_BY_AREA.values()), "")


# ハイクラス：この先半年の料金の中央値が、食事付き（2名1泊2食）9万円以上／朝食付き（2名1泊朝食）6万円以上の宿
HC_MIN = {2: 90000, 1: 60000}


def usual_price(no):
    """この先半年の料金の中央値（料金のある日が10日未満なら0）。"""
    t = TODAY.isoformat()
    v = sorted(int(p) for d, p in PRH.get(str(no), {}).items() if p and d > t)
    return v[len(v) // 2] if len(v) >= 10 else 0


def is_hc(no, area):
    u = usual_price(no)
    return bool(u) and u >= HC_MIN[MEAL.get(area, 2)]


def month_prices(no, y, m):
    src = PRH.get(str(no), {})
    return [int(src.get(f"{y}-{m:02d}-{d:02d}", 0) or 0) for d in range(1, calendar.monthrange(y, m)[1] + 1)]


def lowest_upcoming(no):
    """この先（明日から、表示している半年の終わりまで）でいちばん安い料金と、その日。無ければ None。タイトル・説明文に使う"""
    best = None
    for k, v in PRH.get(str(no), {}).items():
        try: v = int(v or 0)
        except (TypeError, ValueError): continue
        if not v: continue
        d = _dt.date.fromisoformat(k)
        if d <= TODAY or d < WINDOW_START or d > WINDOW_END: continue
        if best is None or v < best[0] or (v == best[0] and d < best[1]): best = (v, d)
    return best

WD_JA = "月火水木金土日"


# ---- 地区名（loc）
# 住所から地区名を決める決まり。エリアごとに分ける（箱根の「湯本」が、那須湯本・東山の湯本・長門湯本に当たらないように）
LOC_RULES = {
    "hakone": [("湯本", "箱根湯本温泉"), ("塔之沢", "塔之沢"), ("大平台", "大平台"), ("宮ノ下", "宮ノ下"), ("底倉", "底倉"), ("小涌谷", "小涌谷"),
               ("二ノ平", "二ノ平"), ("強羅", "強羅温泉"), ("宮城野", "宮城野"), ("仙石原", "仙石原"), ("芦之湯", "芦之湯"), ("元箱根", "芦ノ湖"),
               ("箱根町箱根", "芦ノ湖")],
    "atami": [("伊豆山", "伊豆山温泉"), ("網代", "網代温泉"), ("上多賀", "多賀"), ("下多賀", "多賀"), ("熱海", "熱海温泉")],
}
def loc_from_address(area, addr):
    """そのエリアの決まりで、住所から地区名を返す（決まりが無い・当たらないときは None＝今の地区名のまま）"""
    for k, v in LOC_RULES.get(area, []):
        if k in (addr or ""): return v
    return None

def _loc_owner():
    own = {}
    for a, rules in LOC_RULES.items():
        for _, v in rules: own.setdefault(v, set()).add(a)
    return own
_LOC_OWNER = _loc_owner()

def fix_loc(h):
    """ほかのエリア専用の地区名（例：那須の宿に「箱根湯本温泉」）が付いていたら、エリア名に戻す。直したら True"""
    own = _LOC_OWNER.get(h.get("loc"))
    if own and h.get("area") not in own:
        h["loc"] = AREA_JA.get(h.get("area"), h.get("loc")); return True
    return False

def _bare(s): return s[:-2] if len(s) > 2 and s.endswith("温泉") else s
def place(area_name, loc):
    """「エリア・地区」の表示。同じ名前が2回出るときは1回にする
    有馬＋有馬 → 有馬／熱海＋熱海温泉 → 熱海／白浜・南紀＋白浜 → 白浜（エリアが2つの名前のときは、宿のある方）"""
    loc = (loc or "").strip(); area_name = (area_name or "").strip()
    if not loc: return area_name
    if not area_name: return loc
    parts = [_bare(p) for p in area_name.split("・")]
    if _bare(loc) == _bare(area_name): return area_name
    if _bare(loc) in parts: return loc
    return f"{area_name}・{loc}"

def place_of(h):
    return place(AREA_JA.get(h.get("area"), ""), h.get("loc"))


HOTELS_ALL = json.load(open(f"{DATA}/hotels.json"))   # 宿の一覧（料金を取る対象）
for _h in HOTELS_ALL: fix_loc(_h)   # 念のため、ページを作るときにも直す（元データは fetch_info.py で正しく付ける）
# 掲載するのは「★4.3以上・口コミ50件以上」の宿だけ（毎週の評価の取り直しで下回ったら自動で外れる）
HOTELS = [h for h in HOTELS_ALL if ((h.get("avg") or 0) >= 4.3 and (h.get("cnt") or 0) >= 50) or (h.get("hc_slot") and (h.get("avg") or 0) >= 4.6 and (h.get("cnt") or 0) >= 20)]
# この先の空き日数（料金のある日）。空きの少ない人気宿も掲載は続ける（「空きが出た」こと自体に価値があるため）
def open_days(no):
    t = TODAY.isoformat()
    return sum(1 for d, p in PRH.get(str(no), {}).items() if p and d >= t)
SLUG = {h["no"]: (h["slug"], h["name"], h["full"]) for h in HOTELS}


def jan_min(p):
    """月の料金リストの最安（0は満室・プランなし）。名前は昔の名残。"""
    v = [x for x in p if x]
    return min(v) if v else 0


def load_area():
    """宿の一覧に、最初に開く月（DEFAULT_YM）の料金と最新の口コミ数・平均を付けて返す（期間内に料金が1日も無い宿は除く）。"""
    det = {}
    try:
        for ln in open(f"{DATA}/hotel_detail_20261021.tsv", encoding="utf-8"):
            if not ln.strip(): continue
            c = ln.rstrip("\n").split("\t"); det[int(c[0])] = (float(c[1] or 0), int(c[2] or 0))
    except FileNotFoundError:
        pass
    hs = []
    for h0 in HOTELS:
        h = dict(h0)
        if not any(any(month_prices(h["no"], y, m)) for y, m in MONTHS): continue
        h["p"] = month_prices(h["no"], KY, KM)
        if det.get(h["no"], (0, 0))[0]: h["avg"], h["cnt"] = det[h["no"]]
        hs.append(h)
    return {"asof": ASOF, "hotels": hs}

# 楽天カード（楽天アフィリエイト・リンクのみ／2026-10-21取得）
CARD_AFF = "https://hb.afl.rakuten.co.jp/hsc/58ad7ff1.00560306.58ad7ff2.3c792b49/?link_type=hybrid_url&ut=eyJwYWdlIjoic2hvcCIsInR5cGUiOiJoeWJyaWRfdXJsIiwiY29sIjoxLCJjYXQiOjEsImJhbiI6MTY3NDAxLCJhbXAiOmZhbHNlfQ%3D%3D"

# ---- 楽天トラベル×楽天カードのポイント（2026年10月23日に公式ページで確認）
# https://travel.rakuten.co.jp/card/campaign/ ：エントリー＆楽天カードで事前決済で合計2.5倍
#   通常1倍（税抜100円につき1pt・誰でも）＋楽天カード通常分1倍（カード利用100円につき1pt）＋特典0.5倍（税抜200円につき1pt）
#   （前の期間）予約 2026/8/31 10:00〜2026/11/30 9:59、宿泊 チェックアウト2027/1/31まで。今の期間は下の CARD_CAMP の上に書いた
# https://www.rakuten-card.co.jp/campaign/rakuten_card/corp/ ：新規入会で2,000pt＋3回利用などで3,000pt（期間限定）
# 「実質◯円」とは書かない。ポイントは宿泊料金とは別に「◯円分戻る」と書き、楽天カードを使って増える分だけを示す。
# キャンペーンが変わったら、ここを直す（hotel.js・top.js はページに埋めたこの値を使う）。
# 2026/11/30 確認：新しい期間に切り替わった（エントリー・予約 2026/11/30 10:00〜2027/2/26 9:59、旅行 2026/11/30〜2027/4/30。
#   チェックイン日とチェックアウト日の両方が期間内。国内宿泊のみ・楽パック対象外。楽天カードは2.5倍（キャンペーン分0.5倍））
#   出典：https://travel.rakuten.co.jp/card/campaign/
CARD_CAMP = {"book_end": "2027-02-26T09:59:00+09:00", "out_last": "2027-04-30", "checked": "2026年11月30日",
             "book_end_ja": "2027年2月26日9:59", "out_last_ja": "2027年4月30日"}
CARD_BONUS = 5000  # 新規入会特典（2,000＋3,000・うち3,000は期間限定）


def camp_ok(checkin):
    """その日に泊まる予約が、楽天カードの2.5倍の対象か（いま予約する場合）。"""
    now = _dt.datetime.now(JST)
    end = _dt.datetime.fromisoformat(CARD_CAMP["book_end"])
    out = checkin + _dt.timedelta(days=1)
    return now < end and out <= _dt.date.fromisoformat(CARD_CAMP["out_last"])


def camp_live():
    return _dt.datetime.now(JST) < _dt.datetime.fromisoformat(CARD_CAMP["book_end"])


def camp_html():
    """キャンペーンの期限の文（assets/bsheet.js の campHtml と同じ文）。期限を過ぎたら入会特典の文に変わる。"""
    if not camp_live():
        return f"楽天カードの入会特典：<b>最大{CARD_BONUS:,}円分</b>のポイント（条件あり）"
    e = _dt.datetime.fromisoformat(CARD_CAMP["book_end"]).astimezone(JST)
    return f"<b>{e.month}/{e.day} {e.hour}:{e.minute:02d}まで</b>の予約：楽天カードの事前決済でポイント<b>2.5倍</b>（要エントリー）"


def card_extra(v, checkin):
    """楽天カードで事前決済すると、楽天カード以外で払うより多くもらえるポイント（目安）。"""
    return v // 100 + ((v * 10 // 11) // 200 if camp_ok(checkin) else 0)


# 写真のURLに中身のハッシュを付ける（同じ名前の写真を差し替えても、ブラウザが古い写真を使い続けないように）
import hashlib as _hl
_IMGV = {}
def img_v(name):
    if name not in _IMGV:
        try: _IMGV[name] = _hl.md5(open(f"{OUT}/assets/img/{name}", "rb").read()).hexdigest()[:8]
        except Exception: _IMGV[name] = "0"
    return _IMGV[name]


def cover_img(base, img, alt="", wide=False):
    """エリアページ・特集のいちばん上の写真（いちばん大きく見える要素＝LCP）。軽い WebP（640・960px）を出し分けて、先に読み込む。2026/11/16
    wide=True：エリアページの細い写真（3:1）。3:1に切った WebP（-w640・-w960）を使う。見た目は同じ（2026/11/30）"""
    stem = img.rsplit(".", 1)[0]
    if wide and all(os.path.exists(f"{OUT}/assets/img/{stem}-w{x}.webp") for x in (640, 960)):
        ss = ", ".join(f"{base}assets/img/{stem}-w{x}.webp?v={img_v(f'{stem}-w{x}.webp')} {x}w" for x in (640, 960))
        return (f'<img src="{base}assets/img/{stem}-w960.webp?v={img_v(stem + "-w960.webp")}" srcset="{ss}" sizes="(min-width: 760px) 728px, calc(100vw - 32px)" '
                f'alt="{html.escape(alt, quote=True)}" width="960" height="320" fetchpriority="high" decoding="async">')
    w = [x for x in (640, 960) if os.path.exists(f"{OUT}/assets/img/{stem}-{x}.webp")]
    if len(w) == 2:
        ss = ", ".join(f"{base}assets/img/{stem}-{x}.webp?v={img_v(f'{stem}-{x}.webp')} {x}w" for x in w)
        return (f'<img src="{base}assets/img/{stem}-960.webp?v={img_v(stem + "-960.webp")}" srcset="{ss}" sizes="(min-width: 760px) 720px, 100vw" '
                f'alt="{html.escape(alt, quote=True)}" width="960" height="540" fetchpriority="high" decoding="async">')
    return f'<img src="{base}assets/img/{img}?v={img_v(img)}" alt="{html.escape(alt, quote=True)}" width="960" height="540" fetchpriority="high">'


def tile_img(base, img, sizes, attrs=""):
    """一覧のタイル用の写真。軽い WebP（tools/make_webp.py で作る 480px・640px）があればそれを使い、なければ元の JPG。
    sizes は画面での表示幅（ブラウザが画面に合った大きさを選ぶ）。見た目は JPG と同じ"""
    stem = img.rsplit(".", 1)[0]
    w = [x for x in (480, 640) if os.path.exists(f"{OUT}/assets/img/{stem}-{x}.webp")]
    if len(w) == 2:
        ss = ", ".join(f"{base}assets/img/{stem}-{x}.webp?v={img_v(f'{stem}-{x}.webp')} {x}w" for x in w)
        return f'<img src="{base}assets/img/{stem}-640.webp?v={img_v(stem + "-640.webp")}" srcset="{ss}" sizes="{sizes}" alt="" loading="lazy" decoding="async"{attrs}>'
    return f'<img src="{base}assets/img/{img}?v={img_v(img)}" alt="" loading="lazy"{attrs}>'


# ---- その宿だけの「安い日のまとめ」（毎日の料金から作る文。宿ページの最初に出す）
def price_summary(no):
    """この先半年の料金から、いちばん安い日・土曜と平日の差・月ごとの差を出す。料金が少なければ None。"""
    days = []
    for k, v in PRH.get(str(no), {}).items():
        try: v = int(v or 0)
        except (TypeError, ValueError): continue
        if not v: continue
        d = _dt.date.fromisoformat(k)
        if d <= TODAY or d < WINDOW_START or d > WINDOW_END: continue
        days.append((v, d))
    if len(days) < 10: return None
    low = min(days, key=lambda x: (x[0], x[1]))
    sat = [x for x in days if x[1].weekday() == 5]
    wk = [x for x in days if x[1].weekday() in (6, 0, 1, 2, 3)]   # 平日
    sat_min = min(sat, key=lambda x: (x[0], x[1])) if sat else None
    wk_min = min(wk, key=lambda x: (x[0], x[1])) if wk else None
    bym = {}
    for v, d in days: bym.setdefault((d.year, d.month), []).append(v)
    mmin = {k: min(v) for k, v in bym.items() if len(v) >= 7}   # 料金のある日が少ない月は比べない
    return dict(low=low, sat=sat_min, wk=wk_min, mmin=mmin, days=days)


def _md(d): return f"{d.month}/{d.day}({WD_JA[d.weekday()]})"


def summary_text(no, name="", unit=""):
    """宿ページの最初に出す2〜3文（HTMLではなく文字だけ）。料金が少ない宿は空。"""
    s = price_summary(no)
    if not s: return []
    v, d = s["low"]
    n = sum(1 for x in s["days"] if x[0] == v)
    u = f"（{unit}）" if unit else ""
    if n > 1:
        out = [f"{name + 'が' if name else ''}この先半年でいちばん安いのは¥{v:,}{u}。この料金の日は{_md(d)}泊など、全部で{n}日あります。"]
    else:
        out = [f"{name + 'が' if name else ''}この先半年でいちばん安いのは、{_md(d)}泊の¥{v:,}{u}です。"]
    if s["sat"] and s["wk"]:
        sv, sd = s["sat"]; wv, wd_ = s["wk"]
        if sv - wv >= 1000:
            out.append(f"土曜はいちばん安い日でも¥{sv:,}（{_md(sd)}）。平日のいちばん安い日なら、¥{sv - wv:,}安くなります。")
        else:
            out.append(f"土曜でも、いちばん安い日は¥{sv:,}（{_md(sd)}）。曜日による差が小さい宿です。")
    mm = s["mmin"]
    if len(mm) >= 3:
        lv, hv = min(mm.values()), max(mm.values())
        los = sorted(k for k in mm if mm[k] == lv); his = sorted(k for k in mm if mm[k] == hv)
        if hv >= lv * 1.05 and len(los) <= 3 and len(his) <= 2:
            j = lambda ks: "・".join(f"{k[1]}月" for k in ks)
            out.append(f"月ごとの最安値で比べると、{j(los)}がいちばん安く、{j(his)}がいちばん高くなります。")
    return out


def summary_rows(no):
    """宿ページの「◯◯の安い日」を、スマホで読みやすい表（見出し・中身）にする。中身はHTML。料金が少ない宿は空。"""
    s = price_summary(no)
    if not s: return []
    v, d = s["low"]
    n = sum(1 for x in s["days"] if x[0] == v)
    rows = [("いちばん安い", f'<b>¥{v:,}</b>　{_md(d)}泊' + (f"など{n}日" if n > 1 else ""))]
    if s["sat"] and s["wk"]:
        sv, sd = s["sat"]; wv, wd_ = s["wk"]
        if sv - wv >= 1000:
            rows.append(("土曜", f"いちばん安くても ¥{sv:,}（{_md(sd)}）"))
            rows.append(("平日なら", f'<span class="g">土曜より {sv - wv:,}円安い</span>'))
        else:
            rows.append(("土曜", f"¥{sv:,}（{_md(sd)}）。曜日の差が小さい宿"))
    mm = s["mmin"]
    if len(mm) >= 3:
        lv, hv = min(mm.values()), max(mm.values())
        los = sorted(k for k in mm if mm[k] == lv); his = sorted(k for k in mm if mm[k] == hv)
        if hv >= lv * 1.05 and len(los) <= 3 and len(his) <= 2:
            def j(ks):   # 続く月は「1〜3月」にまとめる（年をまたぐ 12月・1月 もつながりとみなす）
                ms = [k[1] for k in ks]; out = []; i = 0
                while i < len(ms):
                    k2 = i
                    while k2 + 1 < len(ms) and (ms[k2] % 12) + 1 == ms[k2 + 1]: k2 += 1
                    out.append(f"{ms[i]}〜{ms[k2]}月" if k2 - i >= 2 else "・".join(f"{m}月" for m in ms[i:k2 + 1])); i = k2 + 1
                return "・".join(out)
            rows.append(("安い月", f"{j(los)}（高いのは{j(his)}）"))
    return rows


# ---- 予約前シート用：「楽天トラベルで見る」に付ける目印（料金・神日か・朝食付きか）。assets/bsheet.js が読む
_AREA_OF = {str(h["no"]): h["area"] for h in HOTELS_ALL}
def bk_attr(no, d, n=1):
    """宿番号と泊まる日（n泊）から、シートでポイントを計算するための data 属性を作る。料金が無ければ空。"""
    src = PRH.get(str(no), {})
    try:
        ps = [int(src.get((d + _dt.timedelta(days=i)).isoformat(), 0) or 0) for i in range(n)]
    except Exception:
        return ""
    if not all(ps): return ""
    p = sum(ps)
    mv = [v for v in month_prices(no, d.year, d.month) if v]
    k = n == 1 and mv and p == min(mv)
    area = _AREA_OF.get(str(no), "")
    # 土曜の平均（同じ月・年末年始を除く）。予約前シートで「土曜より −◯円」を出すのに使う（宿ページの satAvg と同じ考え方）
    sat = ""
    if n == 1:
        sv = [v for i, v in enumerate(mv, 1) if v and _dt.date(d.year, d.month, i).weekday() == 5 and not ((d.month == 12 and i >= 29) or (d.month == 1 and i <= 3))]
        if sv: sat = round(sum(sv) / len(sv))
    return f' data-p="{p}"' + (' data-k="1"' if k else "") + (' data-b="1"' if area and is_b(area) else "") + (f' data-s="{sat}"' if sat and sat > p else "")


# ---- エリアの「安い時期」のまとめ（エリアページの最初に出す答えの文。毎日の料金から作る）
def area_facts(area, nos):
    """エリアの宿（nos）の料金から、安い月・高い月・曜日の差・連休の差・いちばん安い宿と日を出す（まとめの表と文の元）。"""
    import statistics as _st
    byh = {}
    for no in nos:
        for k, v in PRH.get(str(no), {}).items():
            try: v = int(v or 0)
            except (TypeError, ValueError): continue
            if not v: continue
            d = _dt.date.fromisoformat(k)
            if d <= TODAY or d < WINDOW_START or d > WINDOW_END: continue
            byh.setdefault(no, []).append((v, d))
    if len(byh) < 2: return {}
    nyd = lambda d: (d.month == 12 and d.day >= 29) or (d.month == 1 and d.day <= 3)
    gwd = lambda d: (d.month == 4 and d.day == 29) or (d.month == 5 and d.day <= 4)
    f = {"n": len(byh)}
    # 月ごと：宿ごとの「その月のいちばん安い日の料金」の中央値（年末年始は除く・宿が3軒以上ある月だけ）
    mon = {}
    for no, xs in byh.items():
        mm = {}
        for v, d in xs:
            if not nyd(d): mm.setdefault((d.year, d.month), []).append(v)
        for k, vs in mm.items():
            if len(vs) >= 7: mon.setdefault(k, []).append(min(vs))
    # 半年先の月は、料金を出している宿がまだ少ない（城崎の5月は25軒中11軒）。一部の宿だけで「安い月」にならないよう、
    # 料金の出ている宿が8割以上の月だけで比べる。3か月そろわないときは6割まで下げる（2026/12/1）
    _m0 = {k: v for k, v in mon.items() if len(v) >= max(2, min(3, len(byh)))}
    for _thr in (0.8, 0.6):
        mon = {k: _st.median(v) for k, v in _m0.items() if len(v) >= _thr * len(byh)}
        if len(mon) >= 3: break
    # 「月ごとの料金」の棒グラフも同じ数字を使う（まとめと食い違わないように）。(中央値, 料金の出ている宿の数, 比べに入れるか)
    f["months"] = {k: (_st.median(v), len(v), k in mon) for k, v in sorted(_m0.items())}
    if len(mon) >= 3:
        order = sorted(mon, key=lambda k: (mon[k], k))
        lo, hi = order[0], order[-1]
        lo2 = [k for k in order[1:3] if mon[k] <= mon[lo] * 1.03]
        f["lows"] = [k[1] for k in sorted([lo] + lo2[:1])]
        f["high"] = hi[1]
        f["mdiff"] = int(round((mon[hi] - mon[lo]) / 100.0)) * 100
    v, d, no = min(((v, d, no) for no, xs in byh.items() for v, d in xs if not nyd(d)), key=lambda x: (x[0], x[1]), default=(0, None, None))
    if v:
        f["best"] = dict(v=v, d=d, name=next((h["name"] for h in HOTELS_ALL if h["no"] == no), ""))
    # 曜日：宿ごとの土曜と平日の中央値の差（年末年始は除く）
    sat, wk = [], []
    for xs in byh.values():
        s_ = [v for v, d in xs if d.weekday() == 5 and not nyd(d)]; w_ = [v for v, d in xs if d.weekday() in (6, 0, 1, 2, 3) and not nyd(d)]
        if len(s_) >= 3 and len(w_) >= 5: sat.append(_st.median(s_)); wk.append(_st.median(w_))
    if len(sat) >= 2:
        f["sat"] = int(round((_st.median(sat) - _st.median(wk)) / 100.0)) * 100
    # 連休：年末年始（12/29〜1/3泊）・GW（4/29〜5/4泊）の、同じ宿の平日との差（空室がある宿が3軒以上のときだけ）
    for key, fn, lab in (("ny", nyd, "年末年始"), ("gw", gwd, "ゴールデンウィーク")):
        g, cnt = [], 0
        for xs in byh.values():
            h_ = [v for v, d in xs if fn(d)]; w_ = [v for v, d in xs if d.weekday() in (6, 0, 1, 2, 3) and not nyd(d) and not gwd(d)]
            if h_ and len(w_) >= 5: g.append(_st.median(h_) - _st.median(w_)); cnt += 1
        if cnt >= 3 and len({d for xs in byh.values() for v, d in xs if fn(d)}) >= 4:   # 連休の夜が4日以上そろっているときだけ
            f[key] = dict(lab=lab, diff=int(round(_st.median(g) / 100.0)) * 100, cnt=cnt)
    return f


def area_gap(nos):
    """日にちで変わる額（2026/11/20 戦略部屋の決定：行き先は決まっていて、日にちはまだの人に「いつがいちばん安いか」を数字で）。
    宿ごとに「土曜の料金の中央値 − その宿のいちばん安い日（神日）の料金」を出し、エリアの中央値を返す。
    比べる日：この先半年。3連休の日曜（翌日が祝日）と年末年始は除く。土曜が3回以上・料金が20日以上ある宿だけ。"""
    import statistics as _st, jp_holidays as _jh
    nyd = lambda d: (d.month == 12 and d.day >= 29) or (d.month == 1 and d.day <= 3)
    rsun = lambda d: d.weekday() == 6 and bool(_jh.name(d + _dt.timedelta(days=1)))
    ds = []
    for no in nos:
        xs = []
        for k, v in PRH.get(str(no), {}).items():
            try: v = int(v or 0)
            except (TypeError, ValueError): continue
            if not v: continue
            d = _dt.date.fromisoformat(k)
            if d <= TODAY or d < WINDOW_START or d > WINDOW_END or nyd(d) or rsun(d): continue
            xs.append((v, d))
        sat = [v for v, d in xs if d.weekday() == 5]
        if len(sat) >= 3 and len(xs) >= 20: ds.append(_st.median(sat) - min(v for v, d in xs))
    if len(ds) < 3: return None
    return dict(n=len(ds), med=int(round(_st.median(ds) / 100.0)) * 100, cnt=sum(1 for x in ds if x >= 10000))


def area_cheap_wd(nos):
    """安い曜日（2026/11/30 案A）：宿ごとに曜日別の料金の真ん中を、その宿の全体の真ん中でわった値の、エリアの真ん中で決める。
    金曜も4%以上高い → 「平日」、土曜だけ5%以上高い → 「土曜以外」、曜日の差が小さい → None。年末年始・3連休の日曜は除く。"""
    import statistics as _st, jp_holidays as _jh
    nyd = lambda d: (d.month == 12 and d.day >= 29) or (d.month == 1 and d.day <= 3)
    rel = {i: [] for i in range(7)}
    for no in nos:
        xs = []
        for k, v in PRH.get(str(no), {}).items():
            try: v = int(v or 0)
            except (TypeError, ValueError): continue
            if not v: continue
            d = _dt.date.fromisoformat(k)
            if d < TODAY or d > WINDOW_END or nyd(d) or (d.weekday() == 6 and _jh.name(d + _dt.timedelta(days=1))): continue
            xs.append((d, v))
        if len(xs) < 20: continue
        m = _st.median(v for d, v in xs)
        for i in range(7):
            w = [v for d, v in xs if d.weekday() == i]
            if len(w) >= 3: rel[i].append(_st.median(w) / m)
    r = {i: _st.median(v) for i, v in rel.items() if len(v) >= 3}
    if 4 not in r or 5 not in r: return None
    base = min(r.values())
    if r[4] >= base * 1.04 and r[5] >= base * 1.05: return "平日"
    if r[5] >= base * 1.05: return "土曜以外"
    return None


def man(v):
    """2.2万円／4,000円（1万円以上は万円で小数1けた）"""
    return f"{v / 10000:.1f}万円" if v >= 10000 else f"{int(round(v, -2)):,}円"


def area_summary(area, label, nos, unit=""):
    """エリアの宿（nos）の料金から、安い月・高い月・いちばん安い宿と日・土曜との差を出して、2〜3文にする。"""
    f = area_facts(area, nos)
    if not f: return []
    out = []
    if f.get("lows"):
        out.append(f"{label}の宿が安い時期は、{'と'.join(f'{m}月' for m in f['lows'])}です。" + (f"高い{f['high']}月と比べると、宿ごとのいちばん安い日の料金が¥{f['mdiff']:,}ほど安くなります。" if f["mdiff"] >= 1000 else ""))
    if f.get("best"):
        b = f["best"]; d = b["d"]
        out.append(f"いちばん安い日は、{b['name']}の{d.month}/{d.day}({WD_JA[d.weekday()]})泊・¥{b['v']:,}{'（' + unit + '）' if unit else ''}。")
    if f.get("sat", 0) >= 1000: out.append(f"土曜は、平日より¥{f['sat']:,}ほど高めです。")
    return out


# ---- 特集の宿カード：客室の写真と「おすすめ」3つ（2026/11/19。aumo型の宿カード）
# 楽天の説明文は書き換えずに使わない。口コミの項目別の点数・夕食の場所・設備などのデータから、こちらの言葉で作る
import re
_OSU = None
_SC_JA = ("サービス", "立地", "部屋", "設備", "風呂", "食事")   # 施設情報APIの評価の並び（service, location, room, equipment, bath, meal）


def _osu_load():
    global _OSU
    if _OSU is not None: return _OSU
    _OSU = {}
    try: ex = json.load(open(f"{DATA}/hotel_extra.json", encoding="utf-8"))
    except Exception: ex = {}
    det = {}
    try:
        for ln in open(f"{DATA}/hotel_detail_20261021.tsv", encoding="utf-8"):
            c = ln.rstrip("\n").split("\t")
            if len(c) >= 10 and c[0].isdigit(): det[int(c[0])] = c
    except Exception: pass
    for k, e in ex.items():
        if k.isdigit(): _OSU[int(k)] = {"ex": e, "det": det.get(int(k))}
    for no, c in det.items(): _OSU.setdefault(no, {"ex": {}, "det": c})
    return _OSU


import unicodedata


def parking_text(no, n=140):
    """宿ページの「駐車場」：宿が楽天トラベルに書いている駐車場の説明を、そのまま短く（2026/12/24）。無料・有料の自動判定はしない"""
    t = unicodedata.normalize("NFKC", ((_osu_load().get(int(no), {}).get("ex") or {}).get("parking") or "")).strip()   # 全角の数字・英字をそろえる
    t = re.sub(r"[ \u3000\t\r\n]+", "　", t).strip("　")
    return t if len(t) <= n else t[:n - 1] + "…"


def room_img(no):
    return (_osu_load().get(int(no), {}).get("ex") or {}).get("room_img") or ""


def osu_points(no):
    """宿の「おすすめ」を最大3つ。どれもデータから言えることだけ"""
    d = _osu_load().get(int(no)) or {}; e = d.get("ex") or {}; c = d.get("det")
    sp = c[7] if c else (e.get("special") or ""); fac = c[9] if c else ""
    pts = []
    if re.search(r"全(客)?室.{0,10}露天|露天.{0,14}全\d*(客)?室", sp): pts.append("全室に露天風呂")
    elif "露天風呂付" in sp: pts.append("露天風呂付きの客室あり")
    sc = []
    if c:
        try: sc = [(float(v), _SC_JA[i]) for i, v in enumerate(c[3].split(",")[:6]) if v]
        except Exception: sc = []
    if any(v > 0 for v, _ in sc):
        top = [x for x in sorted(sc, key=lambda x: -x[0]) if x[0] > 0][:2]   # 0点（未評価）は出さない
        pts.append("口コミで高い項目：" + "・".join(f"{n} {v:.2f}" for v, n in top))
    dn = [x for x in re.split(r"[、,]", e.get("dinner") or "") if x]
    MAP = {"部屋": "部屋食", "個室": "個室", "レストラン(バイキング)": "ビュッフェ", "広間": "広間", "料亭": "料亭", "食事処": "食事処", "レストラン": "レストラン", "ダイニングルーム": "ダイニング", "炉端処": "炉端", "茶寮": "茶寮", "食堂": "食堂"}
    dn = [MAP.get(x, x) for x in dn if x != "コンベンションホール"][:2]
    ext = [w for w, k in (("大浴場", "大浴場"), ("サウナ", "サウナ"), ("送迎", "送迎")) if k in fac][:2]
    if dn: pts.append("夕食：" + "・".join(dict.fromkeys(dn)) + (f"／{'・'.join(ext)}あり" if ext and len(pts) >= 2 else ""))
    if len(pts) < 3 and ext and not any("あり" in p and "夕食" in p for p in pts): pts.append("・".join(ext) + "あり")
    if len(pts) < 3 and c:
        try: rooms = int(c[6] or 0)
        except Exception: rooms = 0
        if 0 < rooms <= 30: pts.append(f"全{rooms}室の小さな宿")
    return pts[:3]


# ---- 楽天トラベルのキャンペーン（2026/11/20）
# トップのコーナーと宿ページの予約バーに、いま開催中のものを1つだけ出す（ブラックフライデー → スーパーSALE → 5と0のつく日の順）。
# 期間の判定は開いた人のブラウザでする（ページの作り直しを待たずに、始まったら出て、終わったら消える）。
# 日程・割引の書き方は楽天の発表どおり。「最大◯%」の形で書き、推測の数字は使わない。
CAMPAIGNS = [
    {"key": "bf", "name": "楽天トラベル ブラックフライデー", "s": "2026-11-19T10:00:00+09:00", "e": "2026-12-01T09:59:00+09:00",
     "when": "12/1(火) 9:59まで", "when_bar": "〜12/1 9:59", "url": "https://travel.rakuten.co.jp/special/blackfriday/", "pct": 30,
     "short": "クーポン最大30%オフ", "cta": "クーポンを取る（楽天トラベル）",
     "pts": ["国内の宿：クーポン併用で<b>最大30%オフ</b>", "楽天トラベルクーポン 最大10%＋宿クーポン 最大20%"],
     "src": "楽天グループ 2026/11/19 発表"},
    # 楽天トラベルのSALEは楽天市場より長く続くことが多い（2026年3・6月は20日まで、9月は10/1まで）。終わりは開始後に公式ページで確かめて when に書く
    {"key": "ss", "name": "楽天トラベル スーパーSALE", "s": "2026-12-04T20:00:00+09:00", "e": "2026-12-28T09:59:00+09:00", "pre": "2026-12-01T10:00:00+09:00",
     "when": "12/28(月) 9:59まで", "when_pre": "12/4(金) 20時から", "url": "https://travel.rakuten.co.jp/special/supersale/", "pct": None,
     "short": "SALEプラン・クーポンあり", "cta": "SALEを見る（楽天トラベル）",
     "pts": ["SALE価格のプランと、割引クーポンが出ます", "まず神日を決めて、SALEのプランと見比べる"]},
    {"key": "f0", "name": "5と0のつく日", "daily": True, "url": "https://travel.rakuten.co.jp/camp/50luxday/", "pct": 20,
     "short": "クーポン最大20%オフ", "cta": "クーポンを取る（楽天トラベル）", "when": "今日23:59まで",
     "pts": ["ホテル・温泉宿：クーポンで<b>最大20%オフ</b>", "クーポンを取ってから予約する"]},
]
CARD_PT = "楽天カードで事前決済：ポイント<b>2.5倍</b>（要エントリー・" + re.sub(r"^\d{4}年", "", CARD_CAMP["book_end_ja"]).replace("月", "/").replace("日", " ") + "まで）"


def camp_link(url):
    import urllib.parse
    return f"https://hb.afl.rakuten.co.jp/hgc/589faade.b97f81b7.589faadf.010fa421/?pc={urllib.parse.quote(url, safe='')}&m={urllib.parse.quote(url, safe='')}"


_EV_JS = ("<script>(function(){var n=Date.now(),d=new Date(n+324e5),day=d.getUTCDate(),f=day%5==0&&day<=30,hit=0;"
          "document.querySelectorAll('[data-ev-s]').forEach(function(x){if(hit&&x.getAttribute('data-ev-g')==hit)return x.remove();if(x.hasAttribute('data-ev-w')&&innerWidth<+x.getAttribute('data-ev-w'))return x.remove();if(x.hasAttribute('data-ev-mw')&&innerWidth>=+x.getAttribute('data-ev-mw'))return x.remove();"
          "var ok=x.hasAttribute('data-ev-d')?f:(n>=+x.getAttribute('data-ev-s')&&n<=+x.getAttribute('data-ev-e'));"
          "if(ok){x.hidden=false;hit=x.getAttribute('data-ev-g')}else x.remove()})})();</script>")


def _ev_attr(c, g):
    if c.get("daily"): return f' data-ev-s="0" data-ev-d data-ev-g="{g}"'
    ts = lambda s: int(_dt.datetime.fromisoformat(s).timestamp() * 1000)
    return f' data-ev-s="{ts(c.get("pre") or c["s"])}" data-ev-e="{ts(c["e"])}" data-ev-g="{g}"'


def ev_example():
    """棒グラフの例：箱根・はつはな（16108）の、神日がある月の「高い日」と「神日」"""
    b = lowest_upcoming(16108)
    if not b: return None
    v, d = b; hi = max(month_prices(16108, d.year, d.month))
    return {"name": "はつはな（箱根）", "hi": hi, "kami": v, "d": d}


def ev_corner(base):
    """トップのキャンペーンコーナー（開催中のものを1つだけ）"""
    ex = ev_example(); out = []   # GW・お盆は、PCの右の列（side_stack）にいつも出す。キャンペーンはその上に重ねる（2026/12/16）
    for c in CAMPAIGNS:
        if not c.get("daily") and _dt.datetime.fromisoformat(c["e"]) < _dt.datetime.now(JST): continue
        pre = c.get("pre")
        lv = '<span class="lv">開催中</span>'
        when = c["when"]
        if pre:   # 始まる前は「まもなく」と開始の日時
            out.append(_ev_block(c, base, ex, '<span class="lv pre">まもなく</span>', c["when_pre"], f' data-ev-s="{int(_dt.datetime.fromisoformat(pre).timestamp()*1000)}" data-ev-e="{int(_dt.datetime.fromisoformat(c["s"]).timestamp()*1000) - 1}" data-ev-g="top"'))
            out.append(_ev_block(c, base, ex, lv, when, f' data-ev-s="{int(_dt.datetime.fromisoformat(c["s"]).timestamp()*1000)}" data-ev-e="{int(_dt.datetime.fromisoformat(c["e"]).timestamp()*1000)}" data-ev-g="top"'))
        else:
            out.append(_ev_block(c, base, ex, lv, when, _ev_attr(c, "top")))
    out += _long_blocks(base)   # キャンペーンのない日（幅1440px未満）は、黒い帯にGW・お盆の特集
    return ("".join(out) + _EV_JS + _EVF_JS) if out else ""


# GW・お盆の特集の案内（2026/12/16 本人OK）：スーパーSALEが終わる 2026/12/28 10:00 から LONG_HOLI の期間ごとに、同じ帯・箱で出す。
# 押すとサイト内の特集ページへそのまま移る（窓は開かない）。出すのは幅1440px以上のPCだけ（スマホ・狭いPCは最初の画面の緑の帯があるので、黒い帯は5と0のつく日のクーポンに戻す。2026/12/16 本人OK）。クリックは GA4 の banner_click（campaign＝gw2027／obon2027、place＝side）
LONG_BANNER_FROM = "2026-12-28T10:00:00+09:00"


def _long_blocks(base):
    out = []
    for h in LONG_HOLI:
        # スマホ・幅1440px未満のPCの下の黒い帯：キャンペーンのない日にGW（お盆）の特集を出す（キャンペーンが先に勝つ。2026/12/16 本人）
        s0 = _dt.datetime.combine(h["frm"], _dt.time(0, 0), JST)
        e0 = _dt.datetime.combine(h["to"], _dt.time(23, 59, 59), JST)
        if e0 < _dt.datetime.now(JST): continue
        ts = lambda d: int(d.timestamp() * 1000)
        out.append(f'<section class="ev" hidden data-ev-s="{ts(s0)}" data-ev-e="{ts(e0)}" data-ev-g="top" data-ev-mw="1440" data-n="2027年の{h["short"]}" data-ns="{h["short"]}" '
                   f'data-s="宿・ホテル代が安い日は？" data-u="日ごとの宿泊料金・有給の足し方・毎日更新" data-lv="{h["short"]}特集" '
                   f'data-link="{base}renkyu/2027/{h["slug"]}/" data-bn="{h["slug"]}2027" data-go="{h["short"]}の特集を見る"></section>')
    return out


# PCの右の余白（幅1440px以上）：上に連休の特集、下にほかの特集4つ＋人気エリア（2026/12/16 本人OK）。写真は Wikimedia Commons（楽天の宿の写真は規約で使わない）
SIDE_FEAT = [   # (場所, 見出し, ひとこと, 写真, 出す期間（なしはいつも）)
    ("kisetsu/2027/sotsugyo/", "卒業旅行", "2〜3月、宿が安い日", "kusatsu-yubatake-night", ("2026-12-01", "2027-03-19")),
    ("kisetsu/2027/haruyasumi/", "春休み", "3/20〜4/5、宿が安い日", "kusatsu-yubatake-night", ("2027-03-20", "2027-04-05")),
    ("features/akogare/", "ハイクラスの宿", "安くなる日（全国）", "kyoto-pagoda-night", None),
    ("features/yasui-jiki/", "国内旅行が安い時期", "121エリアの安い月", "hakodate-night", None),
    ("features/doyou-heijitsu/", "土曜と平日", "宿泊料金はいくら違う？", "atami-fireworks", None),
]
SIDE_AREAS = ["hakone", "atami", "kyoto", "karuizawa", "kusatsu", "arima"]
SIDE_CREDIT = {"miyako-maehama-beach": ("Junyu-K", "CC BY-SA 4.0"), "kusatsu-yubatake-night": ("Aspere", "CC0"), "kyoto-pagoda-night": ("ttshr1970", "CC BY 3.0"),
               "hakodate-night": ("Perry Li", "CC BY-SA 2.0"), "atami-fireworks": ("Izunosuke", "CC BY 3.0")}


def side_stack(base):
    """PCの右の列（幅1440px以上）。GW・お盆の期間はいつも出す。キャンペーンの箱（SALE・5と0のつく日）があれば、その上に入る（2026/12/16 本人）"""
    h = long_now()
    if not h: return ""
    js = ("<script>(function(){var G=document.querySelector('.gws');if(!G||innerWidth<1440)return;"
          "var y0=function(){var fig=document.querySelector('figure.hph')||document.querySelector('figure');return (fig?fig.getBoundingClientRect().bottom+scrollY:0)+28};"
          "var pin=function(){var y=y0(),f=G.querySelector('.evf');var lim=G.offsetHeight>innerHeight-90;"
          "if(scrollY>y-76&&!lim){G.classList.add('fx');G.style.top=''}else if(scrollY>y-76&&lim){G.classList.add('fx');G.style.top=(76-Math.min(G.offsetHeight-(innerHeight-90),scrollY-(y-76)))+'px'}else{G.classList.remove('fx');G.style.top=y+'px'}};"
          "addEventListener('scroll',pin,{passive:true});addEventListener('resize',pin);addEventListener('load',pin);"
          "var dock=function(){var f=document.querySelector('.evf');if(f&&f.parentNode!==G){G.insertBefore(f,G.firstChild);f.classList.add('in-gws')}pin()};"
          "if(document.readyState=='loading')document.addEventListener('DOMContentLoaded',function(){setTimeout(dock,0)});else setTimeout(dock,0);pin();})();</script>")
    return _side_stack(base, h) + js


def _side_stack(base, h):
    t = TODAY.isoformat()
    bn = f'{h["slug"]}2027'
    rows = [r for r in SIDE_FEAT if (not r[4] or r[4][0] <= t <= r[4][1]) and os.path.isfile(f"{OUT}/{r[0]}index.html")][:4]
    im = lambda n: f'{base}assets/img/{n}-480.webp?v={img_v(n + "-480.webp")}'
    used = ["miyako-maehama-beach"] + [r[3] for r in rows]
    cr = "・".join(f"{SIDE_CREDIT[n][0]}（{SIDE_CREDIT[n][1]}）" for n in dict.fromkeys(used) if n in SIDE_CREDIT)
    top = (f'<a class="gws-c gws-h" href="{base}renkyu/2027/{h["slug"]}/" data-bn="{bn}" data-bn-p="side">'
           f'<span class="ph" style="background-image:url({im("miyako-maehama-beach")})"><span class="tg">{h["short"]}特集 2027</span></span>'
           f'<span class="bd"><span class="ey">{"GOLDEN WEEK" if h["slug"] == "gw" else "SUMMER HOLIDAY"}</span><b>宿・ホテル代が<br>安い日は？</b><span class="go">特集を見る<i aria-hidden="true">→</i></span></span></a>')
    li = "".join(f'<a class="gws-r" href="{base}{r[0]}" data-bn="side_{r[0].strip("/").split("/")[-1]}" data-bn-p="side_list"><span class="th" style="background-image:url({im(r[3])})"></span>'
                 f'<span><b>{r[1]}</b><small>{r[2]}</small></span></a>' for r in rows)
    ar = "".join(f'<a href="{base}areas/{k}/" data-bn="side_area_{k}" data-bn-p="side_area">{AREA_JA.get(k, k)}</a>' for k in SIDE_AREAS)
    return (f'<div class="gws">{top}<div class="gws-c gws-l"><span class="ey">FEATURES ほかの特集</span>{li}'
            f'<span class="ey ar">人気エリア</span><div class="gws-a">{ar}</div><p class="cr">写真：{cr}・Wikimedia Commons</p></div></div>')


# トップのキャンペーンは、画面に大きく出さず「小さい帯 → 押すと開く」にする（2026/11/20 決定）。
# ・最初の画面には出さない。検索（写真）の下まで進んだら出す
# ・スマホ／幅1440px未満のPC：下に小さい帯。×で閉じても右下に小さいボタンが残る（押せばまた開ける）
# ・幅1440px以上のPC：右の白いところに縦長の告知（クーポンを取る／神日と重ねると）
# ・中身（今のコーナー）は <dialog> で開く。スマホは下から、PCは真ん中
_EVF_JS = r"""<script>(function(){function go(){
var sec=document.querySelector('section.ev:not([hidden])');if(!sec||!window.HTMLDialogElement)return;
var A=function(k){return sec.getAttribute(k)||''};
var pre=A('data-pre')=='1',n=A('data-n'),s=A('data-s'),u=A('data-u'),L=A('data-link'),bn=A('data-bn');
var G=sec.querySelector('.gws');if(G){document.body.appendChild(G);sec.remove();var fig=document.querySelector('figure');
var y0=function(){return (fig?fig.getBoundingClientRect().bottom+scrollY:0)+28};
var pin=function(){var y=y0();if(scrollY>y-76){G.classList.add('fx');G.style.top=''}else{G.classList.remove('fx');G.style.top=y+'px'}};
addEventListener('scroll',pin,{passive:true});addEventListener('resize',pin);pin();return;}
if(L){var f=document.createElement('div');f.className='evf';f.hidden=true;
f.innerHTML='<a class="evf-o"><span class="lv gw"></span><span class="t"><b></b> <em></em></span><span class="u"></span><span class="op">見る</span></a><a class="evf-c"></a><button type="button" class="evf-x" aria-label="小さくする">×</button>';
f.querySelector('.lv').textContent=A('data-lv');var b=f.querySelector('b');b.textContent=innerWidth<900?A('data-ns'):n;f.querySelector('em').textContent=s;f.querySelector('.u').textContent=u;
var c=f.querySelector('.evf-c');c.textContent=A('data-go');[f.querySelector('.evf-o'),c].forEach(function(a){a.href=L;a.setAttribute('data-bn',bn);a.setAttribute('data-bn-p','bar')});
var m=document.createElement('a');m.className='evf-m';m.hidden=true;m.href=L;m.setAttribute('data-bn',bn);m.setAttribute('data-bn-p','bar');m.textContent=A('data-lv');
document.body.appendChild(f);document.body.appendChild(m);sec.remove();
var K='yb_evf_'+bn,mini=false;try{mini=sessionStorage.getItem(K)=='1'}catch(e){}
var past=false;function draw(){f.hidden=!past||mini;m.hidden=!past||!mini;}
f.querySelector('.evf-x').addEventListener('click',function(){mini=true;try{sessionStorage.setItem(K,'1')}catch(e){}draw();});
var tk=0;function chk(){tk=0;var p=scrollY>innerHeight*.8;if(p!=past){past=p;draw()}}addEventListener('scroll',function(){if(!tk)tk=requestAnimationFrame(chk)},{passive:true});chk();return;}
var cp=sec.querySelector('.go a.p');
var dlg=document.createElement('dialog');dlg.className='evd';dlg.setAttribute('aria-label',n);
dlg.innerHTML='<button type="button" class="evd-x" aria-label="閉じる">×</button>';dlg.appendChild(sec);document.body.appendChild(dlg);
var f=document.createElement('div');f.className='evf';f.hidden=true;
f.innerHTML='<button type="button" class="evf-o"><span class="lv'+(pre?' pre':'')+'">'+(pre?'まもなく':'開催中')+'</span><span class="t"><b></b> <em></em></span><span class="u"></span><span class="op">見る</span></button>'
 +(cp?'<a class="evf-c" target="_blank" rel="noopener sponsored"></a>':'')+'<button type="button" class="evf-k">神日と重ねると、いくら？</button><button type="button" class="evf-x" aria-label="小さくする">×</button>';
f.querySelector('b').textContent=n;f.querySelector('em').textContent=s;f.querySelector('.u').textContent=u;
if(cp){var c=f.querySelector('.evf-c');c.href=cp.href;c.textContent=cp.textContent.replace('（楽天トラベル）','');c.setAttribute('data-ev',cp.getAttribute('data-ev')||'');}
if(!sec.querySelector('.evx'))f.querySelector('.evf-k').remove();
var m=document.createElement('button');m.type='button';m.className='evf-m';m.hidden=true;m.textContent=(pre?'まもなく ':'')+n.replace('楽天トラベル','').trim().slice(0,10);
document.body.appendChild(f);document.body.appendChild(m);
var K='yb_evf_'+(cp&&cp.getAttribute('data-ev')||'x'),mini=false;try{mini=sessionStorage.getItem(K)=='1'}catch(e){}
var past=false;function draw(){f.hidden=!past||mini;m.hidden=!past||!mini;}
function open(){dlg.showModal();var x=sec.querySelector('.evx');if(x&&this&&this.classList&&this.classList.contains('evf-k'))x.open=true;}
f.querySelector('.evf-o').addEventListener('click',open);var k=f.querySelector('.evf-k');if(k)k.addEventListener('click',open);m.addEventListener('click',open);
f.querySelector('.evf-x').addEventListener('click',function(){mini=true;try{sessionStorage.setItem(K,'1')}catch(e){}draw();});
dlg.querySelector('.evd-x').addEventListener('click',function(){dlg.close()});
dlg.addEventListener('click',function(e){if(e.target===dlg)dlg.close();var a=e.target.closest&&e.target.closest('a[href*="#search"]');if(a)dlg.close();});
var tk=0;function chk(){tk=0;var p=scrollY>innerHeight*.8;if(p!=past){past=p;draw()}}addEventListener('scroll',function(){if(!tk)tk=requestAnimationFrame(chk)},{passive:true});chk();
}if(document.readyState=='loading')document.addEventListener('DOMContentLoaded',go);else go();})();</script>"""


def _yen(v): return f"¥{v:,}"


def _ev_block(c, base, ex, lv, when, attr):
    card = [CARD_PT] if _dt.datetime.now(JST) < _dt.datetime.fromisoformat(CARD_CAMP["book_end"]) else []
    pts = "".join(f"<li>{p}</li>" for p in c["pts"] + card)
    grf = ""
    if ex and c.get("pct"):
        cut = int(ex["kami"] * (100 - c["pct"]) / 100)
        w = lambda v: f"{max(8, round(v / ex['hi'] * 100, 1))}%"
        grf = (f'<details class="evx"><summary><span>神日と重ねると、いくらになる？</span><small>例：{ex["name"]}</small></summary>'
               f'<div class="ex"><small>{ex["name"]}・2名1泊・税込</small>'
               f'<div class="evb"><span>高い日</span><i style="width:100%"><span>{_yen(ex["hi"])}</span></i></div>'
               f'<div class="evb k"><span>神日 {ex["d"].month}/{ex["d"].day}</span><i style="width:{w(ex["kami"])}"><span>{_yen(ex["kami"])}</span></i></div>'
               f'<div class="evb c"><span>最大{c["pct"]}%オフなら</span><i style="width:{w(cut)}"><span>{_yen(cut)}</span></i></div>'
               f'<p class="nt">クーポンの割引率は宿によって違います。「最大{c["pct"]}%オフなら」は、上限まで使えた場合の計算です。</p></div></details>')
    w_ = f'<span class="ct">{when}</span>' if when else ""
    _n = c["name"].replace("楽天トラベル ", "")
    _s = f'最大{c["pct"]}%オフ' if c.get("pct") else c["short"]
    _u = when.replace("(", "（").replace(")", "）") if when else ""
    return (f'<section class="ev" aria-label="開催中のキャンペーン" hidden{attr} data-n="{_n}" data-s="{_s}" data-u="{when}" data-pre="{1 if "pre" in lv else 0}"><div class="in">'
            f'<div class="hd">{lv}<b>{c["name"]}</b>{w_}</div><div class="bd"><ul>{pts}</ul>{grf}'
            f'<div class="go"><a class="p" href="{camp_link(c["url"])}" target="_blank" rel="noopener sponsored" data-ev="{c["key"]}">{c["cta"]}</a>'
            f'<a class="s" href="{base}#search">神日を探す</a></div></div></div></section>')


def ev_bar_line():
    """宿ページの予約バーの上に出す1行（開催中のものを1つだけ）"""
    out = []
    for c in CAMPAIGNS:
        if not c.get("daily") and _dt.datetime.fromisoformat(c["e"]) < _dt.datetime.now(JST): continue
        if c.get("pre"):
            attr = f' data-ev-s="{int(_dt.datetime.fromisoformat(c["s"]).timestamp()*1000)}" data-ev-e="{int(_dt.datetime.fromisoformat(c["e"]).timestamp()*1000)}" data-ev-g="bar"'
        else: attr = _ev_attr(c, "bar")
        when = f"・{c.get('when_bar') or c['when']}" if c.get("when") else ""
        out.append(f'<a class="bev" hidden{attr} href="{camp_link(c["url"])}" target="_blank" rel="noopener sponsored" data-ev="{c["key"]}">'
                   f'<span class="t"><b>{c["name"].replace("楽天トラベル ", "")}</b>{c["short"]}{when}</span><span aria-hidden="true">›</span></a>')
    return ("".join(out) + _EV_JS) if out else ""


# ---- 連休ごとのページ（/renkyu/2027/<slug>/）の入口：いちばん近い連休を1本だけ出す（2026/12/15）
#      (slug, 呼び名, 表示する期間のはじめ, おわり)。おわりの日を過ぎたら、次の連休に切りかわる
RENKYU_NEAR = [("nenmatsu-2026", "年末年始", _dt.date(2026, 12, 26), _dt.date(2027, 1, 4)),
               ("seijin", "成人の日の3連休", _dt.date(2027, 1, 9), _dt.date(2027, 1, 11)),
               ("kenkoku", "建国記念の日", _dt.date(2027, 2, 11), _dt.date(2027, 2, 11)),
               ("tenno", "天皇誕生日", _dt.date(2027, 2, 23), _dt.date(2027, 2, 23)),
               ("shunbun", "春分の日の3連休", _dt.date(2027, 3, 20), _dt.date(2027, 3, 22)),
               ("gw", "ゴールデンウィーク", _dt.date(2027, 4, 29), _dt.date(2027, 5, 9)),
               ("umi", "海の日の3連休", _dt.date(2027, 7, 17), _dt.date(2027, 7, 19)),
               ("obon", "山の日・お盆", _dt.date(2027, 8, 11), _dt.date(2027, 8, 16)),
               ("sw", "シルバーウィーク", _dt.date(2027, 9, 18), _dt.date(2027, 9, 26)),
               ("sports", "スポーツの日の3連休", _dt.date(2027, 10, 9), _dt.date(2027, 10, 11)),
               ("bunka", "文化の日", _dt.date(2027, 11, 3), _dt.date(2027, 11, 3)),
               ("kinro", "勤労感謝の日", _dt.date(2027, 11, 23), _dt.date(2027, 11, 23)),
               ("nenmatsu", "年末年始", _dt.date(2027, 12, 29), _dt.date(2028, 1, 3))]


# 大型連休（GW・お盆）のページ（2026/12/15）。エリア×連休のページ（/renkyu/2027/<slug>/<エリア>/）は、料金が出たら自動でできる（tools/build_gw_area.py）
# frm〜to の間は、トップの1枚目・エリアページの入口・宿ページのまとめの行が、この連休になる（宿は3か月以上前から選ぶ。年末年始の宿探しはもう終わっている。本人）
AREAS_GW = ["hakone", "atami", "ito", "kusatsu", "karuizawa", "kyoto", "osaka", "kobe", "tokyo", "arima",
            "kinosaki", "shirahama", "iseshima", "gero", "takayama", "kanazawa", "yufuin", "beppu", "sapporo", "onna"]
# いくつかのエリアをまとめた連休のページ（2026/12/17 本人「GWの沖縄を計画している人は多い」）。/renkyu/2027/<slug>/<キー>/
# 入っているエリアは、自分のページが無ければ、このまとめのページへ案内する
GW_GROUPS = {"okinawa": ("沖縄", ["onna", "naha", "chatan", "miyako", "ishigaki", "nanbu"])}
GW_GROUP_OF = {a: k for k, (_, xs) in GW_GROUPS.items() for a in xs}
LONG_HOLI = [
    dict(slug="gw", nm="ゴールデンウィーク", short="GW", frm=_dt.date(2026, 12, 15), to=_dt.date(2027, 5, 9),
         n0=_dt.date(2027, 4, 29), n1=_dt.date(2027, 5, 8), key=_dt.date(2027, 5, 3), ym="2027-05",
         core=[_dt.date(2027, 5, d) for d in (1, 2, 3, 4)]),
    dict(slug="obon", nm="お盆休み", short="お盆", frm=_dt.date(2027, 5, 10), to=_dt.date(2027, 8, 16),
         n0=_dt.date(2027, 8, 7), n1=_dt.date(2027, 8, 16), key=_dt.date(2027, 8, 11), ym="2027-08",
         core=[_dt.date(2027, 8, d) for d in (12, 13, 14, 15)]),
]
GW_FROM, GW_TO = LONG_HOLI[0]["frm"], LONG_HOLI[0]["to"]


def long_now(today=None):
    t = today or TODAY
    return next((h for h in LONG_HOLI if h["frm"] <= t <= h["to"]), None)


def gw_link(area=None):
    """いま入口に出す大型連休のページ（エリア×連休のページがあればそのエリア）：dict(url, nm, short, n0, n1, slug)。無ければ None"""
    h = long_now()
    if not h or not os.path.isfile(f"{OUT}/renkyu/2027/{h['slug']}/index.html"): return None
    d = dict(short=h["short"], n0=h["n0"], n1=h["n1"], slug=h["slug"])
    if area in AREAS_GW and os.path.isfile(f"{OUT}/renkyu/2027/{h['slug']}/{area}/index.html"):
        return dict(d, url=f"renkyu/2027/{h['slug']}/{area}/", nm=f"{AREA_JA.get(area, area)}の{h['nm']}", area=True)
    g = GW_GROUP_OF.get(area)
    if g and os.path.isfile(f"{OUT}/renkyu/2027/{h['slug']}/{g}/index.html"):
        return dict(d, url=f"renkyu/2027/{h['slug']}/{g}/", nm=f"{GW_GROUPS[g][0]}の{h['nm']}", area=True)
    return dict(d, url=f"renkyu/2027/{h['slug']}/", nm=h["nm"], area=False)


def renkyu_near(out, today=None):
    """いちばん近い（まだ終わっていない）連休のページ。ページがないときは None。
    返り値：dict(slug, nm, label「年末年始（12/26〜1/4）」, url「renkyu/2027/<slug>/」)"""
    t = today or TODAY
    h = long_now(t)
    if h and os.path.isfile(f"{out}/renkyu/2027/{h['slug']}/index.html"):
        return dict(slug=h["slug"], nm=h["nm"], label=f"{h['nm']}（{h['n0'].month}/{h['n0'].day}〜{h['n1'].month}/{h['n1'].day + 1}）", url=f"renkyu/2027/{h['slug']}/")
    for s, nm, a, b in RENKYU_NEAR:
        if b >= t and os.path.isfile(f"{out}/renkyu/2027/{s}/index.html"):
            rg = f"{a.month}/{a.day}" + (f"〜{b.month}/{b.day}" if b != a else "")
            return dict(slug=s, nm=nm, label=f"{nm}（{rg}）", url=f"renkyu/2027/{s}/")
    return None


def takai_list(exclude=None):
    """「高い日・安い日」のページがある街（北から南へ）：[dict(area, nm, region, a, b, r, kind)]。2026/12/15 リンク元を足す用
    毎日の high_days.json（公開の最初に作る）から決めるので、build_takai.py の作るページと同じになる"""
    import find_high_days as _F
    ro = ["北海道", "東北", "首都圏", "北関東", "関東・伊豆", "甲信越・北陸", "甲信", "北陸", "東海", "関西", "中国・四国", "中国", "四国", "九州", "沖縄"]   # 北から南へ
    rg = {a["key"]: a.get("region", "") for a in AREAS}
    pos = {a["key"]: i for i, a in enumerate(AREAS)}
    out = [dict(area=k, nm=AREA_JA.get(k, k), region=rg.get(k, ""), **v) for k, v in _F.pages().items() if k != exclude]
    out.sort(key=lambda x: (ro.index(x["region"]) if x["region"] in ro else 99, pos.get(x["area"], 999)))
    return out


def takai_cards(base, exclude=None, near=None):
    """高い日・安い日のページへのリンク（.rp-ar の並び）。near＝この地方の街を先に"""
    xs = takai_list(exclude)
    if near: xs = [x for x in xs if x["region"] == near] + [x for x in xs if x["region"] != near]
    def rng(x):
        a, b = x["a"], x["b"]
        return f"{a.month}/{a.day}" + (f"〜{b.month}/{b.day}" if b != a else "")
    li = lambda ys: "".join(f'<li><a href="{base}takai-hi/{x["area"]}/">{x["nm"]}<span>{x["kind"]} {rng(x)}・約{x["r"]:.1f}倍</span></a></li>' for ys_ in [ys] for x in ys_)
    if not xs: return ""
    return (f'<ul class="rp-ar">{li(xs[:6])}</ul>'   # 6つだけ見せて、残りはたたむ（盛りすぎない）
            + (f'<details class="rmore"><summary>ほかの{len(xs) - 6}の街を見る</summary><ul class="rp-ar">{li(xs[6:])}</ul></details>' if len(xs) > 6 else ""))
