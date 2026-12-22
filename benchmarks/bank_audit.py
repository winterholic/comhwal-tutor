"""Offline bank consistency audit; not a semantic or official-exam certification."""
import json,unicodedata
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"plugins/comhwal-tutor/knowledge"

def norm(s):
    return " ".join(unicodedata.normalize("NFKC",s).casefold().split())

def load(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))

def run():
    baseline=load("concepts.json")
    expansion=load("theory-expansion-concepts.json")
    detail=load("theory-detail-concepts.json")
    cards={c["id"]:c for c in baseline+expansion+detail}
    if len(cards)!=len(baseline)+len(expansion)+len(detail):
        raise ValueError("Duplicate concept ID")
    hints=load("concept-hints.json")["hints"]
    if set(hints)!=set(cards):
        raise ValueError("Incomplete concept hint coverage")
    for cid,levels in hints.items():
        if not isinstance(levels,list) or len(levels)!=3 or any(not isinstance(v,str) or not v.strip() or len(v)>240 for v in levels) or len({norm(v) for v in levels})!=3:
            raise ValueError("Invalid concept hints: "+cid)
    curriculum=load("curriculum.json")
    editions={e["id"] for e in curriculum["editions"]}
    ids=set()
    prompts=set()
    pairs=defaultdict(list)
    counts={}
    items=[]
    application=defaultdict(set)
    expanded=defaultdict(Counter)
    contrast=defaultdict(Counter)
    coverage=Counter()
    detail_study=defaultdict(Counter)
    detail_assessment=Counter()
    feedback_counts=Counter()
    for name in ("quiz.json","assessment.json","pilot-assessment.json","application-quiz.json","theory-expansion-quiz.json","theory-contrast-quiz.json","coverage-assessment.json","theory-detail-quiz.json","detail-assessment.json","revision-2027-quiz.json","full-assessment-extra.json"):
        rows=load(name)
        counts[name]=len(rows)
        items.extend(rows)
        for q in rows:
            if q["id"] in ids or norm(q["question"]) in prompts:
                raise ValueError("Duplicate ID or normalized question: "+q["id"])
            ids.add(q["id"])
            prompts.add(norm(q["question"]))
            if q["concept"] not in cards or q["topic"]!=cards[q["concept"]]["topic"]:
                raise ValueError("Invalid concept mapping: "+q["id"])
            if any(not isinstance(q[k],str) or not q[k].strip() for k in ("question","explanation")):
                raise ValueError("Empty question/explanation: "+q["id"])
            choices=q["choices"]
            if len(choices)!=4 or any(not isinstance(x,str) or not x.strip() for x in choices) or len({norm(x) for x in choices})!=4:
                raise ValueError("Invalid choices: "+q["id"])
            if type(q["answer"]) is not int or not 1<=q["answer"]<=4:
                raise ValueError("Invalid answer index: "+q["id"])
            scope=set(q.get("editions",editions))
            if not scope or not scope<=set(cards[q["concept"]].get("editions",editions)):
                raise ValueError("Edition mismatch: "+q["id"])
            if name=="application-quiz.json":
                if q.get("difficulty") not in ("applied","reasoning") or q["difficulty"] in application[q["concept"]]:
                    raise ValueError("Invalid application tier: "+q["id"])
                application[q["concept"]].add(q["difficulty"])
            if name=="theory-expansion-quiz.json":
                expanded[q["concept"]][q.get("difficulty")]+=1
            if name=="theory-contrast-quiz.json":
                contrast[q["concept"]][q.get("difficulty")]+=1
                if q.get("difficulty") not in ("applied","reasoning") or "choice_feedback" not in q:
                    raise ValueError("Missing contrast feedback: "+q["id"])
            required=(name=="theory-detail-quiz.json" and q.get("difficulty")=="reasoning") or name=="full-assessment-extra.json"
            if required and "choice_feedback" not in q:
                raise ValueError("Missing selected distractor feedback: "+q["id"])
            if "choice_feedback" in q:
                feedback=q["choice_feedback"]
                if not isinstance(feedback,list) or len(feedback)!=4 or feedback[q["answer"]-1] is not None:
                    raise ValueError("Invalid feedback alignment: "+q["id"])
                feedback_counts[name]+=1
                wrong=[v for i,v in enumerate(feedback,1) if i!=q["answer"]]
                if any(not isinstance(v,dict) or set(v)!={"code","note"} or not isinstance(v["code"],str) or not v["code"].startswith(q["concept"]+".") or not isinstance(v["note"],str) or not v["note"].strip() for v in wrong) or len({v["code"] for v in wrong})!=3:
                    raise ValueError("Invalid contrast distractor: "+q["id"])
            if name=="theory-detail-quiz.json":
                detail_study[q["concept"]][q.get("difficulty")]+=1
            if name in ("coverage-assessment.json","detail-assessment.json"):
                (coverage if name=="coverage-assessment.json" else detail_assessment)[q["concept"]]+=1
                if scope!=set(cards[q["concept"]].get("editions",editions)) or q.get("study_priority")!=cards[q["concept"]].get("study_priority","core"):
                    raise ValueError("Coverage scope/priority mismatch: "+q["id"])
            if name=="pilot-assessment.json":
                if q.get("form_version")!=2 or not q.get("pair_skill"):
                    raise ValueError("Pilot version/skill missing: "+q["id"])
                pairs[q["concept"]].append(q)
    detail_ids={c["id"] for c in detail}
    original_ids={c["id"] for c in baseline+expansion}
    if set(detail_study)!=detail_ids or any(v!={"basic":1,"applied":1,"reasoning":1} for v in detail_study.values()):
        raise ValueError("Incomplete detail study tiers")
    if set(detail_assessment)!=detail_ids or any(n!=1 for n in detail_assessment.values()):
        raise ValueError("Incomplete detail assessment")
    if set(coverage)!=original_ids or any(n!=1 for n in coverage.values()):
        raise ValueError("Incomplete coverage diagnostic")
    expanded_ids={c["id"] for c in expansion}
    if set(contrast)!=original_ids or any(v!=({"applied":1,"reasoning":1} if cid in expanded_ids else {"reasoning":1}) for cid,v in contrast.items()):
        raise ValueError("Incomplete contrast coverage")
    base_ids={c["id"] for c in baseline}
    if set(expanded)!={c["id"] for c in expansion} or any(v!={"basic":2,"applied":1,"reasoning":1} for v in expanded.values()):
        raise ValueError("Incomplete expansion tiers")
    if set(application)!=base_ids or any(v!={"applied","reasoning"} for v in application.values()):
        raise ValueError("Incomplete application coverage")
    if set(pairs)!=base_ids:
        raise ValueError("Incomplete pilot concept coverage")
    for cid,rows in pairs.items():
        if len(rows)!=2 or {q["form"] for q in rows}!={"pilot-pre","pilot-post"} or len({q["pair_skill"] for q in rows})!=1:
            raise ValueError("Invalid pilot pair: "+cid)
        if set(rows[0].get("editions",editions))!=set(rows[1].get("editions",editions)):
            raise ValueError("Pilot edition mismatch: "+cid)
    supplement=load("revision-2027-lessons.json")
    expected={section["id"]:cid for cid,sections in supplement["lessons"].items()
              for section in sections}
    new_rows=[q for q in items if q["id"].startswith("revision27-")]
    if (supplement["edition"]!="2027-2029" or len(expected)!=sum(map(len,supplement["lessons"].values()))
            or len(new_rows)!=len(expected)
            or {q["scope_skill"]:q["concept"] for q in new_rows}!=expected
            or any(q.get("editions")!=["2027-2029"] or q.get("difficulty") not in ("basic","applied","reasoning") for q in new_rows)):
        raise ValueError("2027 supplemental scope mismatch")
    from answer_oracles import verify_answers
    calculated=verify_answers(items)
    # Compare the actual bank pools, not just question counts. Independent and
    # pilot banks are intentionally fixed historical samples, not full coverage.
    study_names=["quiz.json","application-quiz.json","theory-expansion-quiz.json","theory-contrast-quiz.json","theory-detail-quiz.json","revision-2027-quiz.json"]
    study=[q for name in study_names for q in load(name)]
    independent=load("assessment.json")
    full_independent=independent+load("coverage-assessment.json")+load("detail-assessment.json")+load("full-assessment-extra.json")
    diagnostic_scope={}
    topic_grades={t["id"]:set(t["grades"]) for t in curriculum["topics"]}
    for edition in sorted(editions):
        for grade in (1,2):
            eligible={cid for cid,c in cards.items() if grade in topic_grades[c["topic"]]
                      and edition in c.get("editions",editions)}
            def available(bank):
                return {q["concept"] for q in bank if q["concept"] in eligible
                        and edition in q.get("editions",editions)}
            sampled=available(study)
            if sampled!=eligible:
                raise ValueError("Incomplete shared diagnostic pool")
            separate=available(independent)
            full=available(full_independent)
            if full!=eligible:
                raise ValueError("Incomplete full independent diagnostic pool")
            diagnostic_scope[f"{edition}/grade-{grade}"]=dict(
                eligible_concepts=len(eligible),shared_pool_concepts=len(sampled),
                independent_bank_concepts=len(separate),full_independent_pool_concepts=len(full),
                independent_bank_missing=sorted(eligible-separate))
    # Validate internal curriculum coverage, never claim official mapping.
    matrix=load("coverage-matrix.json")
    topics={t["id"]:set(t["grades"]) for t in curriculum["topics"]}
    mapped=defaultdict(set)
    matrix_ids=set()
    for row in matrix["rows"]:
        if row["id"] in matrix_ids:
            raise ValueError("Duplicate coverage row: "+row["id"])
        matrix_ids.add(row["id"])
        topic=row["topic"]
        if topic is None:
            continue
        if topic not in topics or not set(row["grades"])<=topics[topic]:
            raise ValueError("Invalid coverage row: "+row["id"])
        mapped[topic].update(row["grades"])
    if dict(mapped)!=topics:
        raise ValueError("Missing curriculum topic/grade coverage")
    return dict(bank_counts=counts,feedback_counts=dict(feedback_counts),total=len(ids),pilot_pairs=len(pairs),concepts=len(cards),
                calculated_answer_checks=calculated,diagnostic_scope=diagnostic_scope,revision_2027_skills=len(expected),internal_matrix_rows=len(matrix_ids),
                internal_matrix_topics=len(mapped),
                structural_checks_passed=True,concept_hint_count=sum(len(v) for v in hints.values()),semantic_certification=False,
                difficulty_calibrated=False,official_scope_verified=False,model_calls=0)

if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=True,indent=2))
