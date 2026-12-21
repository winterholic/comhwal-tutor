"""Candidate appendix inventory compared against generated formula rubrics.

2023-06 dated 2024-26 externally hosted copy, printed pp. 13–14 and 28.
Not verified byte-for-byte against the official revised PDF. Names only;
no copied exam exercises. 2027 scope remains unverified.
"""
import json,re,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"plugins/comhwal-tutor"
sys.path.insert(0,str(ROOT/"tools"))
import excel_practice as xp

SOURCE="https://www.iyulim.com/builder/board/1754982809_a93e4cdc24f1a9737e8c.pdf"
SHARED={
    "date_time":"DATE DAY DAYS EDATE EOMONTH HOUR MINUTE MONTH NOW SECOND TIME TODAY WEEKDAY WORKDAY YEAR",
    "logic":"AND FALSE IF IFS IFERROR NOT OR TRUE SWITCH",
    "database":"DAVERAGE DCOUNT DCOUNTA DMAX DMIN DSUM",
    "text":"FIND LEFT LEN LOWER MID PROPER RIGHT SEARCH TRIM UPPER",
    "math":"ABS INT MOD POWER RAND RANDBETWEEN ROUND ROUNDDOWN ROUNDUP SUM SUMIF SUMIFS TRUNC",
    "lookup":"CHOOSE COLUMN COLUMNS HLOOKUP INDEX MATCH ROW ROWS VLOOKUP",
    "statistics":"AVERAGE AVERAGEA AVERAGEIF AVERAGEIFS COUNT COUNTA COUNTBLANK COUNTIF COUNTIFS LARGE MAX MAXA MEDIAN MIN MINA MODE.SNGL RANK.EQ SMALL STDEV.S VAR.S",
}
GRADE1_EXTRA={
    "date_time":"DATEVALUE NETWORKDAYS WEEKNUM",
    "database":"DGET DPRODUCT DSTDEV DVAR",
    "text":"CONCAT EXACT FIXED REPLACE REPT SUBSTITUTE TEXT VALUE",
    "math":"EXP FACT MDETERM MINVERSE MMULT PI PRODUCT QUOTIENT SIGN SQRT SUMPRODUCT",
    "finance":"FV NPV PMT PV SLN SYD",
    "lookup":"ADDRESS AREAS INDIRECT LOOKUP OFFSET TRANSPOSE XLOOKUP XMATCH",
    "statistics":"FREQUENCY GEOMEAN HARMEAN PERCENTILE.INC",
    "information":"CELL ISBLANK ISERR ISERROR ISEVEN ISLOGICAL ISNONTEXT ISNUMBER ISODD ISTEXT TYPE",
}

def names(formula):
    # Ignore strings; normalize explicit Excel compatibility prefixes.
    unquoted=re.sub(r'"(?:[^"]|"")*"',"",formula)
    return {n.upper().removeprefix("_XLFN.") for n in re.findall(r'([A-Za-z_][A-Za-z0-9_.]*)\s*\(',unquoted)}

def run():
    curriculum=json.loads((ROOT/"knowledge/curriculum.json").read_text(encoding="utf-8"))
    topics={t["id"]:t["grades"] for t in curriculum["topics"]}
    shared=set(" ".join(SHARED.values()).split())
    candidate={1:shared|set(" ".join(GRADE1_EXTRA.values()).split()),2:shared}
    evidence={1:{},2:{}}
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"fixture.xlsx"
        for topic in xp.TOPICS:
            for v in xp.variants(topic):
                r=xp.build(topic,v,42,path)
                functions=set()
                for c in r["checks"]:
                    if c["kind"]=="formula":
                        # Use the canonical required expression, not all
                        # accepted alternatives, to avoid inflated coverage.
                        functions.update(names(c["accepted"][0]))
                for grade in topics[topic]:
                    for fn in functions:
                        evidence[grade].setdefault(fn,[]).append(xp.item_id(topic,v))
    return dict(source=SOURCE,source_printed_pages=[13,14,28],
        official_pdf_byte_match=False,edition="2024-2026",edition_2027_verified=False,
        scope="function calls in generated formula rubrics; not calculation or exam coverage",
        grades={str(g):dict(candidate_names=len(candidate[g]),
            names_in_candidate_with_sample=len(candidate[g]&evidence[g].keys()),
            missing_candidate_names=sorted(candidate[g]-evidence[g].keys()),
            outside_candidate_names=sorted(evidence[g].keys()-candidate[g]),
            sample_evidence=evidence[g]) for g in (1,2)})

if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
