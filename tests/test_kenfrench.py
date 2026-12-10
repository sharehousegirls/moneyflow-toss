"""Ken French CSV 파서 테스트 (네트워크 없이 실행). 실행: python -m pytest tests  또는  python tests/test_kenfrench.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
from kenfrench import parse_csv  # noqa: E402

# 실제 파일 구조를 흉내 낸 짧은 예시 (숫자는 테스트용)
SAMPLE = """This file was created by CMPT_IND_RETS using the 202510 CRSP database.
It contains value- and equal-weighted returns for 12 industry portfolios.

  Average Value Weighted Returns -- Monthly
,NoDur,Durbl,Other
192607,   1.45,  15.55,   2.10
192608,   3.97,   3.68,  -0.50

  Average Equal Weighted Returns -- Monthly
,NoDur,Durbl,Other
192607,   1.00,   2.00,   3.00

  Average Value Weighted Returns -- Annual
,NoDur,Durbl,Other
  1927,  25.00, -10.50, -99.99
  1928,   5.00,  40.00,  12.30

  Average Equal Weighted Returns -- Annual
,NoDur,Durbl,Other
  1927,  20.00,   1.00,   2.00

  Sum of BE / Sum of ME
,NoDur,Durbl,Other
  1926,   0.27,   0.13,   0.61
"""

FACTORS = """This file was created by CMPT_ME_BEME_RETS using the 202510 CRSP database.

,Mkt-RF,SMB,HML,RF
192607,    2.89,   -2.55,   -2.39,    0.22

 Annual Factors: January-December
,Mkt-RF,SMB,HML,RF
  1927,   29.47,   -2.04,   -3.67,    3.12
"""


def test_annual_only():
    s = parse_csv(SAMPLE)
    assert set(s) == {"Average Value Weighted Returns -- Annual", "Average Equal Weighted Returns -- Annual", "Sum of BE / Sum of ME"}
    assert s["Sum of BE / Sum of ME"]["years"]["1926"] == [0.27, 0.13, 0.61]  # 비율은 나누지 않음
    vw = s["Average Value Weighted Returns -- Annual"]
    assert vw["columns"] == ["NoDur", "Durbl", "Other"]
    assert vw["years"]["1927"] == [0.25, -0.105, None]  # -99.99 → 결측
    assert vw["years"]["1928"][2] == 0.123


def test_factor_file():
    s = parse_csv(FACTORS)
    assert list(s) == ["Annual Factors: January-December"]
    assert s["Annual Factors: January-December"]["years"]["1927"][0] == 0.2947


if __name__ == "__main__":
    test_annual_only()
    test_factor_file()
    print("OK")
