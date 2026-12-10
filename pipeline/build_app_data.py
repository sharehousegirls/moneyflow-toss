"""웹 앱이 읽는 데이터 파일을 만든다.
- data/kenfrench/ind12.json → web/data/ind12.json (연간 업종)
- data/kenfrench/*.json + data/fred/vix.json → web/data/quant.json (월별 퀀트 신호)

실행: python pipeline/build_app_data.py  (kenfrench.py 다음에 실행)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "kenfrench" / "ind12.json"
DST = ROOT / "web" / "data" / "ind12.json"

# Ken French 12개 업종 정의를 한국어로 옮긴 이름과 설명
NAMES = {
    "NoDur": ("생활필수품", "식품·담배·의류·장난감 등 비내구 소비재"),
    "Durbl": ("내구소비재", "자동차·TV·가구·가전"),
    "Manuf": ("제조업", "기계·트럭·항공기·종이·인쇄"),
    "Enrgy": ("에너지", "석유·가스·석탄"),
    "Chems": ("화학", "화학 및 관련 제품"),
    "BusEq": ("IT·전자장비", "컴퓨터·소프트웨어·전자장비"),
    "Telcm": ("통신·방송", "전화·TV 전송"),
    "Utils": ("유틸리티", "전기·가스·수도"),
    "Shops": ("유통·서비스", "도소매·일부 서비스"),
    "Hlth": ("헬스케어", "의료·의료기기·제약"),
    "Money": ("금융", "은행·보험·증권"),
    "Other": ("기타", "광업·건설·운송·호텔·엔터테인먼트 등"),
}


KF = ROOT / "data" / "kenfrench"
QDST = ROOT / "web" / "data" / "quant.json"

# 앱 키 → (데이터셋, 열 이름, 설명). 모두 시가총액가중 월별 수익률.
SIGNALS = {
    "lowPER": ("ep", "Hi 20", "PER 하위 20% (이익 대비 싼 주식)"),
    "highPER": ("ep", "Lo 20", "PER 상위 20% (이익 대비 비싼 주식, 흑자 기업만)"),
    "lowPBR": ("value", "Hi 20", "PBR 하위 20% (장부가 대비 싼 주식)"),
    "highPBR": ("value", "Lo 20", "PBR 상위 20% (장부가 대비 비싼 주식)"),
    "highROE": ("op", "Hi 20", "수익성 상위 20% (영업이익 ÷ 자기자본)"),
    "lowROE": ("op", "Lo 20", "수익성 하위 20%"),
    "small": ("size", "Lo 20", "시가총액 하위 20% (소형주)"),
    "large": ("size", "Hi 20", "시가총액 상위 20% (대형주)"),
    "momUp": ("momentum", "Hi PRIOR", "직전 12개월(최근 1개월 제외) 상승률 상위 10%"),
    "momDown": ("momentum", "Lo PRIOR", "직전 12개월 상승률 하위 10%"),
    "lowInv": ("inv", "Lo 20", "자산 증가율 하위 20% (보수적 투자 기업)"),
    "highInv": ("inv", "Hi 20", "자산 증가율 상위 20% (공격적 투자 기업)"),
}


def load(name):
    return json.loads((KF / f"{name}.json").read_text(encoding="utf-8"))["sections"]


def vw_monthly(secs):
    """시가총액가중 월별 구간을 찾는다 (제목 표기가 파일마다 조금씩 달라서 패턴으로 찾음)."""
    for t, v in secs.items():
        if v.get("months") and "Value Weight" in t and "Equal" not in t:
            return v
    raise KeyError("시가총액가중 월별 구간 없음: " + ", ".join(secs))


def build_quant():
    fac = next(v for v in load("factors").values() if v.get("months") and "RF" in v["columns"])
    months = sorted(fac["months"])
    ci = {c: i for i, c in enumerate(fac["columns"])}
    rf = [fac["months"][m][ci["RF"]] for m in months]
    mkt = [round(fac["months"][m][ci["Mkt-RF"]] + fac["months"][m][ci["RF"]], 6) for m in months]

    def series(sec, col):
        j = sec["columns"].index(col)
        return [sec["months"].get(m, [None] * (j + 1))[j] for m in months]

    sig, desc, first = {}, {}, {}
    cache = {}
    for key, (ds, col, txt) in SIGNALS.items():
        sec = cache.setdefault(ds, vw_monthly(load(ds)))
        sig[key] = series(sec, col)
        desc[key] = txt
        first[key] = next(m for m, v in zip(months, sig[key]) if v is not None)
    ind = vw_monthly(load("ind12"))
    inds = {c: series(ind, c) for c in ind["columns"]}

    rvs = next(iter(load("rv").values()))["months"]
    vix_path = ROOT / "data" / "fred" / "vix.json"
    vix = json.loads(vix_path.read_text(encoding="utf-8"))["months"] if vix_path.exists() else {}
    fear, vix_from = [], None
    for m in months:
        if m in vix:
            fear.append(vix[m])
            vix_from = vix_from or m
        else:
            v = rvs.get(m)
            fear.append(round(v[0] * 100, 1) if v else None)

    out = {
        "source": "Kenneth R. French Data Library (월별 시가총액가중 포트폴리오, 팩터, 일별 시장 수익률) · FRED VIXCLS",
        "retrieved": json.loads((KF / "factors.json").read_text(encoding="utf-8"))["retrieved"],
        "start": months[0], "end": months[-1],
        "note": "fear: 공포지수. VIX가 있는 달은 VIX 월평균, 그 이전은 일별 시장 수익률로 계산한 실현 변동성(연율, %)으로 대체.",
        "vixFrom": vix_from,
        "mkt": mkt, "rf": rf, "fear": fear,
        "sig": sig, "desc": desc, "first": first,
        "ind": inds,
    }
    rnd = lambda a: [None if x is None else round(x, 5) for x in a]
    out["mkt"], out["rf"] = rnd(mkt), rnd(rf)
    out["sig"] = {k: rnd(v) for k, v in sig.items()}
    out["ind"] = {k: rnd(v) for k, v in inds.items()}
    QDST.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[완료] {QDST.relative_to(ROOT)}: {months[0]}–{months[-1]}, 신호 {len(sig)}개, VIX {vix_from or '없음'}부터")


def main():
    d = json.loads(SRC.read_text(encoding="utf-8"))
    sec = d["sections"]
    ret = sec["Average Value Weighted Returns -- Annual"]
    beme = sec["Sum of BE / Sum of ME"]
    keys = ret["columns"]
    assert keys == beme["columns"], "업종 순서가 다름"
    out = {
        "source": d["source"] + " — 12 Industry Portfolios",
        "url": d["url"],
        "retrieved": d["retrieved"],
        "note": "ret: 시가총액가중 연간 수익률(달력 연도). beme: 업종 전체 장부가/시가 (해당 연도 6월 포트폴리오 구성용, 직전 회계연도 장부가 ÷ 직전 12월 시가).",
        "keys": keys,
        "names": {k: NAMES[k][0] for k in keys},
        "desc": {k: NAMES[k][1] for k in keys},
        "ret": ret["years"],
        "beme": beme["years"],
    }
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"[완료] {DST.relative_to(ROOT)}: {min(out['ret'])}–{max(out['ret'])}, {len(keys)}개 업종")
    build_quant()


if __name__ == "__main__":
    main()
