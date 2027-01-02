"""エリア×大型連休のページ（/renkyu/2027/gw/<エリア>/・/renkyu/2027/obon/<エリア>/）。2026/12/15。
「箱根のゴールデンウィーク、宿がいちばん安い日は？」に答える。連休は common.py の LONG_HOLI（GW・お盆）。
料金が出ている夜が5夜以上そろったエリアだけ作る（お盆は、8月の料金が出る3月ごろから自動でできる）。GWページ（/renkyu/2027/gw/）と同じ比べ方・色・注記。
- 日ごとの宿泊料金：そのエリアの宿ごとに、その日の料金 ÷ その宿のふだんの土曜（GWの前後の、祝日・連休にかからない土曜4回）。エリアの宿全体の中央値
- エリアの今の基準のまま（2食付き／街のエリアは朝食付き）。料金と比べられる宿が8軒未満の夜は「—」
- GWページの「GWで安く泊まれるエリア」は build_guides.py の gw_rank（同じ計算）
"""
import os, sys, statistics, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, TODAY, ASOF, AREA_JA, HOTELS, PRH, is_b, plan_l, cover_img, LONG_HOLI, AREAS_GW, GW_GROUPS

_here = os.path.dirname(os.path.abspath(__file__))
def _load(fn, stop):
    src = open(f"{_here}/{fn}", encoding="utf-8").read(); src = src[:src.index(stop)]
    g = {"__file__": f"{_here}/{fn}"}; exec(compile(src, fn, "exec"), g); return g
G = _load("build_guides.py", "\nbuild_2027(")
SP = _load("build_specials.py", "\nmade = []")
page, lab, hol, esc, pct, usual_sats, rest = G["page"], G["lab"], G["hol"], G["esc"], G["pct"], G["usual_sats"], G["rest"]
item, yen = SP["item"], SP["yen"]
import listdata as L
WD = "月火水木金土日"
D1 = dt.timedelta(days=1)
MIN = 8
H0 = LONG_HOLI[0]   # 今つくっている連休（main で切りかえる）


def nos_of(area):
    xs = GW_GROUPS[area][1] if area in GW_GROUPS else [area]
    return [h["no"] for h in HOTELS if h["area"] in xs]


def nm_of(area): return GW_GROUPS[area][0] if area in GW_GROUPS else AREA_JA.get(area, area)


def area_rows(area, h=None):
    h = h or H0; N0, N1 = h["n0"], h["n1"]
    nos = nos_of(area); sats = usual_sats(N0, N1); rows = []
    d = N0
    while d <= N1:
        rs = []; cnt = 0
        for no in nos:
            p = int(PRH.get(str(no), {}).get(d.isoformat(), 0) or 0)
            if not p: continue
            cnt += 1
            b = [int(PRH.get(str(no), {}).get(s.isoformat(), 0) or 0) for s in sats]; b = [x for x in b if x]
            if len(b) >= 2: rs.append(p / statistics.median(b))
        rows.append(dict(d=d, r=statistics.median(rs) - 1 if len(rs) >= MIN else None, cnt=cnt))
        d += D1
    return rows, sats


def nt_html(rows):
    ok = [x for x in rows if x["r"] is not None]
    lo = min(ok, key=lambda x: (x["r"], x["d"])) if ok else None
    th = td = ""
    for x in rows:
        d = x["d"]
        wk = " su" if d.weekday() == 6 or hol(d) else (" sa" if d.weekday() == 5 else "")
        if x["r"] is None: cls, v = " na", "—"
        else:
            cls = " lo" if x is lo else (" dn" if round(x["r"] * 100) < 0 else ""); v = pct(x["r"])
        th += f'<th scope="col" class="{wk.strip()}">{d.month}/{d.day}<small>{WD[d.weekday()]}{"・祝" if hol(d) else ""}</small></th>'
        td += f'<td class="{cls.strip()}">{v}</td>'
    return (f'<div class="nt-w"><table class="nt"><caption class="sr">日ごとの宿泊料金（ふだんの土曜とくらべて）</caption>'
            f'<thead><tr><th scope="row">泊まる日</th>{th}</tr></thead><tbody><tr><th scope="row">ふだんの土曜とくらべて</th>{td}</tr></tbody></table></div>')


def cover(area):
    img = L.AREA_IMG.get(GW_GROUPS[area][1][0] if area in GW_GROUPS else area)
    if not img: return ""
    return f'<figure class="cv sm">{cover_img("../../../../", img, f"{nm_of(area)}の風景", wide=True)}</figure>'


def sched(h):
    """連休の日程の1行（ハブと同じ計算）"""
    ev = next(e for e in G["events"]() if e["a"] <= h["key"] <= e["b"] or any(o[0] <= h["key"] <= o[1] for o in e["opts"]))
    lg = max((((o[1] - o[0]).days + 1), len(o[2])) for o in ev["opts"])
    base_s = f'{lab(ev["a"])}〜{lab(ev["b"])}の{ev["n"]}連休' if ev["n"] >= 2 else f'{lab(ev["a"])}が{hol(ev["a"])}'
    return base_s, lg


def group_sec(g, h):
    """まとめのページ：中のエリアごとに、いちばん安い日と、混む日（GWは5/1〜5/4）の上がり方（2026/12/17）"""
    HS = h["short"]; cs = f"{h['core'][0].month}/{h['core'][0].day}〜{h['core'][-1].month}/{h['core'][-1].day}"
    li = []
    for a in GW_GROUPS[g][1]:
        rows, _ = area_rows(a, h); ok = [x for x in rows if x["r"] is not None]
        if len(ok) < 5: continue
        lo = min(ok, key=lambda x: (x["r"], x["d"])); core = [x["r"] for x in ok if x["d"] in h["core"]]
        c = round(statistics.mean(core) * 100) if core else None
        lv = f'<b class="dn">土曜より約{-round(lo["r"] * 100)}%安い</b>' if round(lo["r"] * 100) <= -3 else "<b>ふだんの土曜と同じくらい</b>"
        cv = ("" if c is None else f'<span class="ap-d">{cs}：ふだんの土曜より約{c}%高い</span>' if c > 0 else f'<span class="ap-d">{cs}：ふだんの土曜より約{-c}%安い</span>')
        href = f"../{a}/" if os.path.isfile(f"{OUT}/renkyu/2027/{h['slug']}/{a}/index.html") else f"../../../../areas/{a}/?ym={h['ym']}"
        li.append((c if c is not None else 999, f'<li><a href="{href}"><span class="ap-n">{esc(AREA_JA.get(a, a))}</span><span class="ap-d">いちばん安い {lab(lo["d"])}泊</span>{lv}{cv}</a></li>'))
    if len(li) < 2: return ""
    li.sort(key=lambda x: x[0])
    return (f'<section class="rsec"><h2>{GW_GROUPS[g][0]}のエリアごとのくらべ</h2><p class="rlead">{cs}の混む日に、上がり方が小さい順です。'
            f'割合は、ふだんの土曜（{HS}の前後の、祝日や連休にかからない土曜）とくらべています。</p><ul class="rp-ar ap">{"".join(x[1] for x in li)}</ul></section>')


def build(area, made, h=None):
    h = h or H0; N0, N1 = h["n0"], h["n1"]; HN, HS = h["nm"], h["short"]
    nm = nm_of(area); base = "../../../../"
    rows, sats = area_rows(area, h)
    ok = [x for x in rows if x["r"] is not None]
    if len(ok) < 5: return None
    lo = min(ok, key=lambda x: (x["r"], x["d"])); hi = max(ok, key=lambda x: (x["r"], x["d"]))
    say = lambda x: (f'ふだんの土曜より<b>約{-round(x["r"] * 100)}%安い</b>' if round(x["r"] * 100) < 0 else "ふだんの土曜と同じくらい")
    bs, (lgn, lgk) = sched(h)
    sm = (f'<li>2027年の{HN}：<b>{bs}</b>（有給{lgk}日取得で最大{lgn}連休。<a href="../">{HS}の日程と有給の足し方</a>）</li>'
          f'<li>{esc(nm)}の宿がいちばん安い日：<span class="kd-y">{lab(lo["d"])}泊</span> {say(lo)}</li>')
    if hi is not lo and round(hi["r"] * 100) > 0:
        sm += f'<li>いちばん高い日：{lab(hi["d"])}泊 ふだんの土曜より約{round(hi["r"] * 100)}%高い</li>'
    mx = max(x["cnt"] for x in rows)
    few = sorted([x for x in rows if x["cnt"] and x["cnt"] < mx * 0.8 and (rest(x["d"]) or rest(x["d"] + D1))], key=lambda x: x["cnt"])[:3]
    fewn = (f'<li>{"・".join(lab(x["d"]) for x in sorted(few, key=lambda x: x["d"]))}は、料金が出ている宿が少なめです（満室が多いと見られます）</li>' if few else "")
    secs = (f'<section class="rsec"><h2>日ごとの宿泊料金（ふだんの土曜とくらべて）</h2>{nt_html(rows)}'
            f'<ul class="rlead ls"><li>黄色の枠＝いちばん安い日、うすい緑＝ふだんの土曜より安い日</li><li class="sp-only">表は横にずらすと、全部の日が見られます</li>{fewn}</ul></section>')
    # この連休で、いちばん安い夜（宿）
    rs = []
    for no in nos_of(area):
        if no not in SP["H"]: continue
        pv = [(int(PRH.get(str(no), {}).get((N0 + D1 * i).isoformat(), 0) or 0), N0 + D1 * i) for i in range((N1 - N0).days + 1)]
        pv = [x for x in pv if x[0] and x[1] > TODAY]
        if pv:
            p, d = min(pv, key=lambda x: (x[0], x[1])); rs.append((p, d, no))
    rs.sort()
    its = [item(i + 1, no, yen(p), f"いちばん安い日 {lab(d)}泊", "", d) for i, (p, d, no) in enumerate(rs[:10])]
    its = [x.replace('href="../../hotels/', f'href="{base}hotels/') for x in its]   # item は2階層（/features/x/）用。このページは4階層なので直す（2026/1/3 リンク切れ）
    if its:
        secs += (f'<section class="rsec"><h2>{esc(nm)}で、{HS}にいちばん安い日（宿）</h2><p class="rlead">{N0.month}/{N0.day}〜{N1.month}/{N1.day}に泊まる日で、宿ごとにいちばん安い日の料金です。</p>'
                 f'<ol class="rl">{"".join(its[:5])}</ol>'
                 + (f'<details class="rmore"><summary>6位から見る</summary><ol class="rl">{"".join(its[5:])}</ol></details>' if len(its) > 5 else "")
                 + (f'<p class="gd-next"><a href="{base}areas/{area}/?ym={h["ym"]}">{esc(nm)}の宿を、{int(h["ym"][5:])}月の安い日から見る →</a></p>' if area not in GW_GROUPS else "") + '</section>')
    if area in GW_GROUPS: secs = group_sec(area, h) + secs
    oth = "".join(f'<li><a href="../{a}/">{esc(nm_of(a))}<span>{HS}の日ごとの宿泊料金</span></a></li>' for a in made if a != area)
    secs += (f'<section class="rsec"><h2>ほかのエリアの{HS}</h2><ul class="rp-ar">{oth}</ul>'
             f'<p class="gd-next"><a href="../">全国の{HS}（日程・有給の足し方・安く泊まれるエリア）→</a></p></section>')
    sl = "・".join(f"{s.month}/{s.day}" for s in sats)
    fine = (f'<p class="fine">※ふだんの土曜＝{HS}の前後の、祝日や連休にかからない土曜（{sl}）。{esc(nm)}の宿ごとに、その日の料金とふだんの土曜の料金を比べ、'
            f'掲載している口コミ★4.3以上の宿（2名1室・{plan_l(GW_GROUPS[area][1][0] if area in GW_GROUPS else area)}・その日いちばん安いプラン）全体の中央値を出しています。料金は楽天トラベルの{esc(ASOF)}時点のもので、毎日更新しています。宿の写真：楽天トラベル</p>')
    body = (f'{cover(area)}<header class="ok-hd"><h1>2027年の{HN}、{esc(nm)}の宿がいちばん安い日は？</h1></header>'
            f'<div class="rp-ans"><ul>{sm}</ul></div>{secs}{fine}')
    t = f"{nm}の{HN}2027、宿がいちばん安い日は{lo['d'].month}/{lo['d'].day}｜日ごとの宿泊料金｜YASUMIBI"
    dsc = (f"2027年の{HS}（{bs}）、{nm}の口コミ★4.3以上の宿がいちばん安い日は{lab(lo['d'])}"
           + (f"で、ふだんの土曜より約{-round(lo['r'] * 100)}%安い。" if lo["r"] < 0 else "。")
           + f"{N0.month}/{N0.day}〜{N1.month}/{N1.day}の日ごとの宿泊料金を、ふだんの土曜とくらべて毎日更新しています。")
    path = f"renkyu/2027/{h['slug']}/{area}/"
    s = page(path, t, dsc, nm, body, base)
    s = s.replace('<span aria-hidden="true">›</span><span>',
                  f'<span aria-hidden="true">›</span><a href="{base}renkyu/2027/">2027年の連休</a><span aria-hidden="true">›</span><a href="../">{HN}</a><span aria-hidden="true">›</span><span>', 1)
    os.makedirs(f"{OUT}/{path}", exist_ok=True)
    open(f"{OUT}/{path}index.html", "w", encoding="utf-8").write(s)
    return dict(area=area, lo=lo["d"], r=round(lo["r"] * 100), hi=hi["d"], hr=round(hi["r"] * 100), hotels=len(rs))


if __name__ == "__main__":
    for h in LONG_HOLI:
        if TODAY > h["to"]: continue   # 終わった連休は作り直さない（ページはそのまま残る）
        made = [a for a in AREAS_GW if len([x for x in area_rows(a, h)[0] if x["r"] is not None]) >= 5]
        made += [g for g in GW_GROUPS if len([x for x in area_rows(g, h)[0] if x["r"] is not None]) >= 5]
        for a in made:
            print(h["slug"], "area", build(a, made, h))
        if not made: print(h["slug"], "area：まだ料金が出ていないので作りません")
