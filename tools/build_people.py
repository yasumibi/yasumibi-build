"""人数の切りかえ（2名／1名／家族）を作る（2026/12/17）。build_rank.py・build_hotel.py のあとに動かす。

- エリアページ：人数ごとのページを areas/<エリア>/{hitori,kazoku3,kazoku4}/ に作る（noindex。サイトマップに入れない）
  料金は yasumibi-data/people/<one|f1|f2>/<エリア>.json（この先60日）。作り方は build_rank.py をそのまま使い、料金だけ入れかえる
- 宿ページ：別のページは作らない（ファイルが増えすぎるため）。ppl/<one|f1|f2>/<エリア>.json を置き、hotel.js がページの中で切りかえる
- エリアページ・宿ページの上に「誰と行く」の切りかえ（ライトグリーンの帯）を付ける
"""
import os, sys, re, json, shutil, subprocess, tempfile, datetime, calendar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, DATA, PRICE_DIR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDIR = os.environ.get("YB_PEOPLE_DIR") or f"{DATA}/people"
CK = {"one": ("hitori", "1名", "1-0"), "f1": ("kazoku3", "3人家族", "2-1"), "f2": ("kazoku4", "4人家族", "2-2")}
SHORT = {"one": "1名", "f1": "大人2＋小学生1", "f2": "大人2＋小学生2"}
LONG = {"one": "大人1名", "f1": "大人2名＋小学生1名", "f2": "大人2名＋小学生2名"}
JST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(JST).date()
MARK = "<!--pplbar-->"
OTH = '<button type="button" class="ppl-oth" aria-expanded="false" aria-controls="ppl-o">その他 ▾</button>'   # 当てはまらない人数（ppl.js が選ぶ欄を出す）


def load(ck, area):
    f = f"{PDIR}/{ck}/{area}.json"
    if not os.path.isfile(f): return None
    d = json.load(open(f))
    keep = TODAY.isoformat()
    d["hotels"] = {no: {k: v for k, v in ps.items() if k >= keep} for no, ps in d.get("hotels", {}).items()}
    d["hotels"] = {no: ps for no, ps in d["hotels"].items() if ps}
    d["fetched"] = {k: v for k, v in d.get("fetched", {}).items() if k >= keep}
    return d


def end_of(d):
    ks = sorted(d["fetched"]) or sorted({k for ps in d["hotels"].values() for k in ps})
    return ks[-1] if ks else ""


def md(iso):
    return f"{int(iso[5:7])}/{int(iso[8:10])}"


def bar_links(area, cur, base_two):
    """エリアページの帯。base_two＝2名のページへの相対パス"""
    tabs = [("two", "2名", base_two)] + [(ck, lab, base_two + slug + "/") for ck, (slug, lab, _) in CK.items()]
    a = "".join(f'<a href="{h}" data-bn="ppl_{ck}" data-bn-p="ppl"{" class=on aria-current=page" if ck == cur else ""}>{lab}</a>' for ck, lab, h in tabs)
    return a + OTH


def bar(inner, note):
    return (f'{MARK}<nav class="pplbar" aria-label="誰と行くかで料金を切りかえる"><b>誰と行く：</b>{inner}'
            + (f'<small>{note}</small>' if note else '<small hidden></small>') + '</nav>')


def put_bar(html, b):
    html = re.sub(re.escape(MARK) + r'<nav class="pplbar".*?</nav>', "", html, flags=re.S)
    return re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + b, html, count=1)


def build_variant(ck, areas):
    tmp = tempfile.mkdtemp(prefix=f"ppl_{ck}_")
    pd = f"{tmp}/prices"; shutil.copytree(PRICE_DIR, pd)
    for a, d in areas.items():
        f = f"{pd}/{a}.json"
        if not os.path.isfile(f): continue
        base = json.load(open(f))
        base.update({k: d[k] for k in ("hotels", "fetched", "asof", "asof_date") if k in d})
        base["condition"] = d.get("condition", base.get("condition"))
        json.dump(base, open(f, "w"), ensure_ascii=False)
    o = f"{tmp}/out"
    shutil.copytree(OUT, o, ignore=shutil.ignore_patterns(".git", "hotels", "areas", "tags", "renkyu", "features", "kisetsu", "takai-hi", "ppl"))
    env = dict(os.environ, YB_PRICE_DIR=pd, YB_OUT=o)
    subprocess.run([sys.executable, f"{ROOT}/tools/build_rank.py"], env=env, check=True, stdout=subprocess.DEVNULL)
    return tmp, o


def fix_text(html, ck):
    s, l = SHORT[ck], LONG[ck]
    fam = ck != "one"
    rep = [("大人2名・1室", f"{l}・1室"), ("2名1室", f"{s}・1室"), ("2名合計", "1名" if not fam else "家族の合計"),
           ("2名1泊2食", f"{s}・1泊2食"), ("2名1泊朝食", f"{s}・1泊朝食"), ("2人1万円以上", "1人で1万円以上" if not fam else "家族で1万円以上"),
           ("（2名）", "（1名）" if not fam else "（家族）"), ("2名で約", "1名で約" if not fam else "家族で約"), ("2名で", f"{s}で")]
    for a, b in rep: html = html.replace(a, b)
    return html


def fix_list(html, end):
    """一覧のデータ：料金の無い月（60日より先）を消す"""
    m = re.search(r'(<script[^>]*id="list-data"[^>]*>)(.*?)(</script>)', html, flags=re.S)
    if not m: return html
    T = json.loads(m.group(2))
    key = lambda x: f'{x["y"]}-{x["m"]:02d}'
    have = {k for h in T.get("hotels", []) for k, a in (h.get("p") or {}).items() if any(a)}
    T["months"] = [x for x in T["months"] if key(x) in have]
    if T["months"] and T.get("def_ym") not in [key(x) for x in T["months"]]: T["def_ym"] = key(T["months"][0])
    js = json.dumps(T, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return html[:m.start(2)] + js + html[m.end(2):]


def area_pages(ck, a, o, end):
    slug, lab, pp = CK[ck]
    src = f"{o}/areas/{a}/index.html"
    if not os.path.isfile(src): return False
    h = open(src, encoding="utf-8").read()
    h = fix_text(h, ck)
    h = fix_list(h, end)
    if 'class="top1"' not in h:   # 見出しの下の「安い順の1位」：この人数の一覧の1行目を list.js が埋める（2026/12/27）
        _dm = re.search(r'"def_ym":"\d{4}-(\d{2})"', h)
        _ml = f"{int(_dm.group(1))}月で" if _dm else ""
        h = re.sub(r'(<p class="ag-h">.*?</p>)', lambda m: m.group(1) + (
            f'<div class="top1" data-place="top1" data-fill="1" hidden><p class="t1-l">{_ml}いちばん安い宿（安い順の1位）</p>'
            '<div class="t1-b"><a class="t1-n" href="#"></a><div class="rk2"></div></div>'
            '<a class="rgo" href="#" target="_blank" rel="noopener sponsored">楽天トラベルで見る</a></div>'), h, count=1, flags=re.S)
    h = re.sub(r'srcset="[^"]*"', lambda m: m.group(0).replace(", ../../", ", ../../../"), h)   # srcset の2つ目から
    h = h.replace('="../../', '="../../../')
    h = h.replace("<head>", '<head><meta name="robots" content="noindex,follow">', 1)
    h = re.sub(r"｜YASUMIBI</title>", f"｜{lab}で泊まる｜YASUMIBI</title>", h, count=1)
    h = h.replace('<script src="../../../assets/ppl.js', f'<script>try{{localStorage.setItem("yb_ppl","{pp}")}}catch(e){{}}</script><script src="../../../assets/ppl.js', 1)
    note = ("" if ck == "one" else SHORT[ck] + "・") + f"この先60日（{md(end)}泊まで）の料金" if end else ""
    h = put_bar(h, bar(bar_links(a, ck, "../"), note))
    # こだわりのリンクのうち、ページが無いもの（人数別の料金だと条件に入る宿がふえる：ハイクラス・1万円台など）は外す（2026/1/3 リンク切れ）
    h = re.sub(r'<li><a href="\.\./\.\./\.\./(tags/[a-z0-9-]+/[a-z0-9-]+/)">.*?</a></li>',
               lambda m: m.group(0) if os.path.isfile(f"{OUT}/{m.group(1)}index.html") else "", h)
    d = f"{OUT}/areas/{a}/{slug}/index.html"; os.makedirs(os.path.dirname(d), exist_ok=True)
    open(d, "w", encoding="utf-8").write(h)
    return True


def hotel_json(ck, a, d, end):
    """宿ページ用：{asof, end, fa:{日付:取得日時}, h:{宿番号:{日付:料金}}}"""
    out = {"asof": d.get("asof", ""), "end": end, "cond": d.get("condition", ""), "fa": {k: v.replace("T", " ") for k, v in d["fetched"].items()}, "h": d["hotels"]}
    p = f"{OUT}/ppl/{ck}/{a}.json"; os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(out, open(p, "w"), ensure_ascii=False, separators=(",", ":"))


def main():
    by = {}
    for ck in CK:
        for fn in sorted(os.listdir(f"{PDIR}/{ck}")) if os.path.isdir(f"{PDIR}/{ck}") else []:
            if fn.endswith(".json"):
                d = load(ck, fn[:-5])
                if d and d["fetched"]: by.setdefault(ck, {})[fn[:-5]] = d
    shutil.rmtree(f"{OUT}/ppl", ignore_errors=True)
    made = {}
    for ck, areas in by.items():
        tmp, o = build_variant(ck, areas)
        for a, d in areas.items():
            end = end_of(d)
            if area_pages(ck, a, o, end): made.setdefault(a, set()).add(ck)
            hotel_json(ck, a, d, end)
        shutil.rmtree(tmp, ignore_errors=True)
    # 古い人数別ページを消す・2名のページに帯を付ける
    nar = 0
    for a in sorted(os.listdir(f"{OUT}/areas")):
        if not os.path.isdir(f"{OUT}/areas/{a}"): continue
        for ck, (slug, _, _) in CK.items():
            if ck not in made.get(a, set()): shutil.rmtree(f"{OUT}/areas/{a}/{slug}", ignore_errors=True)
        # 帯の「1名／3人家族／4人家族」のうち、ページが作れなかった人数は、帯から外す（2026/1/3 リンク切れ）
        miss = [ck for ck in CK if ck not in made.get(a, set())]
        if a in made and miss:
            for ck in made[a]:
                fv = f"{OUT}/areas/{a}/{CK[ck][0]}/index.html"
                if os.path.isfile(fv):
                    hv = open(fv, encoding="utf-8").read()
                    for m_ck in miss: hv = re.sub(r'<a href="[^"]*" data-bn="ppl_' + m_ck + r'"[^>]*>[^<]*</a>', "", hv)
                    open(fv, "w", encoding="utf-8").write(hv)
        f = f"{OUT}/areas/{a}/index.html"
        if a in made and os.path.isfile(f):
            h = open(f, encoding="utf-8").read()
            hb = put_bar(h, bar(bar_links(a, "two", ""), ""))
            for m_ck in miss: hb = re.sub(r'<a href="[^"]*" data-bn="ppl_' + m_ck + r'"[^>]*>[^<]*</a>', "", hb)
            open(f, "w", encoding="utf-8").write(hb); nar += 1
    # 宿ページの帯（中身は hotel.js が作る。人数別の料金があるエリアの宿だけ）
    nh = 0
    tabs = '<button type="button" data-ppl="two" aria-pressed="true">2名</button>' + "".join(f'<button type="button" data-ppl="{ck}" aria-pressed="false">{lab}</button>' for ck, (_, lab, _) in CK.items()) + OTH
    for slug in os.listdir(f"{OUT}/hotels"):
        f = f"{OUT}/hotels/{slug}/index.html"
        if not os.path.isfile(f): continue
        h = open(f, encoding="utf-8").read()
        m = re.search(r'"ak":"([a-z0-9_-]+)"', h)
        ok = bool(m and m.group(1) in made)
        h2 = put_bar(h, bar(tabs, "")) if ok else re.sub(re.escape(MARK) + r'<nav class="pplbar".*?</nav>', "", h, flags=re.S)
        if h2 != h: open(f, "w", encoding="utf-8").write(h2)
        nh += ok
    print(f"人数別：エリア {nar}（{', '.join(f'{ck} {len(v)}' for ck, v in by.items())}）／宿ページの帯 {nh}")


if __name__ == "__main__":
    main()
