"""Local synthetic/static preflight evidence; not a release or native gate."""
import argparse
import ast
import json
import platform
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PLUGIN=ROOT/"plugins/comhwal-tutor"
sys.path[:0]=[str(PLUGIN/"tools"),str(ROOT/"benchmarks")]
from runtime_guard import fingerprint,verify
from bank_audit import run as audit_bank
from function_scope_audit import run as audit_functions
from teaching_support import concept_hints,practical_hints
from guide_coaching import registry as coaching
from practical_exam import FULL_BLUEPRINT,FULL_SLOT_ALTERNATIVES
import excel_practice as xp
import access_lab as al


def report():
    versions=verify()
    bank=audit_bank()
    functions=audit_functions()
    function_summary={g:{k:v for k,v in row.items() if k!="sample_evidence"}
                      for g,row in functions["grades"].items()}
    knowledge=PLUGIN/"knowledge"
    guides=[c for name in ("excel-guides.json","access-guides.json")
            for c in json.loads((knowledge/name).read_text(encoding="utf-8"))]
    expected={t:set(map(str,xp.variants(t))) for t in xp.TOPICS}
    expected.update({t:set(map(str,v)) for t,v in al.TOPIC_VARIANTS.items()})
    practical=practical_hints()
    if {t:set(v) for t,v in practical.items()}!=expected:
        raise ValueError("Incomplete practical hint coverage")
    if any(len(levels)!=3 for variants in practical.values() for levels in variants.values()):
        raise ValueError("Invalid practical hint stages")
    guide_map=coaching()
    if set(guide_map)!={c["id"] for c in guides}:
        raise ValueError("Incomplete guide coaching")
    for card in guides:
        if [r["check"] for r in guide_map[card["id"]]]!=card["checks"]:
            raise ValueError("Guide checklist mismatch")
    def read(path):
        return path.read_text(encoding="utf-8")
    def size(path):
        return len(read(path).encode("utf-8"))
    core=sum(size(knowledge/n) for n in ("runtime.md","pedagogy.md"))
    ref=size(knowledge/"runtime-reference.md")
    prompt={p.parent.name:dict(core_entry_bytes=core+size(p),
                               with_reference_bytes=core+size(p)+ref)
            for p in sorted((PLUGIN/"skills").glob("*/SKILL.md"))}
    if not prompt or any(v["core_entry_bytes"]>=7000 or v["with_reference_bytes"]>=11000 for v in prompt.values()):
        raise ValueError("Prompt size regression")
    tree=ast.parse(read(PLUGIN/"tools/mcp_server.py"))
    tools=sorted(n.name for n in ast.walk(tree) if isinstance(n,ast.FunctionDef)
                 and any(isinstance(d,ast.Call) and isinstance(d.func,ast.Attribute)
                         and d.func.attr=="tool" for d in n.decorator_list))
    manifest=json.loads(read(PLUGIN/".claude-plugin/plugin.json"))
    return dict(schema=1,scope="static-and-runtime-dependency-inventory",
                source_fingerprint=fingerprint(),python=platform.python_version(),
                platform=sys.platform,plugin_version=manifest["version"],
                pinned_runtime_packages=len(versions),mcp_tools=tools,
                curriculum=dict(concepts=bank["concepts"],theory_questions=bank["total"],
                    calculated_answer_checks=bank["calculated_answer_checks"],
                    internal_matrix_rows=bank["internal_matrix_rows"],
                    internal_matrix_topics=bank["internal_matrix_topics"],
                    excel_variants=sum(len(xp.variants(t)) for t in xp.TOPICS),
                    portable_sql_variants=sum(map(len,al.TOPIC_VARIANTS.values())),
                    native_guides=len(guides),
                    theory_hints=sum(map(len,concept_hints().values())),
                    practical_hints=sum(len(levels) for v in practical.values() for levels in v.values()),
                    guide_coaching=sum(map(len,guide_map.values()))),
                diagnostic_scope=bank["diagnostic_scope"],
                feedback_annotated_questions=bank["feedback_counts"],
                practical_full_excel_pools={str(g):{f"{section}/{topic}":len(variants)
                    for section,topic,variants in blueprint} for g,blueprint in FULL_BLUEPRINT.items()},
                practical_full_excel_alternate_pools={str(g):{
                    f"{section}/{topic}":{candidate:len(variants) for candidate,variants in FULL_SLOT_ALTERNATIVES[(section,topic)]}
                    for section,topic,_ in blueprint if (section,topic) in FULL_SLOT_ALTERNATIVES}
                    for g,blueprint in FULL_BLUEPRINT.items()},
                prompt_bytes=prompt,static_inventory_passed=True,
                candidate_function_inventory=dict(source=functions["source"],official_pdf_byte_match=False,
                    edition_2027_verified=False,grades=function_summary),
                actual_model_calls=0,actual_tokens_measured=False,
                actual_learner_data_used=False,
                native_office_verified=False,claude_verified=False,
                official_scope_verified=False,release_ready=False,
                note="Static and pinned-runtime evidence only. CI job logs separately establish test and setup results.")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    result=json.dumps(report(),ensure_ascii=True,indent=2)+"\n"
    if args.output:
        # Never silently overwrite an existing report.
        with args.output.open("x",encoding="utf-8") as handle:
            handle.write(result)
    print(result,end="")
