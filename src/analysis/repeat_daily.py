"""Repeated TDT runs for daily recommendations. No writes to training files."""
import ast
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments/daily_reserve"
KEY = ["number_of_trucks", "number_of_loaders", "unload_points",
       "external_scale_load", "road_delay_percent"]
GROUP = ["target_tons", *KEY[3:]]
REPS = 200


def select():
    import joblib
    base = pd.read_csv(ROOT / "data/synthetic/scenario_summary.csv")
    assert len(base) == 1836 and not base.duplicated(KEY).any()
    model = joblib.load(ROOT / "models/total_tons_model.joblib")
    model.n_jobs = 1
    pool = base[KEY].copy()
    pool["forecast"] = model.predict(pool)
    choices = []
    for target in (3000, 4000):
        for margin in range(6):
            eligible = pool[pool.forecast >= target * (1 + margin / 100)]
            selected = eligible.sort_values(KEY).drop_duplicates(KEY[3:])
            assert len(selected) == 12
            choices.append(selected.assign(target_tons=target, margin_pct=margin))
    choices = pd.concat(choices, ignore_index=True)
    ref = pd.read_csv(ROOT / "data/ml/resource_recommendations.csv")
    check = choices[choices.margin_pct == 5].merge(ref, on=["target_tons", *KEY], validate="1:1")
    print(len(check), abs(check.forecast - check.predicted_total_tons).max(), flush=True)
    assert len(check) == 24 and (abs(check.forecast - check.predicted_total_tons) < .05001).all()
    return choices


def init_worker():
    # Original script runs a full sweep and writes files at module level.
    # Execute only its definitions, through run_scenario inclusive.
    global simulate
    path = ROOT / "src/simulation/digital_twin.py"
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    end = next(i for i, n in enumerate(tree.body)
               if isinstance(n, ast.FunctionDef) and n.name == "run_scenario")
    tree.body = tree.body[:end + 1]
    scope = {}
    exec(compile(tree, str(path), "exec"), scope)
    simulate = scope["run_scenario"]


def batch(item):
    number, key = item
    rows = []
    for i in range(REPS):
        seed = 2026121300 + number * REPS + i
        random.seed(seed)
        summary, trips = simulate(**dict(zip(KEY, key)))
        assert len(trips) == summary["total_trips"]
        assert abs(trips.cargo_weight.sum() - summary["total_tons"]) < .05001
        rows.append([*key, seed, summary["total_tons"], summary["total_trips"],
                     summary["average_cycle_time"], summary["avg_wait_unload"]])
    return rows


def main():
    choices = select()
    keys = sorted(set(choices[KEY].itertuples(index=False, name=None)))
    print(len(keys), "unique scenarios", len(keys)*REPS, "runs", flush=True)
    rows = []
    with ProcessPoolExecutor(max_workers=5, initializer=init_worker) as workers:
        for result in workers.map(batch, enumerate(keys)):
            rows.extend(result)
    runs = pd.DataFrame(rows, columns=[*KEY, "seed", "total_tons", "total_trips",
                                       "average_cycle_time", "avg_wait_unload"])
    assert runs.seed.is_unique and len(runs) == len(keys)*REPS
    OUT.mkdir(parents=True, exist_ok=True)
    runs.to_csv(OUT / "runs.csv", index=False)
    choices.to_csv(OUT / "choices.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
