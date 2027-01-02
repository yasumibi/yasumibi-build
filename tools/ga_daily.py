"""日ごとのイベント回数（GA4）を、ログに数だけ出す（2026/12/26。クリックの落ち込みの切り分け用）
使い方: python3 tools/ga_daily.py 2026-12-20 2026-12-26
ログに出すのは回数だけ（料金・宿の名前は出さない）"""
import os, sys, json
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession
P = os.environ.get("GA4_PROPERTY_ID") or "560462271"
a, b = sys.argv[1], sys.argv[2]
cred = service_account.Credentials.from_service_account_info(json.loads(os.environ["GA4_SA_KEY"]), scopes=["https://www.googleapis.com/auth/analytics.readonly"])
s = AuthorizedSession(cred); url = f"https://analyticsdata.googleapis.com/v1beta/properties/{P}:runReport"
def run(dims, mets, flt=None, limit=500):
    body = {"dateRanges": [{"startDate": a, "endDate": b}], "dimensions": [{"name": x} for x in dims], "metrics": [{"name": x} for x in mets], "limit": limit}
    if flt: body["dimensionFilter"] = flt
    r = s.post(url, json=body, timeout=60); r.raise_for_status()
    return [[v["value"] for v in row.get("dimensionValues", [])] + [v["value"] for v in row["metricValues"]] for row in r.json().get("rows", [])]
EV = ["rakuten_travel", "sheet_open", "rakuten_card", "card_holder", "card_entry", "click", "rakupack", "banner_click", "sv_open"]
f = {"filter": {"fieldName": "eventName", "inListFilter": {"values": EV}}}
print("## 日ごとの訪問者・セッション（date, totalUsers, sessions）")
for r in sorted(run(["date"], ["totalUsers", "sessions"])): print("\t".join(r))
print("## 日ごと×イベント（date, event, count）")
for r in sorted(run(["date", "eventName"], ["eventCount"], f)): print("\t".join(r))
print("## 日ごと×イベント×機器（date, event, device, count）")
for r in sorted(run(["date", "eventName", "deviceCategory"], ["eventCount"], f)): print("\t".join(r))
print("## click（外へのリンク）の行き先（date, linkDomain, count）")
for r in sorted(run(["date", "linkDomain"], ["eventCount"], {"filter": {"fieldName": "eventName", "stringFilter": {"value": "click"}}})): print("\t".join(r))
print("## 日ごと×機器の訪問者（date, device, users）")
for r in sorted(run(["date", "deviceCategory"], ["totalUsers"])): print("\t".join(r))
try:
    print("## 日ごと×イベント×ページの種類×場所（date, event, page_type, place, count）")
    for r in sorted(run(["date", "eventName", "customEvent:page_type", "customEvent:place"], ["eventCount"], f)): print("\t".join(r))
except Exception as e: print("場所別は取れず:", str(e)[:200])
print("## 404（ページ名が「ページが見つかりません」）のURL × 参照元 × 流入元（pagePathPlusQueryString, pageReferrer, source/medium, views）")
nf = {"filter": {"fieldName": "pageTitle", "stringFilter": {"matchType": "CONTAINS", "value": "ページが見つかりません"}}}
for r in sorted(run(["pagePathPlusQueryString", "pageReferrer", "sessionSourceMedium"], ["screenPageViews"], nf, 1000), key=lambda r: -int(r[-1])): print("\t".join(r))
print("## 404 の日ごと（date, views, users）")
for r in sorted(run(["date"], ["screenPageViews", "totalUsers"], nf)): print("\t".join(r))
print("## 条件つきで着いたページ（landingPagePlusQueryString に ? があるもの × 流入元, sessions）")
for r in sorted(run(["landingPagePlusQueryString", "sessionSourceMedium"], ["sessions"], {"filter": {"fieldName": "landingPagePlusQueryString", "stringFilter": {"matchType": "CONTAINS", "value": "?"}}}), key=lambda r: -int(r[-1]))[:60]: print("\t".join(r))
print("## 日ごと×流入元（date, source/medium, users）")
for r in sorted(run(["date", "sessionSourceMedium"], ["totalUsers"])): print("\t".join(r))
