"""Добовий обсяг перевалки та середній виробіток одного автомобіля."""
import csv
from decimal import Decimal, ROUND_HALF_UP

from plot_style import ROOT, TRUCKS, TRUCK_LABEL, COLORS, configure, plt, save


def read_base():
    """Відбір базових сценаріїв для парку від 4 до 20 автомобілів."""
    data = {}
    with (ROOT / "data/synthetic/scenario_summary.csv").open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            # Фіксуємо дві мехлопати й дві точки розвантаження. Сторонній потік
            # на ваговій та додаткова дорожня затримка відсутні. Змінюється лише розмір парку.
            if tuple(int(row[k]) for k in ("number_of_loaders", "unload_points",
                                           "external_scale_load", "road_delay_percent")) != (2, 2, 0, 0):
                continue
            n = int(row["number_of_trucks"])
            if n in data:
                raise ValueError(f"Duplicate fleet size {n}")
            data[n] = Decimal(row["total_tons"])
    if set(data) != set(TRUCKS):
        raise ValueError("Missing or unexpected fleet size")
    return data


def per_truck(q, n):
    """Середній добовий тоннаж на один залучений автомобіль."""
    # Ділимо загальний тоннаж q на всі n автомобілів, включно з тими,
    # які частину доби очікували. Decimal дає змогу округлити результат
    # до сотих за правилом округлення половини вгору.
    return (q / n).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def main():
    configure()
    data = read_base()
    target = ROOT / "figures/fleet.csv"
    target.parent.mkdir(exist_ok=True)
    with target.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["number_of_trucks", "number_of_loaders", "unload_points",
                         "external_scale_load", "road_delay_percent", "total_tons",
                         "daily_tons_per_truck"])
        for n in TRUCKS:
            writer.writerow([n, 2, 2, 0, 0, data[n], per_truck(data[n], n)])

    fig, axes = plt.subplots(2, 1, figsize=(8.6, 6.1), sharex=True)
    fig.subplots_adjust(hspace=.36)
    # Спільна вісь кількості машин дає змогу зіставити обсяг перевалки
    # з виробітком на один автомобіль. Вертикальні шкали мають різні одиниці.
    panels = [
        ("Добовий обсяг перевалки", [data[n] for n in TRUCKS], "т/добу", (1500, 5700)),
        ("Середня продуктивність одного автомобіля", [per_truck(data[n], n) for n in TRUCKS],
         "т/добу на автомобіль", (200, 550)),
    ]
    for i, (title, values, unit, limits) in enumerate(panels):
        ax = axes[i]
        ax.set_title(title, loc="left", fontsize=12, weight="bold")
        ax.set(ylabel=unit, ylim=limits, xticks=list(TRUCKS), xlim=(3.6, 20.5))
        ax.grid(True)
        ax.plot(TRUCKS, values, color=COLORS[i], marker=("o", "s")[i])
        # Виділяємо початок ділянки насичення та найбільший парк у вибірці.
        # Числа стосуються окремих добових прогонів.
        for n in (12, 20):
            value = values[n - TRUCKS.start]
            ax.scatter(n, value, s=65, color=COLORS[i], edgecolor="white", zorder=4)
            ax.annotate(str(value).replace(".", ","), (n, value),
                        xytext=(0, 18 if i else 10), textcoords="offset points", weight="bold",
                        ha="center" if n == 12 else "right", color=COLORS[i],
                        bbox=dict(facecolor="white", alpha=.92, edgecolor="none", pad=1))
    axes[-1].set_xlabel(TRUCK_LABEL)
    save(fig, "fleet_productivity")


if __name__ == "__main__":
    main()
