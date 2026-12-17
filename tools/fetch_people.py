"""人数別の料金（1名・家族）を取る（2026/12/17）。

- 条件：one＝大人1名／f1＝大人2＋小学生1／f2＝大人2＋小学生2。1室・食事の条件はエリアと同じ（1泊2食 or 1泊朝食）
- 範囲：今日から60日。各日付は3日に1回取り直す（楽天の「表示する料金は少なくとも週1回取り直す」を満たす）
- その人数のプランが出る宿（has）だけを取る。出ない宿は、週1回（木曜）に2日だけ確かめ直す
- 置き場所：非公開の yasumibi-data/people/{one,f1,f2}/{area}.json。各日付の最新だけ（履歴はためない）
- ログには集計だけ（料金は出さない。yasumibi-build は公開リポジトリ）

環境変数：RAKUTEN_APP_ID / RAKUTEN_ACCESS_KEY（GitHub Secrets）、YB_AREAS（空＝全部）、YB_BUDGET_MIN（時間切れで保存して終える）
"""
import os, sys, json, time, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_prices as fp
from common import DATA, MEAL

COND = {"one": dict(adultNum=1), "f1": dict(adultNum=2, upClassNum=1), "f2": dict(adultNum=2, upClassNum=1, lowClassNum=1)}
LABEL = {"one": "大人1名", "f1": "大人2名＋小学生1名", "f2": "大人2名＋小学生2名"}
DAYS = int(os.environ.get("YB_PPL_DAYS", "60"))
EVERY = 3
CHECK_WD = 3          # 木曜：プランが出ない宿を確かめ直す
JST = datetime.timezone(datetime.timedelta(hours=9))
PDIR = f"{DATA}/people"


def due(d, today, last):
    if not last: return True
    try: age = (today - datetime.date.fromisoformat(last[:10])).days
    except Exception: return True
    return age >= EVERY or d.toordinal() % EVERY == today.toordinal() % EVERY


def sample_dates(today):
    """確かめ用の2日：この先2〜3週間の水曜と土曜"""
    out = []
    for wd in (2, 5):
        d = today + datetime.timedelta(days=14)
        while d.weekday() != wd: d += datetime.timedelta(days=1)
        out.append(d)
    return out


def run(ck, area, nos, today, seed):
    f = f"{PDIR}/{ck}/{area}.json"
    pr = json.load(open(f)) if os.path.exists(f) else {}
    meal = MEAL.get(area, 2)
    if pr.get("meal", meal) != meal: pr = {}
    fp.MEAL_NOW["v"] = meal; fp.PPL["v"] = COND[ck]
    hotels = pr.setdefault("hotels", {}); fetched = pr.setdefault("fetched", {})
    nos_s = {str(n) for n in nos}
    if "has" in pr: has = [n for n in nos if str(n) in set(pr["has"])]
    elif seed is not None: has = [n for n in nos if n in seed]
    else: has = list(nos)
    first_known = set(pr.get("known", []))
    new = [n for n in nos if str(n) not in first_known and "known" in pr]   # 新しく足した宿は、確かめの対象に入れる
    keep = today.isoformat(); end = today + datetime.timedelta(days=DAYS - 1)
    for k in [k for k in fetched if k < keep or k > end.isoformat()]: fetched.pop(k)
    for no in list(hotels):
        if no not in nos_s: hotels.pop(no); continue
        for k in [k for k in hotels[no] if k < keep or k > end.isoformat()]: hotels[no].pop(k)
    # 確かめ直し：プランが出ていない宿（木曜・新しい宿・はじめての回）
    others = [n for n in nos if n not in has]
    chk = others if (today.weekday() == CHECK_WD or "has_checked" not in pr) else [n for n in new if n not in has]
    found = []
    if chk:
        for d in sample_dates(today):
            got = fp.fetch_date(chk, d)
            found += [n for n, v in got.items() if v and n not in found]
        has += found
        pr["has_checked"] = today.isoformat()
    calls0 = fp.STAT["calls"]; cut = False; done = 0
    d = today
    while d <= end:
        if fp.out_of_time(): cut = True; break
        ds = d.isoformat()
        tg = has if due(d, today, fetched.get(ds, "")) else [n for n in found if n in has]
        if tg:
            got = fp.fetch_date(tg, d)
            for no, v in got.items():
                if v: hotels.setdefault(str(no), {})[ds] = v
                elif str(no) in hotels: hotels[str(no)].pop(ds, None)
            if tg is has and len(got) == len(tg): fetched[ds] = datetime.datetime.now(JST).strftime("%Y-%m-%dT%H:%M"); done += 1
        d += datetime.timedelta(days=1)
    # 60日のどこにも料金が出なかった宿は、has から外す（次の木曜に確かめ直す）。時間切れの回は外さない
    if not cut and len(fetched) >= DAYS - 2:
        has = [n for n in has if hotels.get(str(n))]
    for no in [k for k, v in hotels.items() if not v]: hotels.pop(no)
    pr["has"] = sorted(str(n) for n in has); pr["known"] = sorted(nos_s)
    pr["asof"] = f"{today.year}年{today.month}月{today.day}日"; pr["asof_date"] = today.isoformat()
    pr["meal"] = meal; pr["people"] = ck
    pr["condition"] = f"{LABEL[ck]}・1室・{'1泊2食付き' if meal == 2 else '1泊朝食付き'}プランの最安値（合計・税込）"
    pr["source"] = "楽天トラベル 空室検索API（VacantHotelSearch）"
    os.makedirs(os.path.dirname(f), exist_ok=True)
    json.dump(pr, open(f, "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"[{area} {ck}] プランが出る宿 {len(has)}/{len(nos)}軒（確かめ {len(chk)}軒→{len(found)}軒）／取った日 {done}／API {fp.STAT['calls'] - calls0}回" + ("／時間切れ" if cut else ""), flush=True)
    return not cut


def main():
    if not fp.APP_ID or not fp.ACCESS_KEY: raise SystemExit("RAKUTEN_APP_ID / RAKUTEN_ACCESS_KEY が設定されていません")
    today = datetime.datetime.now(JST).date()
    by = fp.hotels_by_area()
    want = [a for a in (os.environ.get("YB_AREAS") or ",".join(by)).split(",") if a in by]
    seed = {}
    try:
        cnt = json.load(open(f"{DATA}/research/proto/counts.json"))   # 12/17 の試作で数えた「プランが出た宿」を最初の has に使う
        for a, v in cnt.items():
            for ck in COND:
                if ck in v: seed[(a, ck)] = set(v[ck])
    except Exception:
        pass
    for area in want:
        for ck in COND:
            if fp.out_of_time(): break
            run(ck, area, by[area], today, seed.get((area, ck)))
    print(f"API 合計 {fp.STAT['calls']}回・{(time.time() - fp.T0) / 60:.1f}分", flush=True)


if __name__ == "__main__":
    main()
