"""SEC EDGAR 재무 데이터로 투자자별 기준에 맞는 미국 상장사 리스트를 만든다 → web/data/stocks.json

- API 키 없음. SEC 공정 접근 규칙: 초당 10회 이하, 연락처가 담긴 User-Agent 필수.
- frames API(한 개념·한 기간에 대한 전 상장사 값)를 써서 수백 번 호출로 횡단면 전체를 받는다.
  https://www.sec.gov/search-filings/edgar-application-programming-interfaces
- 주가 데이터는 쓰지 않는다. 시가총액 대신 10-K 표지의 유동주식 시가(EntityPublicFloat)를 근사치로 쓴다.
  그래서 PER·PBR은 '근사 PER'(유동주식 시가 ÷ 순이익)이다. 화면에도 그렇게 표시한다.

실행: SEC_CONTACT="이름 email@example.com" python pipeline/edgar.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DST = ROOT / "web" / "data" / "stocks.json"
UA = os.environ.get("SEC_CONTACT") or "moneyflow-toss github.com/sharehousegirls/moneyflow-toss"
FRAMES = "https://data.sec.gov/api/xbrl/frames/{tax}/{tag}/{unit}/{period}.json"
TICKERS = "https://www.sec.gov/files/company_tickers_exchange.json"
EXCHANGES = {"NYSE", "Nasdaq"}
TOP = 20

# 지표 → (단위, 기간 종류, 후보 태그들). 앞 태그를 우선 쓰고 없으면 다음 태그로 채운다.
#  기간 종류: "D" = 회계연도 동안(CY2024), "I" = 연말 시점(CY2024Q4I), "F" = 상반기 말 시점(CY2024Q2I, 유동주식 시가)
METRICS = {
    "ni": ("USD", "D", ["us-gaap/NetIncomeLoss", "us-gaap/ProfitLoss"]),
    "rev": ("USD", "D", ["us-gaap/Revenues", "us-gaap/RevenueFromContractWithCustomerExcludingAssessedTax", "us-gaap/SalesRevenueNet"]),
    "opi": ("USD", "D", ["us-gaap/OperatingIncomeLoss"]),
    "eps": ("USD-per-shares", "D", ["us-gaap/EarningsPerShareDiluted", "us-gaap/EarningsPerShareBasic"]),
    "div": ("USD", "D", ["us-gaap/PaymentsOfDividendsCommonStock", "us-gaap/PaymentsOfDividends"]),
    "eq": ("USD", "I", ["us-gaap/StockholdersEquity", "us-gaap/StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]),
    "liab": ("USD", "I", ["us-gaap/Liabilities"]),
    "le": ("USD", "I", ["us-gaap/LiabilitiesAndStockholdersEquity"]),
    "ca": ("USD", "I", ["us-gaap/AssetsCurrent"]),
    "cl": ("USD", "I", ["us-gaap/LiabilitiesCurrent"]),
    "flt": ("USD", "F", ["dei/EntityPublicFloat"]),
}


def get_json(url: str, tries: int = 4):
    for i in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                time.sleep(0.15)  # 초당 10회 제한보다 여유 있게
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (429, 503) and i < tries - 1:
                time.sleep(2 ** i * 2)
                continue
            raise
        except urllib.error.URLError:
            if i < tries - 1:
                time.sleep(2 ** i * 2)
                continue
            raise


def period(kind: str, y: int) -> str:
    return {"D": f"CY{y}", "I": f"CY{y}Q4I", "F": f"CY{y}Q2I"}[kind]


def frame(tag: str, unit: str, per: str, fetch=get_json) -> dict:
    tax, name = tag.split("/")
    j = fetch(FRAMES.format(tax=tax, tag=name, unit=unit, period=per))
    out = {}
    for row in (j or {}).get("data", []):
        out.setdefault(int(row["cik"]), (row["val"], row.get("entityName", "")))
    return out


def collect(years, fetch=get_json):
    """{지표: {연도: {cik: 값}}}, {cik: 회사명}"""
    data, names = {}, {}
    for key, (unit, kind, tags) in METRICS.items():
        data[key] = {}
        for y in years:
            merged = {}
            for tag in tags:
                for cik, (v, nm) in frame(tag, unit, period(kind, y), fetch).items():
                    if cik not in merged:
                        merged[cik] = v
                        names.setdefault(cik, nm)
            data[key][y] = merged
        print(f"  {key}: " + ", ".join(f"{y}:{len(data[key][y])}" for y in years), flush=True)
    # 부채 총계가 없으면 (부채+자본) − 자본으로 채움
    for y in years:
        for cik, le in data["le"][y].items():
            if cik not in data["liab"][y] and cik in data["eq"][y]:
                data["liab"][y][cik] = le - data["eq"][y][cik]
    return data, names


def latest_year(fetch=get_json, today=None) -> int:
    y0 = (today or dt.date.today()).year - 1
    for y in range(y0, y0 - 4, -1):
        if len(frame("us-gaap/NetIncomeLoss", "USD", f"CY{y}", fetch)) >= 3000:
            return y
    return y0 - 1


def g(d, key, y, cik):
    return d[key].get(y, {}).get(cik)


def screen(d, Y: int, universe: dict) -> dict:
    """universe: {cik: (ticker, name)}. 반환: {투자자: [항목...]}"""
    res = {"buffett": [], "graham": [], "lynch": [], "oneil": []}
    for cik, (tk, nm) in universe.items():
        flt = g(d, "flt", Y, cik)
        eq, liab, ni = g(d, "eq", Y, cik), g(d, "liab", Y, cik), g(d, "ni", Y, cik)
        if not flt or not eq or eq <= 0 or ni is None:
            continue
        de = liab / eq if liab is not None else None
        per = flt / ni if ni > 0 else None
        pbr = flt / eq
        base = {"t": tk, "n": nm}

        # 버핏: 5년 연속 ROE 15%+, 영업이익률 15%+, 부채/자본 1 이하, 5년 전보다 이익 증가, 유동시총 100억 달러+
        roes = []
        for y in range(Y - 4, Y + 1):
            e, n = g(d, "eq", y, cik), g(d, "ni", y, cik)
            roes.append(n / e if e and e > 0 and n is not None else None)
        rev, opi, ni5 = g(d, "rev", Y, cik), g(d, "opi", Y, cik), g(d, "ni", Y - 5, cik)
        if (None not in roes and min(roes) >= 0.15 and rev and opi is not None and opi / rev >= 0.15
                and de is not None and de <= 1.0 and ni5 is not None and ni > ni5 and flt >= 10e9):
            res["buffett"].append({**base, "roe5": sum(roes) / 5, "opm": opi / rev, "de": de, "s": sum(roes) / 5})

        # 그레이엄(방어적 투자자): 매출 10억 달러+, 유동비율 2+, 10년 연속 흑자, 10년 연속 배당,
        #   최근 3년 평균 EPS가 10년 전 3년 평균의 1.33배+, 근사 PER 15 이하, PER×PBR 22.5 이하
        ca, cl = g(d, "ca", Y, cik), g(d, "cl", Y, cik)
        nis = [g(d, "ni", y, cik) for y in range(Y - 9, Y + 1)]
        divs = [g(d, "div", y, cik) for y in range(Y - 9, Y + 1)]
        e_new = [g(d, "eps", y, cik) for y in range(Y - 2, Y + 1)]
        e_old = [g(d, "eps", y, cik) for y in range(Y - 9, Y - 6)]
        if (rev and rev >= 1e9 and ca and cl and ca / cl >= 2 and None not in nis and min(nis) > 0
                and None not in divs and min(divs) > 0 and None not in e_new + e_old and sum(e_old) > 0
                and sum(e_new) >= 1.33 * sum(e_old) and per and per <= 15 and per * pbr <= 22.5):
            res["graham"].append({**base, "per": per, "pbr": pbr, "cr": ca / cl, "s": -per})

        # 린치: 5년 EPS 연평균 성장 15~30%, 부채/자본 1 이하, PEG(근사 PER ÷ 성장률%) 1 이하, 유동시총 3억 달러+
        e0, e5 = g(d, "eps", Y, cik), g(d, "eps", Y - 5, cik)
        if e0 and e5 and e5 > 0 and e0 > 0 and per and flt >= 3e8 and de is not None and de <= 1.0:
            gr = (e0 / e5) ** (1 / 5) - 1
            if 0.15 <= gr <= 0.30:
                peg = per / (gr * 100)
                if peg <= 1:
                    res["lynch"].append({**base, "gr": gr, "per": per, "peg": peg, "s": -peg})

        # 오닐(CAN SLIM의 C·A): 최근 3년 연속 EPS 25%+ 증가, ROE 17%+, 유동시총 3억 달러+
        es = [g(d, "eps", y, cik) for y in range(Y - 3, Y + 1)]
        if None not in es and es[0] > 0 and flt >= 3e8 and ni / eq >= 0.17:
            ups = [es[i + 1] / es[i] - 1 if es[i] > 0 else -1 for i in range(3)]
            if min(ups) >= 0.25:
                gr3 = (es[3] / es[0]) ** (1 / 3) - 1
                res["oneil"].append({**base, "gr3": gr3, "roe": ni / eq, "s": gr3})
    out = {}
    for k, v in res.items():
        v.sort(key=lambda x: x["s"], reverse=True)
        out[k] = {"count": len(v), "items": [{kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in x.items() if kk != "s"} for x in v[:TOP]]}
    return out


CRITERIA = {
    "buffett": ["최근 5년 매년 ROE 15% 이상", "영업이익률 15% 이상", "부채/자본 1 이하", "순이익이 5년 전보다 증가", "유동주식 시가 100억 달러 이상(대형 우량주)"],
    "graham": ["매출 10억 달러 이상", "유동비율 2 이상", "10년 연속 흑자", "10년 연속 배당", "최근 3년 평균 EPS가 10년 전보다 33% 이상 증가", "근사 PER 15 이하", "근사 PER × PBR 22.5 이하"],
    "lynch": ["5년 EPS 연평균 성장 15~30%", "부채/자본 1 이하", "근사 PEG(PER ÷ 성장률) 1 이하", "유동주식 시가 3억 달러 이상"],
    "oneil": ["최근 3년 연속 EPS 25% 이상 증가", "ROE 17% 이상", "유동주식 시가 3억 달러 이상", "주가 조건(신고가·상대강도)은 주가 데이터가 없어 빠짐"],
}
NO_LIST = {
    "livermore": "리버모어는 기업 재무가 아니라 가격 흐름만 보고 매매했어요. 주가 데이터가 필요해서 무료 버전에서는 기업 리스트를 만들지 않아요.",
    "dalio": "달리오는 개별 기업을 고르지 않고 주식·채권·금 같은 자산군에 위험을 나눠 담아요. 그래서 기업 리스트 대신 자산 배분을 보여줘요.",
}


def main():
    print(f"User-Agent: {UA}")
    tick = get_json(TICKERS)
    f = tick["fields"]
    universe = {}
    for row in tick["data"]:
        r = dict(zip(f, row))
        if r.get("exchange") in EXCHANGES and r["cik"] not in universe:
            universe[int(r["cik"])] = (r["ticker"], r["name"])
    Y = latest_year()
    print(f"기준 연도 CY{Y}, 상장사 {len(universe)}곳")
    d, _ = collect(list(range(Y - 10, Y + 1)))
    lists = screen(d, Y, universe)
    for k, v in lists.items():
        print(f"[완료] {k}: {v['count']}곳 통과")
    out = {
        "source": "SEC EDGAR XBRL frames API (data.sec.gov)",
        "retrieved": dt.date.today().isoformat(),
        "asof": Y,
        "note": "재무는 회계연도 기준. PER·PBR은 주가 대신 10-K 표지의 유동주식 시가(public float)로 계산한 근사치. 현재 NYSE·Nasdaq 상장사만 대상. 교육용 예시이며 매수 추천이 아님.",
        "criteria": CRITERIA,
        "nolist": NO_LIST,
        "lists": lists,
    }
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"→ {DST.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
