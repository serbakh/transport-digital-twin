"""Rebuild all figures using the same Python environment."""
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    for script in ("plot_results.py", "plot_loader_impact.py", "plot_joint_conditions.py",
                   "plot_fleet.py", "summarize_daily.py"):
        subprocess.run([sys.executable, str(Path(__file__).with_name(script))], check=True)
