"""웹 앱이 읽는 작은 데이터 파일을 만든다: data/kenfrench/ind12.json → web/data/ind12.json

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


if __name__ == "__main__":
    main()
