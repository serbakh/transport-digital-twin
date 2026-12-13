"""Спільний вплив зовнішнього навантаження вагової та дорожніх затримок."""
import csv
from plot_style import ROOT, TRUCKS, configure, plt, save
from matplotlib.colors import LinearSegmentedColormap, CenteredNorm


OUT = ROOT / "figures/joint_conditions"

SCALE = (0, 5, 50)
ROAD = (0, 5, 15, 30)
PLAN = 4000


def read_data():
    """Добір 204 сценаріїв за двох мехлопат і двох точок розвантаження."""
    data = {}
    with (ROOT / "data/synthetic/scenario_summary.csv").open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["number_of_loaders"] != "2" or row["unload_points"] != "2":
                continue
            # Ключ містить чисельність парку, заданий рівень зовнішнього навантаження
            # і верхню межу випадкової дорожньої затримки. Обидва відсотки є вхідними параметрами.
            key = tuple(int(row[k]) for k in ("number_of_trucks", "external_scale_load", "road_delay_percent"))
            if key in data:
                raise ValueError(f"Duplicate scenario {key}")
            data[key] = float(row["total_tons"])
    # Перевіряємо наявність кожного поєднання з 17 × 3 × 4 можливих.
    if set(data) != {(n, s, r) for n in TRUCKS for s in SCALE for r in ROAD}:
        raise ValueError("Expected the full 17 x 3 x 4 scenario grid")
    return data


def differences(data):
    """Відхилення тоннажу від базових умов за однакового розміру парку."""
    fig, axes = plt.subplots(3, 1, figsize=(9, 8.2), sharex=True, sharey=True)
    fig.subplots_adjust(left=.115, right=.97, bottom=.08, top=.875, hspace=.36)
    for ax, s in zip(axes, SCALE):
        ax.set_title(f"Задане зовнішнє навантаження вагової {s} %", loc="left", fontsize=11, weight="bold")
        ax.grid(True)
        ax.set_axisbelow(True)
        ax.axhline(0, color="#657380", lw=1)
        for r in ROAD:
            # База для кожного n своя. Віднімаємо тоннаж без обох зовнішніх впливів.
            # Від’ємне значення означає меншу перевалку в дослідженому прогоні.
            y = [data[n, s, r] - data[n, 0, 0] for n in TRUCKS]
            ax.plot(TRUCKS, y, lw=1.65, ms=4,
                    label=f"{r} %")
        ax.set(xticks=list(TRUCKS), xlim=(3.7, 20.3), ylim=(-590, 120), yticks=range(-500, 101, 100))
        ax.tick_params(labelsize=9.5)
        ax.spines[["right", "top"]].set_visible(False)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=4,
               title="Верхня межа додаткової дорожньої затримки", frameon=False)
    axes[-1].set_xlabel("Кількість автомобілів, од.")
    fig.supylabel("Зміна добового тоннажу порівняно з базовими умовами, т", x=.012, fontsize=11)
    save(fig, "tonnage_change")


def plan_grid(data):
    """Порівняння дев’яти й десяти автомобілів відносно плану 4000 т."""
    fig, axes = plt.subplots(2, 1, figsize=(7.8, 5.85))
    fig.subplots_adjust(left=.165, right=.965, top=.84, bottom=.095, hspace=.45)
    cmap = LinearSegmentedColormap.from_list("margin", ["#b33917", "#fffaf3", "#006b72"])
    # Симетрична шкала з центром у нулі однакова на обох панелях.
    # Однаковому відхиленню в тоннах відповідає однаковий колір.
    span = max(abs(data[n, s, r] - PLAN) for n in (9, 10) for s in SCALE for r in ROAD)
    for ax, n in zip(axes, (9, 10)):
        # Рядки задають рівень навантаження вагової, стовпці задають межу затримки.
        # У клітинці показано різницю між змодельованим тоннажем і добовим планом.
        matrix = [[round(data[n, s, r] - PLAN, 1) for r in ROAD] for s in SCALE]
        ax.imshow(matrix, cmap=cmap, norm=CenteredNorm(halfrange=span), aspect="auto")
        ax.set_title(f"{n} автомобілів", loc="left", weight="bold", fontsize=12)
        ax.set_xticks(range(4), [f"{r} %" for r in ROAD])
        ax.set_yticks(range(3), [f"{s} %" for s in SCALE])
        ax.tick_params(length=0, pad=6)
        ax.spines[:].set_visible(False)
        for i, row in enumerate(matrix):
            for j, v in enumerate(row):
                ax.text(j, i, f"{v:+.1f}".replace(".", ",").replace("-", "−"),
                        ha="center", va="center", weight="bold", fontsize=13,
                        color="white" if abs(v) > .63 * span else "#152e38")
    fig.suptitle("Відхилення від плану (4 000 т на добу)", fontsize=14, weight="bold", y=.987)
    fig.text(.5, .925, "«+» перевищення плану, т       «−» недовиконання плану, т", ha="center")
    fig.supylabel("Задане зовнішнє навантаження вагової", fontsize=11, x=.022)
    fig.supxlabel("Верхня межа додаткової дорожньої затримки", fontsize=11, y=.01)
    save(fig, "plan_margin")


if __name__ == "__main__":
    configure()
    OUT.mkdir(parents=True, exist_ok=True)
    data = read_data()
    with (OUT / "scenarios.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["number_of_trucks", "number_of_loaders", "unload_points", "external_scale_load",
                         "road_delay_percent", "total_tons", "baseline_tons", "change_tons", "margin_4000_tons"])
        # У таблиці зберігаємо обидві бази порівняння, щоб можна було перевірити
        # кожну точку графіка й кожну клітинку теплової карти.
        for (n, s, r), q in sorted(data.items()):
            base = data[n, 0, 0]
            writer.writerow([n, 2, 2, s, r, q, base, round(q - base, 1), round(q - PLAN, 1)])
    differences(data)
    plan_grid(data)

