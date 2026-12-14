"""Спільні параметри та завантаження добової моделі без пакетного запуску."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Ключ однозначно визначає сценарій. Перші три поля задають ресурси,
# решта два описують умови роботи. Порядок полів відповідає входам моделі RF
# і водночас визначає послідовність пріоритетів під час сортування.
KEY = ["number_of_trucks", "number_of_loaders", "unload_points",
       "external_scale_load", "road_delay_percent"]


def init_worker():
    """Підготовка функції симуляції окремо в кожному робочому процесі."""
    global simulate
    # Звичайний імпорт digital_twin.py запускає генерацію всієї навчальної вибірки.
    # Тому розбираємо синтаксичне дерево й виконуємо початкову частину модуля
    # до визначення run_scenario включно. Пакетний запуск і запис файлів ідуть далі.
    path = ROOT / "src/simulation/digital_twin.py"
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    end = next(i for i, n in enumerate(tree.body)
               if isinstance(n, ast.FunctionDef) and n.name == "run_scenario")
    tree.body = tree.body[:end + 1]
    # Окремий простір імен зберігає константи й функції, потрібні симулятору.
    # Після зміни структури digital_twin.py слід перевірити межу цього фрагмента.
    scope = {}
    exec(compile(tree, str(path), "exec"), scope)
    simulate = scope["run_scenario"]
