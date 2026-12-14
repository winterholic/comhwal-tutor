"""Developer-only synthetic replay; no learner file access or production model switch."""
import argparse
from datetime import date, datetime, time, timedelta, timezone
from importlib.metadata import version
import json
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"plugins/comhwal-tutor/tools"))
from review_schedule import update

FSRS_VERSION="6.3.4"
# Illustrative, unfitted BKT parameters; not a mastery certification threshold.
INITIAL, LEARN, SLIP, GUESS=0.20,0.15,0.10,0.25


def bkt_predict(p):
    return p*(1-SLIP)+(1-p)*GUESS


def bkt_update(p,correct):
    known=(1-SLIP) if correct else SLIP
    unknown=GUESS if correct else 1-GUESS
    posterior=p*known/(p*known+(1-p)*unknown)
    return posterior+(1-posterior)*LEARN


def scenarios():
    # (day offset, item, observed correctness, hints)
    return {
        "steady":[(0,"a",True,0),(1,"b",True,0),(4,"a",True,0),(11,"b",True,0),(25,"a",True,0)],
        "lapse":[(0,"a",True,0),(1,"b",True,0),(4,"a",True,0),(30,"a",False,0),(31,"b",False,0),(32,"a",True,0)],
        "hinted":[(0,"a",False,0),(0,"a",True,1),(1,"b",True,1),(2,"a",True,0),(3,"b",True,0),(7,"a",True,0)],
        "repetition":[(0,"a",True,0),(0,"a",True,0),(0,"a",True,0),(1,"a",True,0),(2,"b",False,0),(3,"a",True,0)],
        "transfer":[(0,"a",True,0),(2,"b",False,0),(3,"c",False,0),(4,"a",True,0),(8,"b",True,0),(15,"d",False,0)],
    }


def score(rows,key):
    # Same independent, previously observed item subset for all predictors.
    pairs=[(r[key],int(r["correct"])) for r in rows if r["eligible"] and r.get(key) is not None]
    if not pairs:
        return {"n":0,"brier":None,"log_loss":None}
    return {"n":len(pairs),"brier":round(sum((p-y)**2 for p,y in pairs)/len(pairs),6),
            "log_loss":round(-sum(y*math.log(max(1e-9,p))+(1-y)*math.log(max(1e-9,1-p)) for p,y in pairs)/len(pairs),6)}


def replay(with_fsrs=False):
    if with_fsrs:
        if version("fsrs")!=FSRS_VERSION:
            raise ValueError("Use the reviewed candidate FSRS version")
        from fsrs import Card,Rating,Scheduler
        scheduler=Scheduler(desired_retention=0.9,learning_steps=(),relearning_steps=(),
                            maximum_interval=30,enable_fuzzing=False)
    all_rows=[]
    summaries=[]
    for name,events in scenarios().items():
        state={}
        p=INITIAL
        successes=failures=0
        seen=set()
        concept_days=set()
        cards={}
        rows=[]
        for index,(offset,item,correct,hints) in enumerate(events):
            day=date(2026,1,1)+timedelta(days=offset)
            # Synthetic day-level timestamp, not an invented real review duration.
            now=datetime.combine(day,time(3),tzinfo=timezone.utc)
            independent=hints==0
            eligible=independent and item in seen and (item,day) not in concept_days
            row={"day":day.isoformat(),"item":item,"correct":correct,"hints":hints,
                 "eligible":eligible,"bkt":bkt_predict(p),
                 "beta_reference":(successes+1)/(successes+failures+2),"fsrs":None}
            if with_fsrs and item in cards:
                row["fsrs"]=scheduler.get_card_retrievability(cards[item],current_datetime=now)
            update(state,item,correct,hints,day.isoformat())
            # First independent item/day only. Do not convert hints to Hard or Easy.
            if independent and (item,day) not in concept_days:
                p=bkt_update(p,correct)
                successes+=int(correct)
                failures+=int(not correct)
                seen.add(item)
                concept_days.add((item,day))
                if with_fsrs:
                    card=cards.get(item)
                    if card is None:
                        card=Card(card_id=len(cards)+1,due=now)
                    card,_=scheduler.review_card(card,Rating.Good if correct else Rating.Again,
                                                 review_datetime=now)
                    cards[item]=card
            row.update(heuristic_due=state["due"],heuristic_sample_mastered=state["mastered"])
            if with_fsrs and item in cards:
                row["fsrs_due"]=cards[item].due.isoformat()
            rows.append(row)
        all_rows.extend(rows)
        summaries.append({"scenario":name,"rows":rows,"bkt_next_correct":round(bkt_predict(p),6),
                          "heuristic_due":state["due"]})
    return {"synthetic_only":True,"production_changed":False,"learning_efficacy_verified":False,
            "fsrs_executed":with_fsrs,"fsrs_version_candidate":FSRS_VERSION,
            "scoring_scope":"unhinted repeated item, first observation per item/day; pre-response predictions",
            "metrics":{k:score(all_rows,k) for k in ("bkt","beta_reference","fsrs")},
            "scenarios":summaries}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fsrs",action="store_true",help="Explicit opt-in in separate reviewed environment")
    args=parser.parse_args()
    print(json.dumps(replay(args.fsrs),ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
