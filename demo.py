"""Generate reproducible synthetic case histories without using customer data."""
import numpy as np, pandas as pd
from pathlib import Path

DOMAINS={
"healthcare":("Claim","coverage verification","coding discrepancy","Request records","Review coding"),
"commerce":("Order","delivery delay","faulty item","Trace parcel","Replace item"),
"it_service":("Incident","login timeout","network outage","Reset session","Escalate outage"),
"banking":("Inquiry","payment pending","card dispute","Trace payment","Investigate charge"),
"sales":("Lead","pricing question","integration request","Send quote","Schedule demo"),
"maintenance":("Machine","sensor drift","bearing vibration","Calibrate sensor","Inspect bearing")}
def generate():
    rng=np.random.default_rng(42)
    for domain,(unit,one,two,a,b) in DOMAINS.items():
        rows=[]
        for i in range(100):
            start=pd.Timestamp("2025-01-01")+pd.Timedelta(hours=i*8)
            issue=rng.choice([one,two])
            for j,stage in enumerate(["Opened","Assigned","Follow-up"]):
                wait=int(rng.integers(1,24))+24*j
                risk=rng.uniform()
                action=rng.choice([a,b],p=[.8,.2] if issue==one else [.25,.75])
                outcome="Delayed" if risk+.006*wait+rng.normal(0,.15)>.72 else "On time"
                rows.append(dict(entity_id=f"{unit}-{i:04d}",observed=start+pd.Timedelta(hours=wait),
                    event=stage,channel=rng.choice(["Portal","Phone","Partner"],p=[.65,.33,.02]),
                    elapsed=wait,severity=round(risk,3) if rng.random()>.05 else None,
                    remarks=f"{unit} {stage.lower()} for {issue}, reference check {rng.choice(['pending','requested','in progress'])}",
                    historical_action=action if i<90 else None,outcome=outcome if i<90 else None))
        pd.DataFrame(rows).to_csv(Path("sample_data")/f"demo_{domain}.csv",index=False)
if __name__=="__main__":
    generate()
