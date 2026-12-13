"""Rebuild the loader comparison from the saved daily simulations."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "figures" / "loader_impact"
TRUCKS = range(4, 21)
STYLES = {1: ("#166399", "o", "-"), 2: ("#c2530b", "s", "--"),
          3: ("#14734b", "^", "-.")}


def read_scenarios():
    selected = {}
    with (ROOT / "data/synthetic/scenario_summary.csv").open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if tuple(float(row[k]) for k in ("unload_points", "external_scale_load",
                                             "road_delay_percent")) != (2, 0, 0):
                continue
            key = int(row["number_of_trucks"]), int(row["number_of_loaders"])
            if key in selected:
                raise ValueError(f"Duplicate scenario {key}")
            selected[key] = row
    if set(selected) != {(n, l) for n in TRUCKS for l in STYLES}:
        raise ValueError("Expected 17 truck counts × 3 loader counts")
    return selected


def plot(rows, field, name, ylabel, detail=False):
    fig = plt.figure(figsize=(8.6, 5.8 if detail else 4.5))
    ax = fig.add_subplot()
    fig.subplots_adjust(left=.115, right=.975, top=.88, bottom=.135 if detail else .17)
    for count, (color, marker, style) in STYLES.items():
        ax.plot(TRUCKS, [float(rows[n, count][field]) for n in TRUCKS],
                marker=marker, linestyle=style, color=color, lw=1.8, ms=5,
                label=f"{count} " + ("механізм" if count == 1 else "механізми"))
    ax.set(xlabel="Кількість автомобілів, од.", ylabel=ylabel, xticks=list(TRUCKS),
           xlim=(3.6, 20.4), ylim=(0, 120) if detail else (1500, 5500))
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.01), ncol=3, frameon=False)
    axes = [ax]
    if detail:
        small = ax.inset_axes([.09, .53, .45, .37])
        for line in ax.lines[1:]:
            small.plot(*line.get_data(), color=line.get_color(), marker=line.get_marker(),
                       ls=line.get_linestyle(), ms=3.6, lw=1.4)
        small.set_title("2 і 3 механізми, хв", fontsize=10)
        small.set(xticks=list(range(4, 21, 2)), ylim=(0, None), xlim=(3.6, 20.4))
        small.tick_params(labelsize=9)
        axes.append(small)
    for panel in axes:
        panel.grid(color="#d7dee2", lw=.65)
        panel.set_axisbelow(True)
        panel.spines[["right", "top"]].set_visible(False)
        panel.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",")))
    for extension in ("png", "svg"):
        fig.savefig(OUT / f"{name}.{extension}", dpi=360, metadata={"Date": None})
    plt.close(fig)


if __name__ == "__main__":
    plt.rcParams.update({"font.size": 11, "svg.hashsalt": "loaders"})
    data = read_scenarios()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "scenarios.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[4, 1]))
        writer.writeheader()
        writer.writerows(data[k] for k in sorted(data))
    plot(data, "total_tons", "tonnage", "Добовий обсяг перевалки, т")
    plot(data, "avg_wait_loader", "waiting", "Середній час очікування на навантаження, хв", True)
