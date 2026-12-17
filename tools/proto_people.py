"""人数の軸の試作（2026/12/17）：
A. 全部の宿で、1名・家族（大人2＋小学生1／大人2＋小学生2）の料金が出るかを2日で数える
B. 試作の2エリア（熱海・札幌）で、この先60日の毎日の料金を、1名・家族2通りで取る（宿ページ・エリアページの試作用）
料金は非公開の yasumibi-data/research/ にだけ置く。ログには集計だけ。"""
import os, sys, json, time, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_prices as fp
from common import DATA, MEAL

H = json.load(open(f"{DATA}/hotels.json"))
COND = {"one": dict(adultNum=1), "f1": dict(adultNum=2, upClassNum=1), "f2": dict(adultNum=2, upClassNum=1, lowClassNum=1)}
JST = datetime.timezone(datetime.timedelta(hours=9))


def query(nos, d, meal, ppl):
    fp.MEAL_NOW["v"] = meal
    best = {}; page = 1
    while True:
        r = fp.call(dict(hotelNo=",".join(map(str, nos)), checkinDate=d.isoformat(), checkoutDate=(d + datetime.timedelta(days=1)).isoformat(),
                         roomNum=1, searchPattern=1, hits=30, page=page, sort="+roomCharge", **ppl))
        if r is None: return {}
        for no, v in fp.cheapest_two_meal(r).items():
            if no not in best or v < best[no]: best[no] = v
        if page >= (r.get("pagingInfo") or {}).get("pageCount", 1): break
        page += 1
    return best


def groups(area_hotels):
    nos = [h["no"] for h in area_hotels]
    return [nos[i:i + 15] for i in range(0, len(nos), 15)]


os.makedirs(f"{DATA}/research/proto", exist_ok=True)
t0 = time.time()
# B. 試作の2エリア・60日
TODAY = datetime.datetime.now(JST).date()
for area in ("atami", "sapporo"):
    meal = MEAL.get(area, 2); hs = [h for h in H if h["area"] == area]
    for ck, ppl in COND.items():
        out = {"hotels": {}, "fetched": {}, "meal": meal, "condition": ck}
        for i in range(1, 61):
            d = TODAY + datetime.timedelta(days=i)
            for g in groups(hs):
                for no, v in query(g, d, meal, ppl).items():
                    out["hotels"].setdefault(str(no), {})[d.isoformat()] = v
            out["fetched"][d.isoformat()] = datetime.datetime.now(JST).strftime("%Y-%m-%dT%H:%M")
        now = datetime.datetime.now(JST)
        out["asof"] = f"{now.year}年{now.month}月{now.day}日"; out["asof_date"] = now.date().isoformat()
        os.makedirs(f"{DATA}/research/proto/{ck}", exist_ok=True)
        json.dump(out, open(f"{DATA}/research/proto/{ck}/{area}.json", "w"), ensure_ascii=False, separators=(",", ":"))
        print(f"試作 {area} {ck}：料金が出た宿 {len(out['hotels'])}/{len(hs)}軒")
# A. 全部の宿で数える（1/20(水)・1/23(土)）
DATES = [datetime.date(2027, 1, 20), datetime.date(2027, 1, 23)]
cnt = {}
areas = sorted({h["area"] for h in H})
for area in areas:
    meal = MEAL.get(area, 2); hs = [h for h in H if h["area"] == area]
    conds = COND if meal == 2 else {"one": COND["one"]}
    for ck, ppl in {"two": dict(adultNum=2), **conds}.items():
        ok = set()
        for d in DATES:
            for g in groups(hs): ok |= set(query(g, d, meal, ppl))
        cnt.setdefault(area, {"n": len(hs), "meal": meal})[ck] = sorted(ok)
json.dump(cnt, open(f"{DATA}/research/proto/counts.json", "w"), ensure_ascii=False)
for meal, nm in ((2, "1泊2食のエリア"), (1, "1泊朝食のエリア")):
    a = [v for v in cnt.values() if v["meal"] == meal]
    tot = sum(v["n"] for v in a)
    s = {ck: sum(len(v.get(ck, [])) for v in a) for ck in ("two", "one", "f1", "f2")}
    print(f"{nm} {len(a)}エリア・{tot}軒：大人2 {s['two']}／1名 {s['one']}／大人2＋小学生1 {s['f1']}／大人2＋小学生2 {s['f2']}（2日のどちらかで料金が出た宿）")
print(f"API {fp.STAT['calls']}回・{round(time.time() - t0)}秒")
