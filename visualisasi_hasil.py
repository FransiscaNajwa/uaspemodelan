"""Buat grafik dari output DES PhoneNow, tanpa menjalankan ulang simulasi.

Jalankan: python visualisasi_hasil.py
Input: outputs/simulation_summary.csv dan outputs/simulation_queue_monitor.csv
Output: outputs/visualisasi/*.png
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
FIGURE_DIR = OUTPUT_DIR / "visualisasi"
SUMMARY_PATH = OUTPUT_DIR / "simulation_summary.csv"
MONITOR_PATH = OUTPUT_DIR / "simulation_queue_monitor.csv"

SCENARIO_ORDER = ["S1", "S2", "S3", "S4", "S5 (real case)"]
FACTOR_ORDER = [1.0, 1.5, 2.0]
COLORS = {
    "S1": "#2563eb",
    "S2": "#dc2626",
    "S3": "#059669",
    "S4": "#9333ea",
    "S5 (real case)": "#475569",
}


def load_outputs() -> tuple[pd.DataFrame, pd.DataFrame]:
    if not SUMMARY_PATH.exists():
        raise FileNotFoundError(f"Ringkasan simulasi tidak ditemukan: {SUMMARY_PATH}")
    if not MONITOR_PATH.exists():
        raise FileNotFoundError(f"Monitor antrean tidak ditemukan: {MONITOR_PATH}")

    summary = pd.read_csv(SUMMARY_PATH)
    monitor = pd.read_csv(MONITOR_PATH)
    required_summary = {
        "Scenario_ID",
        "Scenario",
        "Queue_Discipline",
        "Num_Agents",
        "Load_Factor",
        "Replication",
        "Avg_Wait_All_Sec",
        "Avg_Wait_P1_Sec",
        "Avg_Wait_P2_Sec",
        "SLA_Compliance_Pct",
        "Agent_Utilization_Pct",
    }
    missing = required_summary.difference(summary.columns)
    if missing:
        raise ValueError(f"Kolom ringkasan tidak lengkap: {sorted(missing)}")
    if not {"Scenario", "Replication", "Time_Sec", "Queue_Length"}.issubset(monitor.columns):
        raise ValueError("Kolom monitor antrean tidak lengkap.")
    return summary, monitor


def aggregate(summary: pd.DataFrame, metric: str) -> pd.DataFrame:
    grouped = summary.groupby(["Scenario_ID", "Load_Factor"])[metric]
    result = grouped.agg(["mean", "std", "count"]).reset_index()
    result["ci95"] = 1.984 * result["std"].fillna(0.0) / np.sqrt(result["count"])
    return result


def scenario_title(summary: pd.DataFrame, scenario_id: str) -> str:
    row = summary.loc[summary["Scenario_ID"] == scenario_id].iloc[0]
    return f"{scenario_id}: {row['Queue_Discipline']}, c={int(row['Num_Agents'])}"


def plot_waiting_time(summary: pd.DataFrame) -> None:
    stats = aggregate(summary, "Avg_Wait_All_Sec")
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.5), constrained_layout=True)
    axes = axes.flatten()

    for ax, scenario_id in zip(axes, SCENARIO_ORDER):
        part = stats[stats["Scenario_ID"] == scenario_id].sort_values("Load_Factor")
        ax.errorbar(
            part["Load_Factor"],
            part["mean"],
            yerr=part["ci95"],
            marker="o",
            capsize=4,
            linewidth=2,
            color=COLORS[scenario_id],
        )
        ax.set_title(scenario_title(summary, scenario_id))
        ax.set_xlabel("Faktor beban (k)")
        ax.set_ylabel("Tunggu rata-rata (detik)")
        ax.set_xticks(FACTOR_ORDER, ["1×", "1,5×", "2×"])
        ax.grid(True, alpha=0.25)

    axes[-1].set_visible(False)
    fig.suptitle("Waktu tunggu rata-rata per skenario\n(rata-rata 100 replikasi; batang galat = CI 95%)", fontsize=14)
    fig.savefig(FIGURE_DIR / "waktu_tunggu.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def plot_sla(summary: pd.DataFrame) -> None:
    stats = aggregate(summary, "SLA_Compliance_Pct")
    fig, ax = plt.subplots(figsize=(9, 5.5), constrained_layout=True)
    for scenario_id in SCENARIO_ORDER:
        part = stats[stats["Scenario_ID"] == scenario_id].sort_values("Load_Factor")
        ax.errorbar(
            part["Load_Factor"],
            part["mean"],
            yerr=part["ci95"],
            marker="o",
            capsize=3,
            linewidth=2,
            label=scenario_title(summary, scenario_id),
            color=COLORS[scenario_id],
        )
    ax.set_title("Kepatuhan SLA (waktu tunggu ≤ 60 detik)")
    ax.set_xlabel("Faktor beban (k)")
    ax.set_ylabel("Kepatuhan SLA (%)")
    ax.set_xticks(FACTOR_ORDER, ["1×", "1,5×", "2×"])
    ax.set_ylim(0, 105)
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, ncol=2)
    fig.savefig(FIGURE_DIR / "kepatuhan_sla.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def plot_utilization(summary: pd.DataFrame) -> None:
    stats = aggregate(summary, "Agent_Utilization_Pct")
    fig, ax = plt.subplots(figsize=(9, 5.5), constrained_layout=True)
    for scenario_id in SCENARIO_ORDER:
        part = stats[stats["Scenario_ID"] == scenario_id].sort_values("Load_Factor")
        ax.plot(
            part["Load_Factor"],
            part["mean"],
            marker="o",
            linewidth=2,
            label=scenario_title(summary, scenario_id),
            color=COLORS[scenario_id],
        )
    ax.set_title("Utilisasi rata-rata agen")
    ax.set_xlabel("Faktor beban (k)")
    ax.set_ylabel("Utilisasi (%)")
    ax.set_xticks(FACTOR_ORDER, ["1×", "1,5×", "2×"])
    ax.set_ylim(bottom=0)
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, ncol=2)
    fig.savefig(FIGURE_DIR / "utilisasi_agen.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def plot_priority_wait(summary: pd.DataFrame) -> None:
    priority = summary[summary["Scenario_ID"].isin(["S2", "S4"])]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), constrained_layout=True)
    for ax, scenario_id in zip(axes, ["S2", "S4"]):
        part = priority[priority["Scenario_ID"] == scenario_id]
        for metric, label, color in [
            ("Avg_Wait_P1_Sec", "P1: Payment/Technical", "#dc2626"),
            ("Avg_Wait_P2_Sec", "P2: topik lainnya", "#2563eb"),
        ]:
            stats = aggregate(part, metric).sort_values("Load_Factor")
            ax.plot(
                stats["Load_Factor"],
                stats["mean"],
                marker="o",
                linewidth=2,
                label=label,
                color=color,
            )
        ax.set_title(scenario_title(summary, scenario_id))
        ax.set_xlabel("Faktor beban (k)")
        ax.set_ylabel("Tunggu rata-rata (detik)")
        ax.set_xticks(FACTOR_ORDER, ["1×", "1,5×", "2×"])
        ax.grid(True, alpha=0.25)
        ax.legend(frameon=False)
    fig.suptitle("Dampak Priority Queue pada waktu tunggu P1 dan P2")
    fig.savefig(FIGURE_DIR / "waktu_tunggu_prioritas.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def plot_queue_dynamics(summary: pd.DataFrame, monitor: pd.DataFrame) -> None:
    base_names = set(summary.loc[summary["Load_Factor"] == 1.0, "Scenario"])
    selected = monitor[monitor["Scenario"].isin(base_names)]
    means = selected.groupby(["Scenario", "Time_Sec"], as_index=False)["Queue_Length"].mean()

    fig, ax = plt.subplots(figsize=(10, 5.5), constrained_layout=True)
    for scenario_id in SCENARIO_ORDER:
        name = next((n for n in base_names if n.startswith(f"{scenario_id}:")), None)
        if name is None:
            continue
        part = means[means["Scenario"] == name].sort_values("Time_Sec")
        ax.plot(
            part["Time_Sec"] / 3600.0,
            part["Queue_Length"],
            linewidth=2,
            label=name,
            color=COLORS[scenario_id],
        )
    ax.set_title("Dinamika rata-rata panjang antrean pada beban dasar (k=1)")
    ax.set_xlabel("Jam sejak shift dimulai")
    ax.set_ylabel("Panjang antrean rata-rata")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, ncol=2)
    fig.savefig(FIGURE_DIR / "dinamika_antrean_k1.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    summary, monitor = load_outputs()
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    plot_waiting_time(summary)
    plot_sla(summary)
    plot_utilization(summary)
    plot_priority_wait(summary)
    plot_queue_dynamics(summary, monitor)
    print(f"Selesai. Lima grafik tersimpan di: {FIGURE_DIR}")


if __name__ == "__main__":
    main()
