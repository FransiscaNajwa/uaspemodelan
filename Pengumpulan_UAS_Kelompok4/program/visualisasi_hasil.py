"""Buat grafik dari output DES PhoneNow, tanpa menjalankan ulang simulasi.

Jalankan: python visualisasi_hasil.py
Input: outputs/simulation_summary.csv dan outputs/simulation_queue_monitor.csv
Output: outputs/visualisasi/*.png
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"
FIGURE_DIR = OUTPUT_DIR / "visualisasi"
SUMMARY_PATH = OUTPUT_DIR / "simulation_summary.csv"
MONITOR_PATH = OUTPUT_DIR / "simulation_queue_monitor.csv"

SCENARIO_ORDER = ["S1", "S2", "S3", "S4", "S5 (real case)", "S6 (real case)"]
FACTOR_ORDER = [1.0, 1.5, 2.0]
COLORS = {
    "S1": "#2563eb",
    "S2": "#dc2626",
    "S3": "#059669",
    "S4": "#9333ea",
    "S5 (real case)": "#475569",
    "S6 (real case)": "#d97706",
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


def plot_metric_by_server(
    summary: pd.DataFrame,
    metric: str,
    title: str,
    ylabel: str,
    filename: str,
    ylim: tuple[float, float] | None = None,
) -> None:
    stats = aggregate(summary, metric).merge(
        summary[["Scenario_ID", "Queue_Discipline", "Num_Agents"]].drop_duplicates(),
        on="Scenario_ID",
        how="left",
    )
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.2), constrained_layout=True, sharey=False)

    for ax, agents in zip(axes, [1, 3, 8]):
        panel = stats[stats["Num_Agents"] == agents]
        ids = panel[["Scenario_ID", "Queue_Discipline"]].drop_duplicates()
        if metric == "Avg_Wait_All_Sec" and agents == 1:
            ax.axhline(60, color="#111827", linestyle="--", linewidth=1.3, label="Batas SLA 60 dtk")
        for _, item in ids.iterrows():
            scenario_id = item["Scenario_ID"]
            discipline = item["Queue_Discipline"]
            part = panel[panel["Scenario_ID"] == scenario_id].sort_values("Load_Factor")
            ax.errorbar(
                part["Load_Factor"],
                part["mean"],
                yerr=part["ci95"],
                marker="o",
                capsize=3,
                linewidth=2,
                linestyle="-" if discipline == "FCFS" else "--",
                label=f"{discipline} ({scenario_id.replace(' (real case)', ' real case')})",
                color=COLORS[scenario_id],
            )
            if agents == 8:
                for x, y in zip(part["Load_Factor"], part["mean"]):
                    if metric == "SLA_Compliance_Pct":
                        label = f"{y:.0f}%"
                        offset = (0, -16)
                    elif metric == "Agent_Utilization_Pct":
                        label = f"{y:.1f}%"
                        offset = (0, 8)
                    else:
                        label = f"{y:.1f} dtk"
                        offset = (0, 10)
                    ax.annotate(
                        label,
                        (x, y),
                        xytext=offset,
                        textcoords="offset points",
                        ha="center",
                        fontsize=9,
                        color=COLORS[scenario_id],
                        fontweight="bold",
                    )

        labels = ", ".join(f"{r.Queue_Discipline} {r.Scenario_ID}" for r in ids.itertuples())
        ax.set_title(f"{agents} agen\n{labels}")
        ax.set_xlabel("Faktor beban (k)")
        ax.set_ylabel(ylabel)
        ax.set_xticks(FACTOR_ORDER, ["1×", "1,5×", "2×"])
        if ylim is not None:
            ax.set_ylim(*ylim)
        elif metric == "Avg_Wait_All_Sec" and panel["mean"].max() == 0:
            ax.set_ylim(0, 1)
            ax.text(
                0.04,
                0.72,
                "S5 FCFS dan S6 Priority: 0 detik\nuntuk semua k. Nilai nol adalah\nhasil simulasi, bukan data hilang.",
                ha="left",
                va="top",
                transform=ax.transAxes,
                fontsize=10,
                bbox={"boxstyle": "round,pad=0.4", "facecolor": "white", "alpha": 0.9},
            )
        ax.grid(True, alpha=0.25)
        ax.legend(frameon=False)

    fig.suptitle(f"{title}\nTitik = rata-rata 100 replikasi; batang galat = CI 95%", fontsize=13)
    fig.savefig(FIGURE_DIR / filename, dpi=180, bbox_inches="tight")
    plt.close(fig)


def plot_waiting_time(summary: pd.DataFrame) -> None:
    plot_metric_by_server(
        summary,
        "Avg_Wait_All_Sec",
        "Beban lebih padat menaikkan waktu tunggu; kapasitas server membatasi dampaknya",
        "Tunggu rata-rata (detik)",
        "waktu_tunggu.png",
    )


def plot_sla(summary: pd.DataFrame) -> None:
    plot_metric_by_server(
        summary,
        "SLA_Compliance_Pct",
        "Kepatuhan SLA: persentase panggilan dengan waktu tunggu ≤ 60 detik",
        "Kepatuhan SLA (%)",
        "kepatuhan_sla.png",
        ylim=(0, 105),
    )


def plot_utilization(summary: pd.DataFrame) -> None:
    plot_metric_by_server(
        summary,
        "Agent_Utilization_Pct",
        "Utilisasi: bagian kapasitas agen yang digunakan",
        "Utilisasi (%)",
        "utilisasi_agen.png",
        ylim=(0, 105),
    )


def plot_priority_wait(summary: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.5), constrained_layout=True)
    class_styles = [
        ("Avg_Wait_P1_Sec", "P1: Payment/Technical", "#dc2626", "o"),
        ("Avg_Wait_P2_Sec", "P2: topik lainnya", "#2563eb", "s"),
    ]

    for ax, agents in zip(axes, [1, 3, 8]):
        panel = summary[summary["Num_Agents"] == agents]
        scenario_rows = panel[["Scenario_ID", "Queue_Discipline"]].drop_duplicates()
        for _, scenario in scenario_rows.iterrows():
            scenario_id = scenario["Scenario_ID"]
            discipline = scenario["Queue_Discipline"]
            part = panel[panel["Scenario_ID"] == scenario_id]
            for metric, class_label, color, marker in class_styles:
                stats = aggregate(part, metric).sort_values("Load_Factor")
                ax.errorbar(
                    stats["Load_Factor"],
                    stats["mean"],
                    yerr=stats["ci95"],
                    marker=marker,
                    linestyle="-" if discipline == "FCFS" else "--",
                    capsize=3,
                    linewidth=2,
                    label=f"{class_label}, {discipline} ({scenario_id})",
                    color=color,
                )
                if agents == 8:
                    for x, y in zip(stats["Load_Factor"], stats["mean"]):
                        ax.annotate(
                            f"{y:.1f} dtk",
                            (x, y),
                            xytext=(0, 10 if metric == "Avg_Wait_P1_Sec" else 24),
                            textcoords="offset points",
                            ha="center",
                            fontsize=9,
                            color=color,
                            fontweight="bold",
                        )

        disciplines = ", ".join(
            f"{r.Queue_Discipline} {r.Scenario_ID}" for r in scenario_rows.itertuples()
        )
        ax.set_title(f"{agents} agen\n{disciplines}")
        ax.set_xlabel("Faktor beban (k)")
        ax.set_ylabel("Tunggu rata-rata (detik)")
        ax.set_xticks(FACTOR_ORDER, ["1×", "1,5×", "2×"])
        if agents == 8:
            ax.set_ylim(0, 1)
            ax.text(
                0.04,
                0.72,
                "S5 (FCFS) dan S6 (Priority):\nP1 dan P2 menunggu 0 detik\npada semua k.",
                transform=ax.transAxes,
                va="top",
                fontsize=9,
                bbox={"boxstyle": "round,pad=0.4", "facecolor": "white", "alpha": 0.9},
            )
        ax.grid(True, alpha=0.25)
        ax.legend(frameon=False, fontsize=8)
    fig.suptitle(
        "Waktu tunggu per kelas untuk semua skenario\n"
        "Warna = P1/P2; garis utuh = FCFS, putus-putus = Priority; batang = CI 95%"
    )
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
    ax.set_title(
        "Panjang antrean rata-rata sepanjang shift pada beban dasar (k=1)\n"
        "Rata-rata 100 replikasi; monitor mengambil cuplikan tiap 5 menit"
    )
    ax.set_xlabel("Jam sejak shift dimulai")
    ax.set_ylabel("Panjang antrean rata-rata")
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, ncol=2)
    ax.text(
        0.99,
        0.06,
        "S5 FCFS dan S6 Priority (8 agen) berada di 0: antrean tidak terbentuk pada k=1.",
        ha="right",
        va="bottom",
        transform=ax.transAxes,
        fontsize=9,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": "white", "alpha": 0.9},
    )
    fig.savefig(FIGURE_DIR / "dinamika_antrean_k1.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def write_presentation_guide(summary: pd.DataFrame) -> None:
    def mean(scenario_id: str, factor: float, metric: str) -> float:
        rows = summary[(summary["Scenario_ID"] == scenario_id) & (summary["Load_Factor"] == factor)]
        return float(rows[metric].mean())

    def fmt(value: float, digits: int = 1) -> str:
        return f"{value:.{digits}f}".replace(".", ",")

    lines = [
        "# Panduan Menjelaskan Grafik Hasil Simulasi",
        "",
        "## Cara membaca sumbu dan tanda",
        "",
        "- Panel 1, 3, dan 8 agen membandingkan kapasitas server. S1/S2 memakai 1 agen, S3/S4 memakai 3 agen, S5 FCFS menjadi acuan 8 agen, dan S6 Priority adalah alternatif kebijakan pada kapasitas yang sama.",
        "- S1, S3, dan S5 memakai FCFS; S2, S4, dan S6 memakai Priority.",
        "- Faktor beban k=1 adalah laju kedatangan dasar; k=1,5 dan k=2 berarti laju kedatangan dikalikan 1,5 dan 2.",
        "- Setiap titik merangkum 100 replikasi. Batang galat menunjukkan interval kepercayaan 95% untuk rata-rata.",
        "- P1 adalah Payment related dan Technical Support; P2 adalah topik lain. P1/P2 merupakan aturan eksperimen, bukan label asli dataset.",
        "",
        "## Narasi singkat per grafik",
        "",
        "### 1. Waktu tunggu",
        f"Pada S1 (FCFS, 1 agen), waktu tunggu naik dari {fmt(mean('S1', 1.0, 'Avg_Wait_All_Sec'))} detik saat k=1 menjadi {fmt(mean('S1', 2.0, 'Avg_Wait_All_Sec'))} detik saat k=2. Pada S3 (FCFS, 3 agen), waktu tunggu di k=2 sekitar {fmt(mean('S3', 2.0, 'Avg_Wait_All_Sec'))} detik; pada S5 FCFS dan S6 Priority (8 agen), hasilnya masing-masing {fmt(mean('S5 (real case)', 2.0, 'Avg_Wait_All_Sec'))} dan {fmt(mean('S6 (real case)', 2.0, 'Avg_Wait_All_Sec'))} detik.",
        "Pada panel 1 agen, garis putus-putus 60 detik adalah ambang SLA. Priority tidak banyak mengubah rata-rata tunggu total; manfaatnya terlihat dengan membandingkan waktu tunggu P1 dan P2 pada grafik prioritas.",
        "S5 FCFS dan S6 Priority ditampilkan dengan label angka walaupun waktu tunggunya nol. Ini hasil simulasi: antrean tidak terbentuk pada kapasitas 8 agen untuk faktor beban yang diuji.",
        "",
        "### 2. Kepatuhan SLA",
        f"Pada k=2, S1 mencapai {fmt(mean('S1', 2.0, 'SLA_Compliance_Pct'))}% kepatuhan, S3 {fmt(mean('S3', 2.0, 'SLA_Compliance_Pct'))}%, S5 FCFS {fmt(mean('S5 (real case)', 2.0, 'SLA_Compliance_Pct'))}%, dan S6 Priority {fmt(mean('S6 (real case)', 2.0, 'SLA_Compliance_Pct'))}%. Semakin tinggi nilainya, semakin banyak panggilan yang menunggu tidak lebih dari 60 detik.",
        "",
        "### 3. Utilisasi agen",
        f"Pada k=2, utilisasi S1 sekitar {fmt(mean('S1', 2.0, 'Agent_Utilization_Pct'))}%, S3 {fmt(mean('S3', 2.0, 'Agent_Utilization_Pct'))}%, S5 FCFS {fmt(mean('S5 (real case)', 2.0, 'Agent_Utilization_Pct'))}%, dan S6 Priority {fmt(mean('S6 (real case)', 2.0, 'Agent_Utilization_Pct'))}%. Utilisasi rendah pada 8 agen menunjukkan kapasitas cadangan; biaya operasional tidak dihitung.",
        "",
        "### 4. Waktu tunggu P1 dan P2",
        f"Grafik ini memuat P1/P2 untuk semua konfigurasi. Pada S2 (Priority, 1 agen) saat k=1, P1 menunggu {fmt(mean('S2', 1.0, 'Avg_Wait_P1_Sec'))} detik dan P2 {fmt(mean('S2', 1.0, 'Avg_Wait_P2_Sec'))} detik. Pada k=2, P1 {fmt(mean('S2', 2.0, 'Avg_Wait_P1_Sec'))} detik dan P2 {fmt(mean('S2', 2.0, 'Avg_Wait_P2_Sec'))} detik. Pada S5 FCFS dan S6 Priority (8 agen), P1/P2 sama-sama tidak menunggu pada faktor beban yang diuji.",
        "",
        "### 5. Dinamika antrean",
        "Grafik ini hanya menampilkan faktor dasar k=1 supaya tidak terlalu padat. Sumbu X adalah jam shift dan sumbu Y adalah rata-rata panjang antrean pada cuplikan tiap lima menit, dirata-ratakan dari replikasi.",
        "",
        "## Batas interpretasi",
        "",
        "Abandonment tidak dimodelkan sesuai parameter Anggota 1. Panggilan yang masih berada di sistem pada akhir shift tetap diselesaikan setelah periode kedatangan berakhir. Hasil hanya mewakili parameter serta kebijakan yang tertulis di workbook.",
        "",
    ]
    (FIGURE_DIR / "panduan_presentasi.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    summary, monitor = load_outputs()
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    plot_waiting_time(summary)
    plot_sla(summary)
    plot_utilization(summary)
    plot_priority_wait(summary)
    plot_queue_dynamics(summary, monitor)
    write_presentation_guide(summary)
    print(f"Selesai. Lima grafik dan panduan penjelasan tersimpan di: {FIGURE_DIR}")


if __name__ == "__main__":
    main()
