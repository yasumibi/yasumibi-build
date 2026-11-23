"""IndexNow（Bing・Yandex・Naver などに、変わったページをすぐ知らせる仕組み）。2026/11/23

使い方（毎日の公開の中で動かす）
  python3 tools/indexnow.py --write-key   サイトを作るときに、鍵のファイル（/<鍵>.txt）をサイトに置く
  python3 tools/indexnow.py --send        公開して yasumibi.com が新しくなったあとに、今日変わったURLを送る

・鍵は GitHub Secrets の INDEXNOW_KEY だけに置く（環境変数で受け取る。ログには出さない）
・IndexNow の決まりで、鍵と同じ文字のファイルを yasumibi.com に公開する必要がある（鍵は「このサイトの持ち主です」の目印で、
  パスワードのような秘密ではない。悪用されても、できるのは「このURLが変わりました」と知らせることだけ）
・INDEXNOW_KEY が無いときは何もしない（公開は止めない）
・送るURL：サイトマップの lastmod が今日（日本時間）のもの。1回 10,000件まで
"""
import datetime as dt, glob, json, os, re, sys, urllib.request

OUT = os.environ.get("YB_OUT") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "yasumibi-site")
HOST = "yasumibi.com"
KEY = (os.environ.get("INDEXNOW_KEY") or "").strip()


def ok_key(k): return bool(re.fullmatch(r"[A-Za-z0-9-]{8,128}", k))


def write_key():
    for f in glob.glob(f"{OUT}/*.txt"):   # 前の鍵のファイルは消す（robots.txt 以外）
        if os.path.basename(f) != "robots.txt" and re.fullmatch(r"[A-Za-z0-9-]{8,128}\.txt", os.path.basename(f)): os.remove(f)
    if not ok_key(KEY):
        print("IndexNow：鍵（INDEXNOW_KEY）が無いか形が違うので、鍵のファイルは置きません"); return
    open(f"{OUT}/{KEY}.txt", "w").write(KEY)
    print("IndexNow：鍵のファイルを置きました")


def send():
    if not ok_key(KEY):
        print("IndexNow：鍵（INDEXNOW_KEY）が無いので送りません"); return 0
    try:   # 鍵のファイルが公開されているか先に確かめる（無いと送っても受け付けられない）
        live = urllib.request.urlopen(f"https://{HOST}/{KEY}.txt", timeout=20).read().decode().strip()
    except Exception as e:
        live = ""
    if live != KEY:
        print("::warning title=IndexNow::鍵のファイルが yasumibi.com にまだ出ていないので、今日は送りません"); return 0
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
    urls = []
    for f in sorted(glob.glob(f"{OUT}/sitemap-*.xml")):
        for loc, lm in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", open(f, encoding="utf-8").read()):
            if lm.startswith(today): urls.append(loc)
    urls = list(dict.fromkeys(urls))[:10000]
    if not urls:
        print("IndexNow：今日変わったURLはありません"); return 0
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
    elif "--send" in sys.argv: sys.exit(send())
    else: print(__doc__)
