"""IndexNow（Bing・Yandex・Naver などに、変わったページをすぐ知らせる仕組み）。2026/11/23

使い方（毎日の公開の中で動かす）
  python3 tools/indexnow.py --write-key   サイトを作るときに、鍵のファイル（/<鍵>.txt）をサイトに置く
  python3 tools/indexnow.py --send        公開して yasumibi.com が新しくなったあとに、今日変わったURLを送る

・鍵は GitHub Secrets の INDEXNOW_KEY だけに置く（環境変数で受け取る。ログには出さない）
・IndexNow の決まりで、鍵と同じ文字のファイルを yasumibi.com に公開する必要がある（鍵は「このサイトの持ち主です」の目印で、
  パスワードのような秘密ではない。悪用されても、できるのは「このURLが変わりました」と知らせることだけ）
・INDEXNOW_KEY が無いときは何もしない（公開は止めない）
・送るURL：その日に新しくできたページと、中身が大きく変わったページだけ（sitemap_lastmod.py が決める。料金だけの変化は送らない）。1日1,000件まで
"""
import datetime as dt, glob, json, os, re, sys, urllib.request

OUT = os.environ.get("YB_OUT") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "yasumibi-site")
HOST = "yasumibi.com"
KEY = (os.environ.get("INDEXNOW_KEY") or "").strip()
MAX = 1000   # 1日に送る上限（新しいページを先に）


def ok_key(k): return bool(re.fullmatch(r"[A-Za-z0-9-]{8,128}", k))


def write_key():
    for f in glob.glob(f"{OUT}/*.txt"):   # 前の鍵のファイルは消す（robots.txt 以外）
        if os.path.basename(f) != "robots.txt" and re.fullmatch(r"[A-Za-z0-9-]{8,128}\.txt", os.path.basename(f)): os.remove(f)
    if not ok_key(KEY):
        print("IndexNow：鍵（INDEXNOW_KEY）が無いか形が違うので、鍵のファイルは置きません"); return
    open(f"{OUT}/{KEY}.txt", "w").write(KEY)
    print("IndexNow：鍵のファイルを置きました")


def live_ok():
    """鍵のファイルが yasumibi.com に出ているか"""
    try:   # 鍵のファイルが公開されているか先に確かめる（無いと送っても受け付けられない）
        rq = urllib.request.Request(f"https://{HOST}/{KEY}.txt", headers={"User-Agent": "Mozilla/5.0 (compatible; YASUMIBI-IndexNow/1.0)"})   # Python既定の名前だと弾かれることがある（2026/12/15）
        live = urllib.request.urlopen(rq, timeout=20).read().decode().strip(); why = "中身が違う"
    except Exception as e:
        live = ""; why = f"{type(e).__name__} {getattr(e, 'code', '')}".strip()
    if live != KEY:
        print(f"::warning title=IndexNow::鍵のファイルが yasumibi.com で確かめられないので、今日は送りません（{why}）"); return False
    return True


def send_prefix(prefixes):
    """手動で一度だけ送る（GitHub の「IndexNow を手動で送る」）：サイトマップのうち、指定した場所で始まるURL。2026/12/15"""
    if not ok_key(KEY):
        print("IndexNow：鍵（INDEXNOW_KEY）が無いので送りません"); return 0
    if not live_ok(): return 0
    sm = "".join(open(f, encoding="utf-8").read() for f in sorted(glob.glob(f"{OUT}/sitemap-*.xml")))   # サイトマップは分けてある
    pre = [p.strip().lstrip("/") for p in prefixes.split(",") if p.strip()]
    urls = [u for u in re.findall(r"<loc>([^<]+)</loc>", sm) if any(u.split(HOST + "/", 1)[-1].startswith(p) for p in pre)][:MAX]
    print(f"IndexNow：手動で送るURL {len(urls)}件（{', '.join(pre)}）")
    return post(urls) if urls else 0


def send():
    if not ok_key(KEY):
        print("IndexNow：鍵（INDEXNOW_KEY）が無いので送りません"); return 0
    if not live_ok(): return 0
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
    # 送るのは、sitemap_lastmod.py が見つけた「新しいページ」と「中身が大きく変わったページ」だけ（2026/12/15）。
    # 料金だけ変わったページは毎日ほぼ全部なので送らない。新しいページ → 宿ページ以外 → 宿ページ の順に、1日 MAX 件まで
    try:
        j = json.load(open(os.environ.get("YB_INDEXNOW_LIST") or f"{__import__('tempfile').gettempdir()}/yb_indexnow.json"))
    except Exception:
        print("IndexNow：送るページの一覧が無いので送りません"); return 0
    if j.get("day") != today:
        print("IndexNow：送るページの一覧が今日のものではないので送りません"); return 0
    pri = j.get("new", []) + sorted(j.get("big", []), key=lambda u: u.startswith("hotels/"))
    urls = [f"https://{HOST}/{u}" for u in dict.fromkeys(pri)][:MAX]
    print(f"IndexNow：新しいページ {len(j.get('new', []))}件・大きく変わったページ {len(j.get('big', []))}件")
    if not urls:
        print("IndexNow：今日変わったURLはありません"); return 0
    return post(urls)


def post(urls):
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        r = urllib.request.urlopen(req, timeout=60); code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception as e:
        print(f"::warning title=IndexNow::送れませんでした（{type(e).__name__}）"); return 0
    # 200・202 は受け付け。400 形が違う／403 鍵が合わない／422 URLとホストが合わない／429 送りすぎ
    print(f"IndexNow：{len(urls)}件を送りました（返事 {code}）")
    if code not in (200, 202): print(f"::warning title=IndexNow::返事が {code} でした")
    return 0


if __name__ == "__main__":
    if "--write-key" in sys.argv: write_key()
    elif "--send-prefix" in sys.argv: sys.exit(send_prefix(sys.argv[sys.argv.index("--send-prefix") + 1]))
    elif "--send" in sys.argv: sys.exit(send())
    else: print(__doc__)
