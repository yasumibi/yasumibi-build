"""人数の軸の下調べ（2026/12/16）：①大人1名で泊まれる宿の割合 ②家族の人数で料金がどう変わるか。
結果（料金を含む）は非公開の yasumibi-data/research/ にだけ保存する。ログ（公開）には割合・回数などの集計だけを出す。"""
import os, sys, json, time, random, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_prices as fp
from common import DATA, MEAL

random.seed(20261216)
H = json.load(open(f"{DATA}/hotels.json"))
two = [h for h in H if MEAL.get(h["area"], 2) == 2]
one = [h for h in H if MEAL.get(h["area"], 2) == 1]
sample = random.sample(two, 35) + random.sample(one, 15)
DATES = [datetime.date(2027, 1, 13), datetime.date(2027, 1, 16), datetime.date(2027, 2, 17), datetime.date(2027, 2, 20)]


def query(nos, d, meal, **ppl):
    """人数を変えて、宿ごとの最安（食事の条件に合うプラン）と、返ってきた宿（食事の条件を問わない）を返す"""
    fp.MEAL_NOW["v"] = meal
    nd = d + datetime.timedelta(days=1); best = {}; seen = set(); page = 1; plans = {}
    while True:
        r = fp.call(dict(hotelNo=",".join(map(str, nos)), checkinDate=d.isoformat(), checkoutDate=nd.isoformat(),
                         roomNum=1, searchPattern=1, hits=30, page=page, sort="+roomCharge", **ppl))
        if r is None: return None, None
        for h in r.get("hotels", []):
            for part in (h if isinstance(h, list) else [h]):
                if "hotelBasicInfo" in part: seen.add(part["hotelBasicInfo"]["hotelNo"])
        for no, v in fp.cheapest_two_meal(r).items():
            if no not in best or v < best[no]: best[no] = v
        if page >= (r.get("pagingInfo") or {}).get("pageCount", 1): break
        page += 1
    return best, seen


out = {"dates": [d.isoformat() for d in DATES], "single": {}, "family": {}}
t0 = time.time(); c0 = fp.STAT["calls"]
# ① 大人1名と大人2名（同じ時刻にくらべる）
for meal, grp in ((2, [h for h in sample if MEAL.get(h["area"], 2) == 2]), (1, [h for h in sample if MEAL.get(h["area"], 2) == 1])):
    nos = [h["no"] for h in grp]
    for d in DATES:
        for i in range(0, len(nos), 15):
            g = nos[i:i + 15]
            b1, s1 = query(g, d, meal, adultNum=1)
            b2, s2 = query(g, d, meal, adultNum=2)
            for no in g:
                o = out["single"].setdefault(str(no), {"meal": meal, "d": {}})
                o["d"][d.isoformat()] = {"p1": (b1 or {}).get(no), "room1": no in (s1 or set()), "p2": (b2 or {}).get(no), "room2": no in (s2 or set())}
# ② 家族（旅館＝2食の宿で、大人2名の料金が出た宿から8軒）
cand = [no for no, o in out["single"].items() if o["meal"] == 2 and sum(1 for v in o["d"].values() if v["p2"]) >= 2][:8]
PAT = {"大人2": dict(adultNum=2), "大人2+小学生1": dict(adultNum=2, upClassNum=1), "大人2+小学生2": dict(adultNum=2, upClassNum=1, lowClassNum=1),
       "大人2+幼児1（食事・布団あり）": dict(adultNum=2, infantWithMBNum=1), "大人2+幼児1（添い寝・食事なし）": dict(adultNum=2, infantWithoutMBNum=1),
       "大人2+小学生1+幼児1（添い寝）": dict(adultNum=2, upClassNum=1, infantWithoutMBNum=1)}
for d in (DATES[0], DATES[1]):
    for k, ppl in PAT.items():
        b, s = query([int(x) for x in cand], d, 2, **ppl)
        for no in cand:
            out["family"].setdefault(no, {}).setdefault(d.isoformat(), {})[k] = {"p": (b or {}).get(int(no)), "room": int(no) in (s or set())}
out["calls"] = fp.STAT["calls"] - c0; out["sec"] = round(time.time() - t0)
os.makedirs(f"{DATA}/research", exist_ok=True)
json.dump(out, open(f"{DATA}/research/people_probe_2026-12-16.json", "w"), ensure_ascii=False, indent=1)

# ログには集計だけ（料金は出さない）
for meal, nm in ((2, "1泊2食の宿"), (1, "1泊朝食の宿")):
    hs = [o for o in out["single"].values() if o["meal"] == meal]
    a1 = sum(1 for o in hs if any(v["p1"] for v in o["d"].values()))
    r1 = sum(1 for o in hs if any(v["room1"] for v in o["d"].values()))
    a2 = sum(1 for o in hs if any(v["p2"] for v in o["d"].values()))
    print(f"{nm} {len(hs)}軒：大人1名で食事の条件に合うプランがある {a1}軒／大人1名で何か空いている {r1}軒／大人2名で料金が出た {a2}軒（4日のどれか）")
print(f"家族の確認 {len(cand)}軒・{len(PAT)}通り／API {out['calls']}回・{out['sec']}秒")
