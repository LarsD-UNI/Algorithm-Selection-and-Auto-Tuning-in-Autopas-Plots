import re
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# IEEE-optimierte Schriftgrößen (ca. 15-20 % kleiner für exakte Passung zum Fließtext)
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 10,
    "axes.labelsize": 11,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.5,
})

BASE_DIR = Path(__file__).resolve().parent

# Farbpalette & Marker passend zum IEEE-Stil
STYLE_MAP = {
    "LinkedCells": {"color": "#2B4C7E", "marker": "o", "linestyle": "-"},
    "VerletClusterLists": {"color": "#D95F02", "marker": "s", "linestyle": "--"},
    "VerletLists": {"color": "#1B9E77", "marker": "^", "linestyle": "-."},
    "VerletListsCells": {"color": "#7570B3", "marker": "D", "linestyle": ":"},
    "Octree": {"color": "#E7298A", "marker": "v", "linestyle": "-"},
}


def parse_simulation_results(file_path: Path) -> pd.DataFrame:
    text = file_path.read_text(encoding="utf-8", errors="ignore")

    header_pattern = re.compile(
        r"CONTAINER:\s*(?P<container>[^|]+?)\s*\|\s*"
        r"FILE:\s*(?P<file>[^|]+?)\s*\|\s*"
        r"RUN:\s*(?P<run>\d+)/(?P<total_runs>\d+)"
    )
    particles_pattern = re.compile(
        r"Number of particles at initialization globally\s*:\s*(\d+)"
    )
    wallclock_pattern = re.compile(
        r"Total wall-clock time\s*:\s*(\d+)\s*ns"
    )
    yaml_particles_pattern = re.compile(r"(\d+)\.ya?ml", re.IGNORECASE)

    matches = list(header_pattern.finditer(text))
    records = []

    for i, match in enumerate(matches):
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[start:end]

        container = match.group("container").strip()
        filename = match.group("file").strip()
        run_idx = int(match.group("run"))

        p_match = particles_pattern.search(block)
        t_match = wallclock_pattern.search(block)

        if not t_match:
            print(f"[WARN] Keine Laufzeit gefunden für {container} | {filename} | Run {run_idx}")
            continue

        if p_match:
            num_particles = int(p_match.group(1))
        else:
            yp_match = yaml_particles_pattern.search(filename)
            num_particles = int(yp_match.group(1)) if yp_match else -1

        runtime_s = int(t_match.group(1)) / 1e9

        records.append({
            "Container": container,
            "File": filename,
            "Run": run_idx,
            "NumParticles": num_particles,
            "Runtime_s": runtime_s,
        })

    return pd.DataFrame(records)


def plot_total_runtime(
    file_path: Path,
    output_path: Path,
    expected_runs: int = 3,
):
    assert file_path.exists(), f"Datei nicht gefunden: '{file_path}'"

    df = parse_simulation_results(file_path)
    assert not df.empty, f"Keine gültigen Simulationsergebnisse in '{file_path}' gefunden!"

    # Über alle Runs pro Container und Partikelanzahl mitteln
    summary = (
        df.groupby(["Container", "NumParticles"], as_index=False)["Runtime_s"]
        .agg(mean_s="mean", std_s="std", count="count")
        .sort_values(["Container", "NumParticles"])
    )
    summary["std_s"] = summary["std_s"].fillna(0.0)

    print(f"\n{'=' * 80}")
    print(f"Evaluation: Total Wall-Clock Time | File: {file_path.name}")
    print(f"{'=' * 80}")
    for container, group in summary.groupby("Container"):
        print(f"\nContainer: {container}")
        for _, row in group.iterrows():
            warn = "" if row["count"] == expected_runs else f"  [WARN: {int(row['count'])}/{expected_runs} runs]"
            print(
                f"  N = {int(row['NumParticles']):>6} | "
                f"Mean = {row['mean_s']:7.3f} s | Std = {row['std_s']:6.3f} s (n = {int(row['count'])}){warn}"
            )

    fig, ax = plt.subplots(figsize=(4.8, 2.8))

    default_colors = ["#4C72B0", "#D95F02", "#1B9E77", "#7570B3", "#E7298A"]
    default_markers = ["o", "s", "^", "D", "v"]

    for idx, (container, group) in enumerate(summary.groupby("Container")):
        style = STYLE_MAP.get(container, {
            "color": default_colors[idx % len(default_colors)],
            "marker": default_markers[idx % len(default_markers)],
            "linestyle": "-",
        })

        ax.plot(
            group["NumParticles"],
            group["mean_s"],
            label=container,
            color=style["color"],
            marker=style["marker"],
            linestyle=style["linestyle"],
            linewidth=2.0,
            markersize=5.5,
            alpha=0.95,
        )

    ax.set_xlabel("Number of Particles")
    ax.set_ylabel("Total Wall-Clock Time [s]")
    ax.set_ylim(bottom=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(frameon=True, facecolor="white", framealpha=0.9, loc="upper left")

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches="tight", pad_inches=0.03)
    plt.close()
    print(f"\nPlot gespeichert unter: {output_path}")


if __name__ == "__main__":
    input_file = BASE_DIR / "simulation_results_NumParticles.txt"
    output_file = BASE_DIR / "autopas_total_runtime_vs_particles.png"

    plot_total_runtime(
        file_path=input_file,
        output_path=output_file,
        expected_runs=3,
    )
