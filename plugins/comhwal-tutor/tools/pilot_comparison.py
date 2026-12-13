"""Descriptive paired pilot evidence, not psychometric equivalence or causal impact."""
def compare(state):
    started=state.get("pilot_started",{})
    records={m["id"]:m for m in state.get("mock_history",[]) if m["id"] in started.values()}
    pre=records.get(started.get("pilot-pre"))
    post=records.get(started.get("pilot-post"))
    out=dict(pre_started="pilot-pre" in started,post_started="pilot-post" in started,
             pre_finished=pre is not None,post_finished=post is not None,
             comparable=False,official_readiness=False,
             note="공개된 자체 제작 문항의 기술적 비교. 난이도 동등성·인과 효과·합격 가능성은 검증하지 않음.")
    if not pre or not post:
        return out
    if any(pre.get(k)!=post.get(k) for k in ("grade","edition","form_version","total")):
        return dict(out,reason="form-mismatch")
    if pre["answered"]!=pre["total"] or post["answered"]!=post["total"]:
        return dict(out,reason="incomplete-form")
    a={r["concept"]:r for r in pre["concept_evidence"]}
    b={r["concept"]:r for r in post["concept_evidence"]}
    if set(a)!=set(b) or len(a)!=pre["total"]:
        return dict(out,reason="concept-mismatch")
    changes={k:sum((bool(a[c]["passed"]),bool(b[c]["passed"]))==v for c in a)
             for k,v in {"improved":(False,True),"regressed":(True,False),
                         "both_correct":(True,True),"both_incorrect":(False,False)}.items()}
    return dict(out,comparable=True,baseline_correct=pre["correct"],post_correct=post["correct"],
                total=pre["total"],delta_percentage_points=round(100*(post["correct"]-pre["correct"])/pre["total"],2),
                attempts_between=post["attempts_at_start"]-pre["attempts_at_start"],
                baseline_prior_attempts=pre["attempts_at_start"],concept_changes=changes)
