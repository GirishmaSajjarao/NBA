from pathlib import Path
import pandas as pd, numpy as np


def generate():
    root = Path("sample_data")
    root.mkdir(exist_ok=True)
    rng = np.random.default_rng(42)
    n = 144
    x = rng.normal(size=n)
    zone = rng.choice(["West", "East", "North"], n)
    a = pd.DataFrame(
        dict(
            record_id=range(n),
            signal=x,
            zone=zone,
            outcome=np.where(
                x + (zone == "East") * 0.65 + rng.normal(0, 0.3, n) > 0,
                "Above",
                "Below",
            ),
        )
    )
    a.loc[138:, "outcome"] = None
    b = a.assign(outcome=3 * x + rng.normal(0, 0.4, n))
    b.loc[138:, "outcome"] = None
    c = pd.DataFrame(
        dict(
            narrative=[
                "Check was not completed today",
                "Check was completed on time",
                "Review is still pending",
            ]
            * 48,
            outcome=["open", "done", "waiting"] * 48,
        )
    )
    c.loc[140:, "outcome"] = None
    d = pd.DataFrame(
        [
            (
                f"E{i}",
                str(pd.Timestamp("2025-01-01") + pd.Timedelta(days=j)),
                ["start", "inspect", "finish"][(i + j) % 3],
            )
            for j in range(24)
            for i in range(6)
        ],
        columns=["entity_id", "observed", "event"],
    )
    e = a.head(30).copy()
    e.loc[2:5, "signal"] = None
    e.loc[0, "zone"] = " east "
    e = pd.concat([e, e.iloc[:4]])
    f = pd.DataFrame({"serial": [f"X{i}" for i in range(30)], "fixed": ["only"] * 30})
    g = pd.DataFrame({"zone": ["New", "West"], "signal": [1.0, -1.0]})
    for key, df in zip(
        [
            "A_classification",
            "B_regression",
            "C_text",
            "D_history",
            "E_mixed",
            "F_no_target",
            "G_unseen",
            "H_small",
            "I_single",
        ],
        [a, b, c, d, e, f, g, a.head(6), a.assign(outcome="only")],
    ):
        df.to_csv(root / (key + ".csv"), index=False)
    with pd.ExcelWriter(root / "J_workbook.xlsx") as w:
        a.to_excel(w, sheet_name="Examples", index=False)
        d.to_excel(w, sheet_name="History", index=False)


if __name__ == "__main__":
    generate()
