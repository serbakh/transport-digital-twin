"""Rebuild the loader comparison from the saved daily simulations."""
import csv
from plot_style import ROOT, TRUCKS, configure, plt, save, truck_axes

OUT = ROOT / "figures" / "loader_impact"
LOADERS = (1, 2, 3)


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
    if set(selected) != {(n, l) for n in TRUCKS for l in LOADERS}:
        raise ValueError("Expected 17 truck counts × 3 loader counts")
    return selected


def plot(rows, field, name, ylabel, detail=False):
    fig = plt.figure(figsize=(8.6, 5.8 if detail else 4.5))
    ax = fig.add_subplot()
    fig.subplots_adjust(left=.115, right=.975, top=.88, bottom=.135 if detail else .17)
    for count in LOADERS:
        ax.plot(TRUCKS, [float(rows[n, count][field]) for n in TRUCKS],
                label=f"{count} " + ("механізм" if count == 1 else "механізми"))
    truck_axes(ax, ylabel)
    ax.set_ylim((0, 120) if detail else (1500, 5500))
    if detail:
        small = ax.inset_axes([.09, .53, .45, .37])
        for line in ax.lines[1:]:
            small.plot(*line.get_data(), color=line.get_color(), marker=line.get_marker(),
                       ls=line.get_linestyle(), ms=3.6, lw=1.4)
        small.set_title("2 і 3 механізми, хв", fontsize=10)
        small.set(xticks=list(range(4, 21, 2)), ylim=(0, None), xlim=(3.6, 20.4))
        small.tick_params(labelsize=9)
        small.grid(True)
    save(fig, OUT / name)


if __name__ == "__main__":
    configure()
    data = read_scenarios()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "scenarios.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[4, 1]))
        writer.writeheader()
        writer.writerows(data[k] for k in sorted(data))
    plot(data, "total_tons", "tonnage", "Добовий обсяг перевалки, т")
    plot(data, "avg_wait_loader", "waiting", "Середній час очікування на навантаження, хв", True)
