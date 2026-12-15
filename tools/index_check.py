"""Google にページが登録されているかを調べる（2026/12/15）。Search Console の API を2つ使う。鍵は GA4_SA_KEY（Secrets）だけ。

1) 検索に出たページ（過去90日に表示が1回以上）を全部数える → 「少なくとも登録されているページ」
2) URL 検査 API で、サイトマップのページを種類ごとに抜き出して1ページずつ調べる（1日2,000件まで。ここでは YB_N 件）
   → 登録済み／未登録の理由（クロール済み・未登録、検出・未登録、重複…）の割合

出力：yasumibi-data/analytics/index_check_<日付>.json（URL・状態だけ。料金は入らない）
"""
import json, os, random, re, sys, time, datetime as dt, urllib.parse, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

DATA = os.environ.get("YB_DATA") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
SITE_DIR = os.environ.get("YB_OUT") or ""
N = int(os.environ.get("YB_N") or "400")
JST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(JST).date()


def session():
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    cred = service_account.Credentials.from_service_account_info(json.loads(os.environ["GA4_SA_KEY"]),
                                                                 scopes=["https://www.googleapis.com/auth/webmasters.readonly"])
    return AuthorizedSession(cred)


def kind(u):
    p = urllib.parse.urlparse(u).path
    for k in ("hotels", "areas", "tags", "features", "renkyu", "takai-hi", "kisetsu"):
        if p.startswith(f"/{k}/"): return k
    return "other"


def sitemap_urls():
    import requests
    urls = []
    idx = requests.get("https://yasumibi.com/sitemap.xml", timeout=30).text
    for sm in re.findall(r"<loc>([^<]+)</loc>", idx):
        urls += re.findall(r"<loc>([^<]+)</loc>", requests.get(sm, timeout=60).text)
    return list(dict.fromkeys(urls))


def main():
    s = session()
    out = dict(day=TODAY.isoformat(), errors=[])
    urls = sitemap_urls()
    by = collections.defaultdict(list)
    for u in urls: by[kind(u)].append(u)
    out["sitemap"] = {k: len(v) for k, v in by.items()}; out["sitemap_total"] = len(urls)

    # 1) 過去90日に表示があったページ
    site = None; shown = set()
    for cand in ("sc-domain:yasumibi.com", "https://yasumibi.com/"):
        r = s.post(f"https://searchconsole.googleapis.com/webmasters/v3/sites/{urllib.parse.quote(cand, safe='')}/searchAnalytics/query",
                   json={"startDate": (TODAY - dt.timedelta(days=92)).isoformat(), "endDate": (TODAY - dt.timedelta(days=2)).isoformat(),
                         "dimensions": ["page"], "rowLimit": 25000, "dataState": "all", "type": "web"}, timeout=90)
        if r.status_code == 200:
            site = cand; shown = {x["keys"][0].replace("://www.", "://") for x in r.json().get("rows", [])}; break
        out["errors"].append(dict(where=f"searchAnalytics {cand}", error=f"{r.status_code} {r.text[:200]}"))
    out["sc_site"] = site
    out["shown_90d"] = {k: sum(1 for u in v if u in shown) for k, v in by.items()}
    out["shown_90d_total"] = sum(out["shown_90d"].values())

    out["shown_90d_urls"] = sorted(u.replace("https://yasumibi.com", "") for u in shown)   # 検索に出たページ（URLだけ）。整理の判断に使う
    # 見張るページ（2026/12/15 公開分など）：yasumibi-data/analytics/watch_urls.txt の全部を先に調べる（YB_WATCH=1）
    watch = []
    if os.environ.get("YB_WATCH") == "1" and os.path.isfile(f"{DATA}/analytics/watch_urls.txt"):
        watch = [("https://yasumibi.com" + l.strip()) for l in open(f"{DATA}/analytics/watch_urls.txt") if l.strip().startswith("/")]
        out["watch"] = [w.replace("https://yasumibi.com", "") for w in watch]
    # 2) URL 検査（種類ごとに抜き出す。新しい種類は多めに）
    random.seed(TODAY.toordinal())
    share = {"hotels": 0.45, "areas": 0.15, "tags": 0.15, "features": 0.06, "renkyu": 0.08, "takai-hi": 0.05, "kisetsu": 0.01, "other": 0.05}
    pick = []
    for k, v in by.items():
        n = min(len(v), max(3, int(N * share.get(k, 0.03))))
        pick += random.sample(v, n)
    res = []; t0 = time.time()
    print("sitemap", out["sitemap_total"], out["sitemap"], "shown 90d", out["shown_90d_total"], out["shown_90d"], flush=True)
    random.shuffle(pick)   # 時間切れでも、種類がかたよらないように
    if watch: pick = watch + [u for u in pick if u not in set(watch)][:max(0, N - len(watch))]
    for i, u in enumerate(pick):
        if time.time() - t0 > 20 * 60: out["errors"].append(dict(where="inspect", error=f"20分で打ち切り（{i}件）")); break
        try:
            r = s.post("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect",
                       json={"inspectionUrl": u, "siteUrl": site or "sc-domain:yasumibi.com", "languageCode": "ja"}, timeout=60)
            if r.status_code != 200:
                out["errors"].append(dict(where="inspect", error=f"{r.status_code} {r.text[:200]}")); print("inspect error", r.status_code, r.text[:200], flush=True)
                if r.status_code in (401, 403, 429): break
                continue
            ir = r.json().get("inspectionResult", {}).get("indexStatusResult", {})
            res.append(dict(url=u, kind=kind(u), watch=u in watch, verdict=ir.get("verdict"), coverage=ir.get("coverageState"),
                            last_crawl=ir.get("lastCrawlTime"), canonical=ir.get("googleCanonical"), user_canonical=ir.get("userCanonical"),
                            fetch=ir.get("pageFetchState"), robots=ir.get("robotsTxtState"), indexing=ir.get("indexingState"),
                            shown=u in shown))
        except Exception as e:
            out["errors"].append(dict(where="inspect", error=f"{type(e).__name__} {e}"[:200]))
        if i % 25 == 24: print(f"inspect {i + 1}/{len(pick)} {time.time() - t0:.0f}s", collections.Counter(x["coverage"] for x in res).most_common(4), flush=True)
    out["inspected"] = res
    summ = collections.defaultdict(collections.Counter)
    for x in res: summ[x["kind"]][x["coverage"] or "?"] += 1
    out["summary"] = {k: dict(v) for k, v in summ.items()}
    os.makedirs(f"{DATA}/analytics", exist_ok=True)
    fn = f"{DATA}/analytics/index_check_{TODAY.isoformat()}.json"
    json.dump(out, open(fn, "w"), ensure_ascii=False, indent=1)
    print("sitemap", out["sitemap_total"], out["sitemap"])
    print("shown 90d", out["shown_90d_total"], out["shown_90d"])
    for k, v in out["summary"].items(): print("inspect", k, v)
    if watch:
        wc = collections.Counter(x["coverage"] for x in res if x.get("watch")); print("watch", len(watch), dict(wc))
        for x in res:
            if x.get("watch"): print("watch-url", x["url"].replace("https://yasumibi.com", ""), x["coverage"], (x["last_crawl"] or "")[:10], "shown" if x["shown"] else "")
    for e in out["errors"][:5]: print("error", e)


if __name__ == "__main__":
    main()
