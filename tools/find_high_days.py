"""街のエリアの「ホテルが高い日」を、毎日の料金から見つける（2026/12/15。エンジン③。/takai-hi/<エリア>/ のもと）。

- その夜の宿泊料金＝そのエリアの掲載の宿のうち、その夜に料金が出ている宿の料金の中央値
  （料金はエリアごとの今の基準のまま：街のエリアは1泊朝食付き、ほかは1泊2食付き）
- くらべる夜＝前後3週の同じ曜日（±7・±14・±21日）。祝日・連休・年末年始・GWにかかる夜と、料金が出ている宿が8軒未満の夜は、くらべる夜に使わない
- 倍率＝その夜の宿泊料金 ÷ くらべる夜の宿泊料金の中央値。1.35倍以上を「高い日」
- 祝日・連休・年末年始・GWにかかる夜は「祝日・連休」として別に出す（ふだんの日の高い日と混ぜない）
- その夜に料金が出ている宿が8軒未満の夜は判定しない
- 前後3週がそろわない夜（今日に近い夜・半年先の端）の扱いは EDGE で切りかえる（案を比べるため）
    A：くらべる夜が4夜以上あれば判定（伸ばさない）
    B：足りない側のぶん、反対側を4〜6週先まで伸ばして6夜にそろえる（4夜以上で判定）
    C：6夜そろう夜だけ判定

出力：yasumibi-data/events/high_days.json と high_days.tsv（毎日上書き。料金そのものはためない）
"""
import os, sys, json, statistics, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import AREAS, HOTELS, AREA_JA, PRH, WINDOW_START, WINDOW_END, TODAY, DATA, is_b
import jp_holidays

MIN_HOTELS = 8      # エリアの宿の数・その夜に料金が出ている宿の数
HIGH = 1.35
EDGE = os.environ.get("YB_EDGE", "A")
WD = "月火水木金土日"
D1 = dt.timedelta(days=1)


def nyr(d): return (d.month == 12 and d.day >= 29) or (d.month == 1 and d.day <= 3)
def gw(d): return (d.month == 4 and d.day >= 28) or (d.month == 5 and d.day <= 5)
def special(d):
    """祝日・連休・年末年始・GWにかかる夜（その日か次の日が祝日・年末年始、またはGW）"""
    return bool(jp_holidays.name(d) or jp_holidays.name(d + D1) or nyr(d) or nyr(d + D1) or gw(d))


def city_areas():
    """街のエリア（朝食付きで比べるエリア）のうち、掲載の宿が8軒以上のところ"""
    n = {}
    for h in HOTELS: n[h["area"]] = n.get(h["area"], 0) + 1
    return [a["key"] for a in AREAS if is_b(a["key"]) and n.get(a["key"], 0) >= MIN_HOTELS]


def night_meds(area):
    nos = [str(h["no"]) for h in HOTELS if h["area"] == area]
    out = {}; d = max(TODAY + D1, WINDOW_START)
    while d <= WINDOW_END:
        ps = [int(PRH.get(no, {}).get(d.isoformat(), 0) or 0) for no in nos]
        ps = [p for p in ps if p]
        out[d] = (statistics.median(ps) if ps else 0, len(ps))
        d += D1
    return out


def compare_nights(d, meds, edge=EDGE):
    ok = lambda x: x in meds and meds[x][1] >= MIN_HOTELS and not special(x)
    bef = [d - dt.timedelta(weeks=k) for k in (1, 2, 3) if ok(d - dt.timedelta(weeks=k))]
    aft = [d + dt.timedelta(weeks=k) for k in (1, 2, 3) if ok(d + dt.timedelta(weeks=k))]
    cs = bef + aft
    if edge == "B" and len(cs) < 6:
        # 足りない側のぶんを、反対側に4〜6週先まで伸ばす
        for k in (4, 5, 6):
            if len(cs) >= 6: break
            for x in (d + dt.timedelta(weeks=k), d - dt.timedelta(weeks=k)):
                if len(cs) < 6 and ok(x) and x not in cs: cs.append(x)
    need = 6 if edge == "C" else 4
    return sorted(cs) if len(cs) >= need else None


def judge(area, edge=EDGE):
    """夜ごとの判定 [(d, ratio, n_hotels, n_compare, kind)]。判定しない夜は入れない"""
    meds = night_meds(area); out = []
    for d, (m, n) in meds.items():
        if n < MIN_HOTELS or not m: continue
        cs = compare_nights(d, meds, edge)
        if not cs: continue
        base = statistics.median(meds[x][0] for x in cs)
        out.append((d, m / base, n, len(cs), "祝日・連休" if special(d) else "ふだん"))
    return out


def main():
    rows = []; summary = []
    for a in city_areas():
        js = judge(a)
        hi = [r for r in js if r[1] >= HIGH]
        summary.append(dict(area=a, name=AREA_JA.get(a, a), judged=len(js), high=len([r for r in hi if r[4] == "ふだん"]),
                            high_holiday=len([r for r in hi if r[4] != "ふだん"])))
        for d, r, n, k, kind in hi:
            rows.append(dict(area=a, name=AREA_JA.get(a, a), date=d.isoformat(), wd=WD[d.weekday()], ratio=round(r, 2),
                             hotels=n, compared=k, kind=kind))
    os.makedirs(f"{DATA}/events", exist_ok=True)
    meta = dict(made=TODAY.isoformat(), edge=EDGE, high=HIGH, min_hotels=MIN_HOTELS,
                rule="その夜の宿泊料金（料金が出ている宿の中央値）÷ 前後3週の同じ曜日の宿泊料金の中央値。祝日・連休・年末年始・GWは kind を分ける")
    json.dump(dict(meta=meta, areas=summary, high_days=rows), open(f"{DATA}/events/high_days.json", "w"), ensure_ascii=False, indent=1)
    with open(f"{DATA}/events/high_days.tsv", "w", encoding="utf-8") as f:
        f.write("エリア\t日付\t曜日\t倍率\t料金が出ている宿\tくらべた夜\t種類\n")
        for r in rows: f.write(f'{r["name"]}\t{r["date"]}\t{r["wd"]}\t{r["ratio"]}\t{r["hotels"]}\t{r["compared"]}\t{r["kind"]}\n')
    print("high days", len(rows), "areas", len(summary), "normal", sum(s["high"] for s in summary), "edge", EDGE)


# ページ（/takai-hi/<エリア>/）を作る街：街のエリアだけ・判定できた夜が100以上・ふだんの日の高い日が1日以上（2026/12/15 本人OK）
NOT_CITY = {"onna", "chatan", "miyako", "ishigaki", "imabari", "kurashiki", "kamakura", "izumo", "maihama"}
MIN_JUDGED = 100
LONG = 5   # 5夜以上つづく高い日は「高い時期」


def pages():
    """毎日の high_days.json から、ページを作る街と、いちばん高いかたまり {area: dict(a, b, r, kind)}。ファイルが無ければ空"""
    try: j = json.load(open(f"{DATA}/events/high_days.json"))
    except Exception: return {}
    ok = {x["area"] for x in j["areas"] if x["area"] not in NOT_CITY and x["judged"] >= MIN_JUDGED and x["high"] >= 1}
    out = {}
    for a in ok:
        ds = sorted((dt.date.fromisoformat(r["date"]), r["ratio"]) for r in j["high_days"] if r["area"] == a and r["kind"] == "ふだん")
        st = []
        for d, r in ds:
            if st and (d - st[-1][-1][0]).days <= 1: st[-1].append((d, r))
            else: st.append([(d, r)])
        if not st: continue
        top = max(st, key=lambda s: max(r for _, r in s))
        out[a] = dict(a=top[0][0], b=top[-1][0], r=max(r for _, r in top), kind="高い時期" if len(top) >= LONG else "高い日")
    return out


if __name__ == "__main__":
    main()
