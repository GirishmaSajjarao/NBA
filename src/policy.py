"""Rank manually authorized options. Associations never override eligibility."""
import pandas as pd

def rank(row, label, policies, history, action, outcome, desired, context=None):
    if context and context in history and context in row:
        history=history.loc[history[context].astype(str)==str(row[context])]
    result=[]
    for p in policies:
        field=p.get("field")
        eligible=p["label"]==label and (not field or (field in row and pd.notna(row[field]) and str(row[field])==p["equals"]))
        reason="eligible" if eligible else "forecast or field mismatch"
        if not p.get("enabled",True):eligible=False;reason="disabled"
        if p.get("budget") is not None and (p.get("cost") is None or p["cost"]>p["budget"]):
            eligible=False
            reason="cost missing or above budget"
        matches=history.loc[history[action].astype(str)==p["name"],outcome].dropna()
        n=len(matches)
        success=int((matches.astype(str)==desired).sum())
        interval=None
        if n:
            from statsmodels.stats.proportion import proportion_confint
            interval=list(map(float,proportion_confint(success,n,method="wilson")))
        utility=None
        if n>=10 and p.get("benefit") is not None and p.get("cost") is not None:
            utility=(success/n)*p["benefit"]-p["cost"]
        result.append(dict(required_label=p["label"],requirement=field,equals=p.get("equals"),budget=p.get("budget"),context=str(row.get(context)) if context else None,rate_interval_95=interval,reason=reason,scenario_utility=utility,cost=p.get("cost"),benefit=p.get("benefit"),name=p["name"],step=p["step"],eligible=bool(eligible),support=n,
            observed=success,rate=success/n if n else None,priority=p["order"]))
    eligible=[a for a in result if a["eligible"]]
    use_value=bool(eligible) and all(a["scenario_utility"] is not None for a in eligible)
    for a in result:a["basis"]="scenario utility" if use_value else "historical rate"
    return sorted(result,key=lambda a:(not a["eligible"],a["priority"],-(a["scenario_utility"] if use_value and a["scenario_utility"] is not None else (a["rate"] if a["support"]>=10 else -1))))

def apply(s,x,records):
    cfg=s.get("policy_config")
    if not cfg or not s.get("policies") or "model" not in s:
        return
    m=s["model"]
    history=s["raw"].loc[m["reference"].index]
    cache={}
    fields=sorted({p["field"] for p in s["policies"] if p["field"]})
    if cfg.get("context"):fields.append(cfg["context"])
    for (_,row),r in zip(x.iterrows(),records):
        label=r["ml_predicted_action"]
        key=(label,tuple(str(row.get(c)) if pd.notna(row.get(c)) else None for c in fields))
        if key not in cache:
            cache[key]=rank(row,label,s["policies"],history,**cfg)
        options=cache[key]
        eligible=[a for a in options if a["eligible"]]
        r.update(eligibility=options,alternatives=eligible[1:],requires_human_review=True)
        if eligible:
            best=eligible[0]
            r.update(recommended_action=best["name"],next_step=best["step"],priority="Normal",
                rationale=f"Approved for forecast {label}. Operator order first, then {best['basis']} where support reaches 10, otherwise list order. {best['observed']} of {best['support']} historical outcomes matched {cfg['desired']}.")
            r["limitations"].append("Unadjusted action associations are not causal or expected benefits.")
        else:
            r.update(recommended_action="Review forecast",next_step="No authorized option matched.",rationale="Restrictions or forecast label excluded every defined option.")
