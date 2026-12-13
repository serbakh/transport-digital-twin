"""Графіки добової перевалки та якості прогнозування."""
import pandas as pd

from plot_style import ROOT, TON_LABEL, TRUCKS, configure, plt, save, truck_axes

DATA_PATH = ROOT / "data/synthetic/scenario_summary.csv"
ML_DIR = ROOT / "data/ml"

BASE_NUMBER_OF_LOADERS = 2
BASE_UNLOAD_POINTS = 2
BASE_EXTERNAL_SCALE_LOAD = 0
BASE_ROAD_DELAY_PERCENT = 0



if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Файл із результатами моделювання не знайдено: {DATA_PATH}"
    )

df = pd.read_csv(DATA_PATH)

if df.empty:
    raise ValueError(
        "Файл scenario_summary.csv не містить записів."
    )

required_columns = [
    "number_of_trucks",
    "number_of_loaders",
    "unload_points",
    "external_scale_load",
    "road_delay_percent",
    "total_tons",
    "avg_wait_tare",
    "avg_wait_loader",
    "avg_wait_gross",
    "avg_wait_unload",
    "loader_utilization",
    "scale_utilization",
    "unload_utilization",
]

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        "У наборі даних відсутні обов'язкові стовпці: "
        + ", ".join(missing_columns)
    )

missing_values = int(
    df[required_columns].isna().sum().sum()
)

if missing_values > 0:
    raise ValueError(
        f"У наборі даних виявлено пропуски: {missing_values}"
    )




def scenario_lines(name, series, ylabel, limits, title=None):
    """Перевірка повноти кожної серії перед побудовою графіка."""
    fig, ax = plt.subplots()
    for label, rows, column in series:
        # Після сортування очікуємо рівно по одному рядку на кожний розмір парку.
        # Пропуск або дублікат порушив би зіставність точок різних кривих.
        rows = rows.sort_values("number_of_trucks")
        if rows.number_of_trucks.tolist() != list(TRUCKS):
            raise ValueError(f"{name} {label} requires one row per truck count")
        ax.plot(rows.number_of_trucks, rows[column], label=label)
    ax.set_ylim(*limits)
    truck_axes(ax, ylabel, title)
    save(fig, name)


def simulation_plots():
    """П’ять зіставлень результатів добового моделювання."""
    # У всіх п’яти порівняннях працюють дві мехлопати. Для першого графіка
    # варіюємо кількість точок розвантаження без додаткових зовнішніх впливів.
    loaders = df[df.number_of_loaders == BASE_NUMBER_OF_LOADERS]
    base = loaders[(loaders.external_scale_load == BASE_EXTERNAL_SCALE_LOAD)
                   & (loaders.road_delay_percent == BASE_ROAD_DELAY_PERCENT)]
    # Для зовнішніх впливів фіксуємо дві точки розвантаження. Перетин цих
    # обмежень утворює базову вибірку для графіків очікування та завантаження.
    fixed = loaders[loaders.unload_points == BASE_UNLOAD_POINTS]
    standard = base[base.unload_points == BASE_UNLOAD_POINTS]
    scenario_lines("01_productivity_by_trucks", [
        (label, base[base.unload_points == n], "total_tons")
        for n, label in enumerate(("1 точка розвантаження", "2 точки розвантаження",
                                   "3 точки розвантаження"), 1)
    ], TON_LABEL, (1500, 6000))
    scenario_lines("02_average_waiting_times", [
        ("Тарування", standard, "avg_wait_tare"),
        ("Навантаження", standard, "avg_wait_loader"),
        ("Зважування брутто", standard, "avg_wait_gross"),
        ("Розвантаження", standard, "avg_wait_unload"),
    ], "Середній час очікування, хв", (0, 75))
    scenario_lines("03_resource_utilization", [
        ("Навантажувальні механізми", standard, "loader_utilization"),
        ("Вагова", standard, "scale_utilization"),
        ("Точки розвантаження", standard, "unload_utilization"),
    ], "Завантаження ресурсів, %", (0, 100))
    scenario_lines("04_external_scale_load_effect", [
        (f"{s} %", fixed[(fixed.external_scale_load == s)
                         & (fixed.road_delay_percent == BASE_ROAD_DELAY_PERCENT)], "total_tons")
        for s in (0, 5, 50)
    ], TON_LABEL, (1500, 5500), "Задане зовнішнє навантаження вагової")
    scenario_lines("05_road_delay_effect", [
        (f"{r} %", fixed[(fixed.road_delay_percent == r)
                         & (fixed.external_scale_load == BASE_EXTERNAL_SCALE_LOAD)], "total_tons")
        for r in (0, 5, 15, 30)
    ], TON_LABEL, (1500, 5500), "Верхня межа додаткової дорожньої затримки")


def learning_plots():
    """Криві навчання за метриками зі збереженої таблиці експерименту."""
    data = pd.read_csv(ML_DIR / "ml_learning_curve.csv").sort_values("sample_size")
    if data.empty or data.sample_size.duplicated().any() or data.isna().any().any():
        raise ValueError("Invalid learning curve")
    # MAE вимірюється в тоннах, точність класифікації подається часткою.
    # Зі збільшенням обсягу навчальних даних бажані менша MAE і більша точність.
    for field, name, ylabel, limits, precision in [
        ("mae_total_tons", "ml_learning_mae", "MAE прогнозу тоннажу, т", (0, 150), 2),
        ("accuracy_bottleneck", "ml_learning_bottleneck", "Частка правильних класифікацій",
         (0.90, 1.0), 3),
    ]:
        fig, ax = plt.subplots(figsize=(8.6, 4.35))
        ax.plot(data.sample_size, data[field], ms=6)
        ax.set(xlabel="Кількість сценаріїв у навчальній вибірці", ylabel=ylabel,
               ylim=limits, xticks=data.sample_size, xlim=(-10, 1060))
        ax.grid(True)
        for x, y in zip(data.sample_size, data[field]):
            # Зсуваємо підписи біля крутих ділянок кривої. Координати точок не змінюються.
            dx = 16 if field == "mae_total_tons" and x in (100, 250) else 0
            if field == "accuracy_bottleneck" and x in (50, 100):
                dx = -8 if x == 50 else -17
            ax.annotate(f"{y:.{precision}f}".replace(".", ","), (x, y), xytext=(dx, 9),
                        textcoords="offset points", ha="center", fontsize=10)
        save(fig, name)


if __name__ == "__main__":
    configure()
    simulation_plots()
    learning_plots()
