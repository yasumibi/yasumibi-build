"""限定プランの調べ（2026/12/23）。サイトは変えない。

「いちばん安い日」の料金に、誰でもは予約できないプラン（学生限定・年齢限定・県民限定・ペット同伴など）が
混ざっていないかを、プランごと（searchPattern=1）で取って数える。

- 対象：全部の宿 × 2日（水曜・土曜）。2名1室・エリアの食事の条件（1泊2食 or 1泊朝食）
- 宿ごとに「条件に合うプランの最安」と、その名前が限定にあたるか、限定を除いた最安はいくらかを記録する
- 保存：非公開の yasumibi-data/research/limited_plans_<日付>.json（プラン名・料金はここだけ）
- ログには集計だけ（yasumibi-build は公開リポジトリ）
"""
import os, sys, re, json, time, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_prices as fp
from common import DATA, MEAL

DATES = [datetime.date.fromisoformat(x) for x in (os.environ.get("YB_DATES") or "2027-02-17,2027-02-20").split(",")]

# 誰でもは予約できない（除く候補）
LIMIT = [
    ("学生", r"学生(様)?(限定|専用|プラン|旅)|大学生|専門学生|高校生|学生証|【学生】"),
    ("年齢", r"\d+\s*(歳|才)\s*(以下|以上|まで|未満)|U-?\d+|アンダー\d+|\d+代(限定|の)|シニア(限定|プラン)?|還暦|喜寿|古希|米寿"),
    ("性別", r"女性(限定|専用|のみ|だけ)|レディース|女子(会|旅)|男性(限定|専用|のみ)|メンズ(限定|プラン)"),
    ("住所", r"(県|都|道|府|市|町|村)(民|内)(限定|在住|の方|割|様)|在住|地元(限定|の方)|ジモ|住民"),
    ("ペット", r"ペット|愛犬|わんこ|ワンちゃん|ワンコ|犬(連れ|と|同伴)|ドッグ|ねこ連れ"),
    ("会員・職業", r"(?<!楽天)会員(様)?(限定|専用)|リピーター|(2|二)回目|再訪|職員|公務員|教職員|医療従事者|自衛隊|法人(限定|様)"),
    ("夫婦・カップル", r"夫婦(限定|専用)|カップル(限定|専用)"),
    ("パック", r"楽パック|ダイナミックパッケージ|航空券|(ANA|JAL)(便|航空|で行く|ダイナミック)|(JR|新幹線)(付|セット|往復)"),
]
# 除かない（誰でも予約できる言い方）
KEEP = r"学割あり|学生割引あり|冬季限定|期間限定|数量限定|\d+室限定|1日\d+組|大人\d+名(様)?限定|日数限定|曜日限定|平日限定|連泊限定|早期|早割|直前"


def flag(name):
    if not name: return None
    n = name.replace("　", " ")
    hits = [k for k, rx in LIMIT if re.search(rx, n)]
    if not hits: return None
    if re.search(KEEP, n) and hits == ["学生"]: return None
    return hits


def plans(resp):
    """{hotelNo: [(合計, プラン名, 部屋名)]}（食事の条件に合うものだけ）"""
    out = {}
    for h in resp.get("hotels", []):
        parts = h if isinstance(h, list) else [h]
        no = None; rooms = []
        for part in parts:
            if "hotelBasicInfo" in part: no = part["hotelBasicInfo"]["hotelNo"]
            if "roomInfo" in part: rooms = part["roomInfo"]
        basic = None
        for r in rooms:
            if "roomBasicInfo" in r: basic = r["roomBasicInfo"]
            elif "dailyCharge" in r and basic:
                ok = (basic.get("withDinnerFlag") == 1) if fp.MEAL_NOW["v"] == 2 else (basic.get("withDinnerFlag") != 1)
                t = r["dailyCharge"].get("total")
                if ok and basic.get("withBreakfastFlag") == 1 and t:
                    out.setdefault(no, []).append((int(t), basic.get("planName") or "", basic.get("roomName") or ""))
                basic = None
    return out


def query(grp, d):
    nd = d + datetime.timedelta(days=1); res = {}; page = 1
    while True:
        resp = fp.call(dict(hotelNo=",".join(map(str, grp)), checkinDate=d.isoformat(), checkoutDate=nd.isoformat(),
                            adultNum=2, roomNum=1, searchPattern=1, hits=30, page=page, sort="+roomCharge"))
        if resp is None: return None
        for no, ps in plans(resp).items(): res.setdefault(no, []).extend(ps)
        pc = (resp.get("pagingInfo") or {}).get("pageCount", 1)
        if page >= pc or page >= 20: break
        page += 1
    return res


def main():
    if not fp.APP_ID or not fp.ACCESS_KEY: raise SystemExit("RAKUTEN_APP_ID / RAKUTEN_ACCESS_KEY が設定されていません")
    by = fp.hotels_by_area()
    rows = []; cnt = {"宿×日": 0, "料金あり": 0, "最安が限定": 0}; kinds = {}
    for area, nos in by.items():
        fp.MEAL_NOW["v"] = MEAL.get(area, 2)
        for d in DATES:
            for i in range(0, len(nos), fp.GROUP):
                if fp.out_of_time(): break
                grp = nos[i:i + fp.GROUP]; res = query(grp, d)
                if res is None: continue
                for no in grp:
                    cnt["宿×日"] += 1
                    ps = sorted(res.get(no, []))
                    if not ps: continue
                    cnt["料金あり"] += 1
                    top = ps[0]; f = flag(top[1]) or flag(top[2])
                    if not f: continue
                    cnt["最安が限定"] += 1
                    for k in f: kinds[k] = kinds.get(k, 0) + 1
                    op = next((p for p in ps if not (flag(p[1]) or flag(p[2]))), None)
                    rows.append(dict(no=no, area=area, date=d.isoformat(), kind=f,
                                     cheapest=dict(total=top[0], plan=top[1], room=top[2]),
                                     open=(dict(total=op[0], plan=op[1], room=op[2]) if op else None)))
        print(f"[{area}] 済（API {fp.STAT['calls']}回）", flush=True)
    hotels = sorted({r["no"] for r in rows})
    out = dict(made=datetime.datetime.now().isoformat(timespec="minutes"), dates=[d.isoformat() for d in DATES],
               rules=dict(limit={k: rx for k, rx in LIMIT}, keep=KEEP), count=cnt, kinds=kinds, hotels=len(hotels), rows=rows)
    p = f"{DATA}/research/limited_plans_{datetime.date.today().isoformat()}.json"
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(out, open(p, "w"), ensure_ascii=False, indent=1)
    print(f"宿×日 {cnt['宿×日']}・料金あり {cnt['料金あり']}・最安が限定 {cnt['最安が限定']}（宿 {len(hotels)}軒）・種類 {kinds}・API {fp.STAT['calls']}回・{(time.time() - fp.T0) / 60:.0f}分", flush=True)


if __name__ == "__main__":
    main()
