"""人数の軸の試作ページを作る（2026/12/17）。本番には出さない。
data/research/proto/{one,f1,f2}/{atami,sapporo}.json の料金で、熱海・札幌のエリアページと宿ページを作り直し、
OUT/pv/{two,one,f1,f2}/ に置く。上に「誰と行く」の切り替えを付ける。noindex。"""
import os, sys, re, json, shutil, subprocess, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = f"{ROOT}/data"; OUT = os.environ.get("YB_OUT", f"{ROOT}/../yasumibi-site")
AREAS = ["atami", "sapporo"]
NOTE = os.environ.get("YB_PROTO_NOTE", "1名・家族の料金はこの先60日（12/18〜）だけ")
V = {"two": "2名", "one": "1名", "f1": "家族（大人2＋子ども1）", "f2": "家族（大人2＋子ども2）"}
HOT = {a: [str(h["no"]) for h in json.load(open(f"{DATA}/hotels.json")) if h["area"] == a] for a in AREAS}
allh = {n for v in HOT.values() for n in v}


def build(ck):
    tmp = tempfile.mkdtemp(prefix=f"pv_{ck}_")
    if ck != "two":
        pd = f"{tmp}/prices"; shutil.copytree(f"{DATA}/prices", pd)
        for a in AREAS:
            alt = json.load(open(f"{os.environ.get('YB_PROTO_DIR') or DATA + '/research/proto'}/{ck}/{a}.json")); base = json.load(open(f"{pd}/{a}.json"))
            base.update({k: alt[k] for k in ("hotels", "fetched", "asof", "asof_date")}); json.dump(base, open(f"{pd}/{a}.json", "w"), ensure_ascii=False)
        env = dict(os.environ, YB_PRICE_DIR=pd)
    else:
        env = dict(os.environ)
    o = f"{tmp}/out"; shutil.copytree(OUT, o, ignore=shutil.ignore_patterns(".git", "pv", "hotels", "areas", "tags"))
    env["YB_OUT"] = o
    for t in ("build_rank", "build_hotel"):
        subprocess.run([sys.executable, f"{ROOT}/tools/{t}.py"], env=env, check=True, stdout=subprocess.DEVNULL)
    return o


def fix(html, ck, kind):
    lab = V[ck]
    if ck == "one":
        html = html.replace("2名1泊2食", "1名1泊2食").replace("2名1泊朝食", "1名1泊朝食").replace("2名で", "1名で").replace("（2名）", "（1名）").replace("2名・", "1名・")
    elif ck in ("f1", "f2"):
        k = "大人2＋子ども1" if ck == "f1" else "大人2＋子ども2"
        html = html.replace("2名1泊2食", f"{k}・1泊2食").replace("2名1泊朝食", f"{k}・1泊朝食").replace("2名で", f"{k}で").replace("2名・", f"{k}・")
    def rw(m):
        a, u = m.group(1), m.group(2)
        if re.match(r"(hotels/h(\d+)/)", u) and re.match(r"hotels/h(\d+)/", u).group(1) in allh: return f'{a}="../../{u}'
        if any(u.startswith(f"areas/{x}/") for x in AREAS): return f'{a}="../../{u}'
        return f'{a}="../../../../{u}'
    html = re.sub(r'(href|src)="\.\./\.\./([^"]*)', rw, html)
    html = html.replace("<head>", '<head><meta name="robots" content="noindex,nofollow">', 1)
    here = "areas/" + kind if kind in AREAS else "hotels/" + kind
    tabs = "".join(f'<a href="../../../{c}/{here}/"{" class=on" if c == ck else ""}>{n}</a>' for c, n in V.items())
    bar = (f'<div class="pvbar"><b>試作（非公開）</b>誰と行く：{tabs}<small>{NOTE}</small></div>'
           '<style>.pvbar{position:sticky;top:0;z-index:999;background:#15171c;color:#fff;padding:8px 10px;font-size:13px;display:flex;flex-wrap:wrap;gap:6px;align-items:center}'
           '.pvbar b{color:#ffd84d;margin-right:6px}.pvbar a{color:#fff;border:1px solid #555;border-radius:999px;padding:3px 10px;text-decoration:none}'
           '.pvbar a.on{background:#06C755;border-color:#06C755}.pvbar small{width:100%;color:#aaa;font-size:11px}</style>')
    return re.sub(r"(<body[^>]*>)", r"\1" + bar, html, count=1)


def main():
    pv = f"{OUT}/pv"; shutil.rmtree(pv, ignore_errors=True)
    for ck in V:
        o = build(ck)
        for a in AREAS:
            src = f"{o}/areas/{a}/index.html"; dst = f"{pv}/{ck}/areas/{a}/index.html"; os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, "w").write(fix(open(src, encoding="utf-8").read(), ck, a))
            for n in HOT[a]:
                s = f"{o}/hotels/h{n}/index.html"
                if not os.path.isfile(s): continue
                d = f"{pv}/{ck}/hotels/h{n}/index.html"; os.makedirs(os.path.dirname(d), exist_ok=True)
                open(d, "w").write(fix(open(s, encoding="utf-8").read(), ck, f"h{n}"))
        shutil.rmtree(os.path.dirname(o), ignore_errors=True)
    links = "".join(f'<li><a href="{ck}/areas/{a}/">{V[ck]}：{ "熱海" if a == "atami" else "札幌"}</a></li>' for a in AREAS for ck in V)
    open(f"{pv}/index.html", "w").write(f'<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>人数の軸 試作</title><body style="font-family:sans-serif;padding:16px;line-height:1.8"><h1 style="font-size:20px">人数の軸 試作（非公開）</h1><ul>{links}</ul></body>')
    print("pv done")


if __name__ == "__main__":
    main()
