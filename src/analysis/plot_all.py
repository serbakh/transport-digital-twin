"""Послідовна побудова всіх графіків за збереженими даними."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    # Кожний скрипт запускається тим самим інтерпретатором в окремому процесі.
    # За помилки check=True зупиняє побудову.
    for script in ("plot_results.py", "plot_loader_impact.py", "plot_joint_conditions.py",
                   "plot_fleet.py"):
        subprocess.run([sys.executable, str(Path(__file__).with_name(script))], check=True)
