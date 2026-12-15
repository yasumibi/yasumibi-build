"""街のエリアの「◯◯のホテルが高い日・安い日 2027」（/takai-hi/<エリア>/）。2026/12/15 試し。
まだ公開しない：noindex・リンクなし・サイトマップに入れない・publish.yml にも入れていない。
高い日の決め方は find_high_days.py（前後3週の同じ曜日の1.35倍以上。前後がそろわない夜は案A）。
"""
import os, sys, statistics, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import find_high_days as F
from common import OUT, TODAY, ASOF, AREA_JA, HOTELS, PRH, is_b

_here = os.path.dirname(os.path.abspath(__file__))
def _load(fn, stop):
    src = open(f"{_here}/{fn}", encoding="utf-8").read(); src = src[:src.index(stop)]
    g = {"__file__": f"{_here}/{fn}"}; exec(compile(src, fn, "exec"), g); return g
G = _load("build_guides.py", "\nbuild_2027(")      # page()・lab()・hol()（連休ページと同じ見た目）
SP = _load("build_specials.py", "\nmade = []")      # item()（宿の一覧。朝食付きのエリアの宿も入る）
page, lab, hol, esc = G["page"], G["lab"], G["hol"], G["esc"]
item, yen = SP["item"], SP["yen"]
WD = "月火水木金土日"
D1 = dt.timedelta(days=1)

# ページを作るのは街のエリアだけ（2026/12/15 本人OK）。リゾート・観光地は季節で上がるのでエリアページの「安い時期」で答える
NOT_CITY = {"onna", "chatan", "miyako", "ishigaki", "imabari", "kurashiki", "kamakura", "izumo", "maihama"}
MIN_JUDGED = 100      # 判定できた夜がこれより少ないエリアは作らない（料金が出ている宿が少ない）


def pct(r):
    v = round((r - 1) * 100)
    return "±0%" if v == 0 else (f"+{v}%" if v > 0 else f"−{-v}%")


def table(js, a, b):
    th = td = ""; d = a
    while d <= b:
        wk = " su" if d.weekday() == 6 or hol(d) else (" sa" if d.weekday() == 5 else "")
        if d in js:
            r = js[d][0]; cls = " up" if r >= F.HIGH else (" dn" if r < 0.95 else ""); v = pct(r)
        else:
            cls, v = " na", "—"
        th += f'<th scope="col" class="{wk.strip()}">{d.month}/{d.day}<small>{WD[d.weekday()]}{"・祝" if hol(d) else ""}</small></th>'
        td += f'<td class="{cls.strip()}">{v}</td>'
        d += D1
    return (f'<div class="nt-w"><table class="nt"><caption class="sr">夜ごとの宿代（ふだんの同じ曜日とくらべて）</caption>'
            f'<thead><tr><th scope="row">泊まる夜</th>{th}</tr></thead><tbody><tr><th scope="row">ふだんの同じ曜日とくらべて</th>{td}</tr></tbody></table></div>')


def build(area):
    nm = AREA_JA.get(area, area)
    js = {d: (r, n, k, kind) for d, r, n, k, kind in F.judge(area)}
    hi = [d for d, (r, n, k, kind) in sorted(js.items()) if r >= F.HIGH and kind == "ふだん"]
    if len(js) < MIN_JUDGED or not hi: return None
    meds = F.night_meds(area)
    st = []                                         # 続く高い日を1つのかたまりに
    for d in hi:
        if st and (d - st[-1][-1]).days <= 1: st[-1].append(d)
        else: st.append([d])
    st.sort(key=lambda s: -max(js[d][0] for d in s))
    rg = lambda s: lab(s[0]) + ("〜" + lab(s[-1]) if s[-1] != s[0] else "")
    sm = ""
    for s in st[:3]:
        r = max(js[d][0] for d in s)
        sm += f'<li>高い日：<b>{rg(s)}</b>（ふだんの同じ曜日の約{r:.1f}倍）。外すと<b>約{round((1 - 1 / r) * 100)}%安い</b></li>'
    ok = [d for d, (r, n, k, kind) in js.items() if kind == "ふだん" and r < F.HIGH and d > TODAY + dt.timedelta(days=14)]
    lo = min(ok, key=lambda d: (meds[d][0], d)) if ok else None
    if lo: sm += f'<li>宿がいちばん安い夜：<span class="kd-y">{lab(lo)}</span>（{esc(nm)}の宿の真ん中の料金 ¥{int(meds[lo][0]):,}）</li>'
    secs = ""
    for s in st[:2]:
        secs += (f'<section class="rsec"><h2>{rg(s)}の前後の、夜ごとの宿代</h2>{table(js, s[0] - 3 * D1, s[-1] + 3 * D1)}'
                 f'<ul class="rlead ls"><li>赤＝ふだんの同じ曜日の1.35倍以上の夜、うすい緑＝ふだんより安い夜</li><li class="sp-only">表は横にずらすと、全部の夜が見られます</li></ul></section>')
    li = "".join(f'<li><span>{lab(d)}</span><b>約{js[d][0]:.1f}倍</b></li>' for d in hi)
    secs += f'<section class="rsec"><h2>{esc(nm)}のホテルが高い日（{TODAY.month}月〜5月）</h2><ul class="eh-l">{li}</ul></section>'
    # 高い日を外した、安い夜の宿（宿ごとに、高い日・祝日連休をのぞいた夜でいちばん安い夜）
    safe = set(ok)
    rows = []
    for h in HOTELS:
        if h["area"] != area or h["no"] not in SP["H"]: continue
        pv = [(int(PRH.get(str(h["no"]), {}).get(d.isoformat(), 0) or 0), d) for d in safe]
        pv = [x for x in pv if x[0]]
        if pv:
            p, d = min(pv, key=lambda x: (x[0], x[1])); rows.append((p, d, h["no"]))
    rows.sort()
    its = [item(i + 1, no, yen(p), f"いちばん安い夜 {lab(d)}", "", d) for i, (p, d, no) in enumerate(rows[:10])]
    if its:
        secs += (f'<section class="rsec"><h2>高い日を外した、安い夜の宿</h2><p class="rlead">高い日と祝日・連休をのぞいた夜で、宿ごとにいちばん安い夜。</p>'
                 f'<ol class="rl">{"".join(its[:5])}</ol>'
                 + (f'<details class="rmore"><summary>6位から見る</summary><ol class="rl">{"".join(its[5:])}</ol></details>' if len(its) > 5 else "")
                 + f'<p class="gd-next"><a href="../../areas/{area}/">{esc(nm)}の宿を、安い日から見る →</a></p></section>')
    plan = "1泊朝食付き" if is_b(area) else "1泊2食付き"
    fine = (f'<p class="fine">※高い日＝その夜の{esc(nm)}の宿代（料金が出ている宿の真ん中の値）が、前後3週の同じ曜日（祝日・連休をのぞく）の1.35倍以上の夜。'
            f'掲載している口コミ★4.3以上の宿の、2名1室・{plan}の、その日いちばん安いプラン（楽天トラベル・税込）。料金は{esc(ASOF)}時点で、毎日計算しなおしています。宿の写真：楽天トラベル</p>')
    body = f'<header class="ok-hd"><h1>{esc(nm)}のホテルが高い日・安い日 2027</h1></header><div class="rp-ans"><ul>{sm}</ul></div>{secs}{fine}'
    top = st[0]; r0 = max(js[d][0] for d in top)
    t = f"{nm}のホテルが高い日・安い日 2027｜{top[0].month}/{top[0].day}{'〜' + str(top[-1].month) + '/' + str(top[-1].day) if top[-1] != top[0] else ''}は約{r0:.1f}倍｜YASUMIBI"
    d_ = f"{nm}のホテルの宿代が、ふだんの同じ曜日より高くなる日と、安い日。口コミ★4.3以上の宿の楽天トラベルの料金から、毎日計算しています。"
    path = f"takai-hi/{area}/"
    s = page(path, t, d_, "高い日・安い日", body, "../../")
    s = s.replace('<meta name="robots" content="index,follow">', '<meta name="robots" content="noindex,nofollow">')   # まだ公開しない
    s = s.replace('<span aria-hidden="true">›</span><span>高い日・安い日</span>', f'<span aria-hidden="true">›</span><a href="../../areas/{area}/">{esc(nm)}</a><span aria-hidden="true">›</span><span>高い日・安い日</span>', 1)
    os.makedirs(f"{OUT}/{path}", exist_ok=True)
    open(f"{OUT}/{path}index.html", "w", encoding="utf-8").write(s)
    return dict(area=area, nm=nm, judged=len(js), high=len(hi), top=(top[0], top[-1], r0), hotels=len(rows))


if __name__ == "__main__":
    made = []; skipped = []
    for a in F.city_areas():
        if a in NOT_CITY: continue
        r = build(a)
        (made if r else skipped).append(r or a)
    for r in made: print("takai", r["nm"], r["judged"], r["high"], r["top"][0], r["top"][1], round(r["top"][2], 2), "hotels", r["hotels"])
    print("skipped", skipped)
