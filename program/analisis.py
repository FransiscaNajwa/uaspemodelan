"""Analisis statistik replikasi (18 kombinasi), uji berpasangan CRN, validasi teori,
5 visualisasi statis resolusi tinggi, dan 1 animasi GIF dinamika antrean (BAB 4-5).
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
from scipy import stats


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"
FIG_DIR = OUTPUT_DIR / "visualisasi"

SHIFT_SECONDS = 9.0 * 3600.0

C_PINE = "#024E43"
C_TEAL = "#008B7A"
C_CRIMSON = "#B91C1C"
C_AMBER = "#D97706"
C_SLATE = "#475569"
C_BLUE = "#1D4ED8"
C_DARK = "#0F172A"
C_GRID = "#CBD5E1"

CONFIG_SPECS = [
    ("S1", "S1", "FCFS", 1, "S1: FCFS (c=1)", C_PINE),
    ("S2", "S2", "Priority", 1, "S2: Priority (c=1)", C_CRIMSON),
    ("S3", "S3", "FCFS", 3, "S3: FCFS (c=3)", C_TEAL),
    ("S4", "S4", "Priority", 3, "S4: Priority (c=3)", C_AMBER),
    ("S5", "S5 (real case)", "FCFS", 8, "S5: FCFS Real Case (c=8)", C_SLATE),
    ("S6", "S6 (real case)", "Priority", 8, "S6: Priority Real Case (c=8)", C_BLUE),
]

CONFIG_KEY_MAP = {
    ("S1", "FCFS"): "S1",
    ("S2", "Priority"): "S2",
    ("S3", "FCFS"): "S3",
    ("S4", "Priority"): "S4",
    ("S5 (real case)", "FCFS"): "S5",
    ("S5", "FCFS"): "S5",
    ("S5 (real case)", "Priority"): "S6",
    ("S6 (real case)", "Priority"): "S6",
    ("S6", "Priority"): "S6",
}
CONFIG_ORDER = [spec[0] for spec in CONFIG_SPECS]
CONFIG_COLORS = {spec[0]: spec[5] for spec in CONFIG_SPECS}
CONFIG_LABELS = {spec[0]: spec[4] for spec in CONFIG_SPECS}


def id_num(val: float, dec: int = 2) -> str:
    if pd.isna(val):
        return "-"
    return f"{val:.{dec}f}".replace(".", ",")


def config_key_of(scenario_id: str, discipline: str) -> str:
    key = CONFIG_KEY_MAP.get((str(scenario_id).strip(), str(discipline).strip()))
    if key is None:
        raise KeyError(f"Konfigurasi tidak dikenal: {(scenario_id, discipline)}")
    return key


def attach_config_key(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["Config_Key"] = [
        config_key_of(sid, disc)
        for sid, disc in zip(out["Scenario_ID"], out["Queue_Discipline"])
    ]
    return out


def ci95_halfwidth(series: pd.Series) -> float:
    clean = series.dropna().to_numpy(dtype=float)
    n = len(clean)
    if n <= 1:
        return 0.0
    sd = float(np.std(clean, ddof=1))
    if sd == 0.0:
        return 0.0
    t_crit = float(stats.t.ppf(0.975, df=n - 1))
    return t_crit * sd / float(np.sqrt(n))


def build_kpi_table(
    summary: pd.DataFrame,
    events: pd.DataFrame,
    monitor: pd.DataFrame,
) -> pd.DataFrame:
    """Rangkum seluruh KPI 18 kombinasi (100 replikasi) beserta verifikasi Hukum Little."""
    in_window = events.copy()
    if "In_Measurement_Window" in in_window.columns:
        in_window = in_window[in_window["In_Measurement_Window"].astype(bool)]

    p95_map = in_window.groupby("Scenario")["Wait_Time_Sec"].quantile(0.95).to_dict()
    med_map = in_window.groupby("Scenario")["Wait_Time_Sec"].median().to_dict()
    pwait_map = (
        (in_window["Wait_Time_Sec"] > 0.0)
        .groupby(in_window["Scenario"])
        .mean()
        .mul(100.0)
        .to_dict()
    )

    # Waktu tunggu yang beririsan dengan jendela shift [0, 32400] untuk Lq kontinu eksak.
    wait_in_shift = np.maximum(
        0.0,
        np.minimum(in_window["Service_Start_Sec"].to_numpy(dtype=float), SHIFT_SECONDS)
        - np.maximum(in_window["Arrival_Time_Sec"].to_numpy(dtype=float), 0.0),
    )
    in_window = in_window.assign(Wait_In_Shift_Sec=wait_in_shift)
    lq_exact_rep = (
        in_window.groupby(["Scenario", "Replication"])["Wait_In_Shift_Sec"].sum() / SHIFT_SECONDS
    )

    lq_mon_map = monitor.groupby("Scenario")["Queue_Length"].mean().to_dict()

    rows = []
    for sc_name, grp in summary.groupby("Scenario", sort=False):
        n_rep = len(grp)
        lq_exact_series = lq_exact_rep.loc[sc_name]
        little_rep = (grp["Answered_Calls"] / SHIFT_SECONDS) * grp["Avg_Wait_All_Sec"]

        sid = str(grp["Scenario_ID"].iloc[0])
        disc = str(grp["Queue_Discipline"].iloc[0])
        ckey = config_key_of(sid, disc)

        rows.append(
            {
                "Config_Key": ckey,
                "Scenario": sc_name,
                "Scenario_ID": sid,
                "Queue_Discipline": disc,
                "Num_Agents": int(grp["Num_Agents"].iloc[0]),
                "Load_Factor": float(grp["Load_Factor"].iloc[0]),
                "Replications": n_rep,
                "Throughput_Mean": float(grp["Answered_Calls"].mean()),
                "Throughput_CI95": ci95_halfwidth(grp["Answered_Calls"]),
                "In_System_Close_Mean": float(grp["In_System_At_Close"].mean()),
                "Wq_Mean_Sec": float(grp["Avg_Wait_All_Sec"].mean()),
                "Wq_SD_Sec": float(grp["Avg_Wait_All_Sec"].std(ddof=1)),
                "Wq_CI95_Sec": ci95_halfwidth(grp["Avg_Wait_All_Sec"]),
                "Wq_Median_Call_Sec": float(med_map.get(sc_name, 0.0)),
                "Wq_P95_Call_Sec": float(p95_map.get(sc_name, 0.0)),
                "Prob_Wait_Pct": float(pwait_map.get(sc_name, 0.0)),
                "Wq_P1_Mean_Sec": float(grp["Avg_Wait_P1_Sec"].mean()),
                "Wq_P1_CI95_Sec": ci95_halfwidth(grp["Avg_Wait_P1_Sec"]),
                "Wq_P2_Mean_Sec": float(grp["Avg_Wait_P2_Sec"].mean()),
                "Wq_P2_CI95_Sec": ci95_halfwidth(grp["Avg_Wait_P2_Sec"]),
                "SLA_Mean_Pct": float(grp["SLA_Compliance_Pct"].mean()),
                "SLA_CI95_Pct": ci95_halfwidth(grp["SLA_Compliance_Pct"]),
                "SLA_P1_Mean_Pct": float(grp["SLA_P1_Pct"].mean()),
                "SLA_P1_CI95_Pct": ci95_halfwidth(grp["SLA_P1_Pct"]),
                "SLA_P2_Mean_Pct": float(grp["SLA_P2_Pct"].mean()),
                "SLA_P2_CI95_Pct": ci95_halfwidth(grp["SLA_P2_Pct"]),
                "Util_Mean_Pct": float(grp["Agent_Utilization_Pct"].mean()),
                "Util_CI95_Pct": ci95_halfwidth(grp["Agent_Utilization_Pct"]),
                "Lq_Exact_Shift": float(lq_exact_series.mean()),
                "Lq_Monitor_5Min": float(lq_mon_map.get(sc_name, 0.0)),
                "Lq_Little_Formula": float(little_rep.mean()),
                "MaxQ_Mean": float(grp["Max_Queue_Length"].mean()),
                "MaxQ_CI95": ci95_halfwidth(grp["Max_Queue_Length"]),
                "MaxQ_Peak_100Run": int(grp["Max_Queue_Length"].max()),
            }
        )

    df_kpi = pd.DataFrame(rows)
    df_kpi["_ord"] = df_kpi["Config_Key"].map({k: i for i, k in enumerate(CONFIG_ORDER)})
    df_kpi = df_kpi.sort_values(["_ord", "Load_Factor"]).drop(columns="_ord").reset_index(drop=True)
    return df_kpi


def paired_diff_stats(a: pd.Series, b: pd.Series) -> tuple[float, float, float, bool]:
    """Hitung selisih berpasangan (b - a) per seed replikasi beserta CI 95%."""
    diff = b.to_numpy(dtype=float) - a.to_numpy(dtype=float)
    diff = diff[~np.isnan(diff)]
    n = len(diff)
    mean_d = float(np.mean(diff))
    if n <= 1:
        return mean_d, mean_d, mean_d, False
    sd_d = float(np.std(diff, ddof=1))
    if sd_d == 0.0:
        return mean_d, mean_d, mean_d, mean_d != 0.0
    hw = float(stats.t.ppf(0.975, df=n - 1)) * sd_d / float(np.sqrt(n))
    lo, hi = mean_d - hw, mean_d + hw
    sig = (hi < 0.0) or (lo > 0.0)
    return mean_d, lo, hi, sig


def build_paired_comparisons(summary: pd.DataFrame) -> pd.DataFrame:
    """Bandingkan 6 pasangan kebijakan secara berpasangan per seed (CRN, n=100)."""
    pairs = [
        ("S2 vs S1 (Efek Priority pada c=1)", "S1", "S2"),
        ("S4 vs S3 (Efek Priority pada c=3)", "S3", "S4"),
        ("S6 vs S5 (Efek Priority pada c=8)", "S5", "S6"),
        ("S3 vs S1 (Efek Server 1 ke 3, FCFS)", "S1", "S3"),
        ("S4 vs S2 (Efek Server 1 ke 3, Priority)", "S2", "S4"),
        ("S4 vs S5 (3 Agen Priority vs 8 Agen Eksisting)", "S5", "S4"),
    ]
    rows = []
    for label, key_base, key_alt in pairs:
        for k in [1.0, 1.5, 2.0]:
            sub_a = (
                summary[(summary["Config_Key"] == key_base) & (summary["Load_Factor"] == k)]
                .sort_values("Random_Seed")
                .reset_index(drop=True)
            )
            sub_b = (
                summary[(summary["Config_Key"] == key_alt) & (summary["Load_Factor"] == k)]
                .sort_values("Random_Seed")
                .reset_index(drop=True)
            )
            if len(sub_a) != 100 or len(sub_b) != 100:
                raise ValueError(f"Jumlah replikasi bukan 100 untuk {label} k={k}: {len(sub_a)} vs {len(sub_b)}")
            if not (sub_a["Random_Seed"].to_numpy() == sub_b["Random_Seed"].to_numpy()).all():
                raise ValueError(f"Seed replikasi tidak berpasangan untuk {label} k={k}")

            dw_all, dw_all_lo, dw_all_hi, sig_all = paired_diff_stats(
                sub_a["Avg_Wait_All_Sec"], sub_b["Avg_Wait_All_Sec"]
            )
            dw_p1, dw_p1_lo, dw_p1_hi, sig_p1 = paired_diff_stats(
                sub_a["Avg_Wait_P1_Sec"], sub_b["Avg_Wait_P1_Sec"]
            )
            dw_p2, dw_p2_lo, dw_p2_hi, sig_p2 = paired_diff_stats(
                sub_a["Avg_Wait_P2_Sec"], sub_b["Avg_Wait_P2_Sec"]
            )
            dsla, dsla_lo, dsla_hi, sig_sla = paired_diff_stats(
                sub_a["SLA_Compliance_Pct"], sub_b["SLA_Compliance_Pct"]
            )
            dsla_p1, dsla_p1_lo, dsla_p1_hi, sig_sla_p1 = paired_diff_stats(
                sub_a["SLA_P1_Pct"], sub_b["SLA_P1_Pct"]
            )
            dutil, _, _, _ = paired_diff_stats(
                sub_a["Agent_Utilization_Pct"], sub_b["Agent_Utilization_Pct"]
            )
            dmaxq, _, _, _ = paired_diff_stats(
                sub_a["Max_Queue_Length"], sub_b["Max_Queue_Length"]
            )

            rows.append(
                {
                    "Perbandingan": label,
                    "Base_Key": key_base,
                    "Alt_Key": key_alt,
                    "Load_Factor": k,
                    "Delta_Wq_All_Sec": dw_all,
                    "Delta_Wq_All_CI95_Low": dw_all_lo,
                    "Delta_Wq_All_CI95_High": dw_all_hi,
                    "Sig_Wq_All": sig_all,
                    "Delta_Wq_P1_Sec": dw_p1,
                    "Delta_Wq_P1_CI95_Low": dw_p1_lo,
                    "Delta_Wq_P1_CI95_High": dw_p1_hi,
                    "Sig_Wq_P1": sig_p1,
                    "Delta_Wq_P2_Sec": dw_p2,
                    "Delta_Wq_P2_CI95_Low": dw_p2_lo,
                    "Delta_Wq_P2_CI95_High": dw_p2_hi,
                    "Sig_Wq_P2": sig_p2,
                    "Delta_SLA_PP": dsla,
                    "Delta_SLA_CI95_Low": dsla_lo,
                    "Delta_SLA_CI95_High": dsla_hi,
                    "Sig_SLA": sig_sla,
                    "Delta_SLA_P1_PP": dsla_p1,
                    "Delta_SLA_P1_CI95_Low": dsla_p1_lo,
                    "Delta_SLA_P1_CI95_High": dsla_p1_hi,
                    "Sig_SLA_P1": sig_sla_p1,
                    "Delta_Util_PP": dutil,
                    "Delta_MaxQ": dmaxq,
                }
            )
    return pd.DataFrame(rows)


def build_validation_summary(
    steady_val: pd.DataFrame,
    oper_val: pd.DataFrame,
) -> pd.DataFrame:
    """Gabungkan validasi teori pada simulasi operasional (tanpa warm-up) dan validasi warm-up 9 jam."""
    st_df = attach_config_key(steady_val)
    op_df = attach_config_key(oper_val)

    rows = []
    for _, st_row in st_df.iterrows():
        ckey = str(st_row["Config_Key"])
        if ckey in {"S4", "S6"}:
            continue
        k = float(st_row["Load_Factor"])
        op_row = op_df[(op_df["Config_Key"] == ckey) & (op_df["Load_Factor"] == k)].iloc[0]

        th_all = float(st_row["Theory_Wait_Overall_Sec"])
        st_all = float(st_row["Avg_Wait_All_Sec_Mean"])
        st_hw = (
            float(st_row["Avg_Wait_All_Sec_CI95_High"])
            - float(st_row["Avg_Wait_All_Sec_CI95_Low"])
        ) / 2.0
        op_all = float(op_row["Avg_Wait_All_Sec_Mean"])
        op_hw = (
            float(op_row["Avg_Wait_All_Sec_CI95_High"])
            - float(op_row["Avg_Wait_All_Sec_CI95_Low"])
        ) / 2.0

        rel_err_op = abs(op_all - th_all) / th_all * 100.0 if th_all > 1e-4 else 0.0
        rel_err_st = abs(st_all - th_all) / th_all * 100.0 if th_all > 1e-4 else 0.0

        rows.append(
            {
                "Config_Key": ckey,
                "Scenario_ID": str(st_row["Scenario_ID"]),
                "Queue_Discipline": str(st_row["Queue_Discipline"]),
                "Num_Agents": int(st_row["Num_Agents"]),
                "Load_Factor": k,
                "Rumus_Teori": str(st_row["Theory_Model"]),
                "Wq_Teori_Sec": th_all,
                "Wq_Operasional_Mean_Sec": op_all,
                "Wq_Operasional_CI95_HW": op_hw,
                "Error_Relatif_Operasional_Pct": rel_err_op,
                "Teori_Masuk_CI95_Operasional": bool(op_row["Theory_Within_Simulation_CI95"]),
                "Wq_SteadyState_Mean_Sec": st_all,
                "Wq_SteadyState_CI95_HW": st_hw,
                "Error_Relatif_SteadyState_Pct": rel_err_st,
                "Teori_Masuk_CI95_SteadyState": bool(st_row["Theory_Within_Simulation_CI95"]),
                "Wq_Teori_P1_Sec": st_row["Theory_Wait_P1_Sec"],
                "Wq_Operasional_P1_Sec": op_row["Avg_Wait_P1_Sec_Mean"],
                "Teori_P1_Masuk_CI95_Operasional": op_row["Theory_P1_Within_Simulation_CI95"],
                "Wq_SteadyState_P1_Sec": st_row["Avg_Wait_P1_Sec_Mean"],
                "Teori_P1_Masuk_CI95_SteadyState": st_row["Theory_P1_Within_Simulation_CI95"],
                "Wq_Teori_P2_Sec": st_row["Theory_Wait_P2_Sec"],
                "Wq_Operasional_P2_Sec": op_row["Avg_Wait_P2_Sec_Mean"],
                "Teori_P2_Masuk_CI95_Operasional": op_row["Theory_P2_Within_Simulation_CI95"],
                "Wq_SteadyState_P2_Sec": st_row["Avg_Wait_P2_Sec_Mean"],
                "Teori_P2_Masuk_CI95_SteadyState": st_row["Theory_P2_Within_Simulation_CI95"],
            }
        )
    return pd.DataFrame(rows)


def plot_1_boxplot(summary: pd.DataFrame, kpi: pd.DataFrame) -> None:
    """Boxplot sebaran rata-rata waktu tunggu per replikasi (100 run) lintas 6 konfigurasi dan 3 beban."""
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.6), constrained_layout=True)

    # Panel kiri: c=1 (S1 FCFS vs S2 Priority)
    ax0 = axes[0]
    labels_0, data_0, colors_0 = [], [], []
    for k in [1.0, 1.5, 2.0]:
        k_str = f"{k:g}".replace(".", ",")
        for ckey in ["S1", "S2"]:
            vals = summary[
                (summary["Config_Key"] == ckey) & (summary["Load_Factor"] == k)
            ]["Avg_Wait_All_Sec"].to_numpy(dtype=float)
            data_0.append(vals)
            labels_0.append(f"{ckey}\nk={k_str}x")
            colors_0.append(CONFIG_COLORS[ckey])

    bp0 = ax0.boxplot(
        data_0,
        tick_labels=labels_0,
        patch_artist=True,
        widths=0.54,
        medianprops={"color": "#FFFFFF", "linewidth": 1.8},
        whiskerprops={"color": C_DARK, "linewidth": 1.1},
        capprops={"color": C_DARK, "linewidth": 1.1},
        flierprops={
            "marker": "o",
            "markersize": 3.5,
            "alpha": 0.45,
            "markerfacecolor": C_SLATE,
            "markeredgecolor": "none",
        },
    )
    for patch, col in zip(bp0["boxes"], colors_0):
        patch.set_facecolor(col)
        patch.set_alpha(0.86)
        patch.set_edgecolor(C_DARK)

    ax0.axhline(60.0, color=C_DARK, linestyle="--", linewidth=1.3, label="Ambang SLA 60 detik")
    ax0.set_title("Kapasitas 1 Agen (S1: FCFS vs S2: Priority)", fontweight="bold", fontsize=11)
    ax0.set_ylabel("Waktu Tunggu Rata-Rata per Replikasi (detik)")
    ax0.set_xlabel("Konfigurasi Skenario dan Faktor Beban (k)")
    ax0.set_ylim(bottom=0)
    ax0.grid(True, axis="y", alpha=0.3, color=C_GRID)
    ax0.legend(frameon=True, facecolor="white", edgecolor=C_GRID, loc="upper left", fontsize=9)

    # Panel kanan: Multi-server c=3 (S3, S4) dan c=8 (S5, S6)
    ax1 = axes[1]
    labels_1, data_1, colors_1 = [], [], []
    positions_1 = []
    pos = 1.0
    group_centers = []
    for k in [1.0, 1.5, 2.0]:
        group_start = pos
        for ckey, short_lbl in [
            ("S3", "S3"),
            ("S4", "S4"),
            ("S5", "S5"),
            ("S6", "S6"),
        ]:
            vals = summary[
                (summary["Config_Key"] == ckey) & (summary["Load_Factor"] == k)
            ]["Avg_Wait_All_Sec"].to_numpy(dtype=float)
            data_1.append(vals)
            labels_1.append(short_lbl)
            colors_1.append(CONFIG_COLORS[ckey])
            positions_1.append(pos)
            pos += 1.0
        group_centers.append((0.5 * (group_start + pos - 1.0), f"k = {k:g}x".replace(".", ",")))
        pos += 0.65

    bp1 = ax1.boxplot(
        data_1,
        positions=positions_1,
        tick_labels=labels_1,
        patch_artist=True,
        widths=0.62,
        medianprops={"color": C_DARK, "linewidth": 1.5},
        whiskerprops={"color": C_DARK, "linewidth": 1.0},
        capprops={"color": C_DARK, "linewidth": 1.0},
        flierprops={
            "marker": "o",
            "markersize": 3.2,
            "alpha": 0.45,
            "markerfacecolor": C_SLATE,
            "markeredgecolor": "none",
        },
    )
    for patch, col in zip(bp1["boxes"], colors_1):
        patch.set_facecolor(col)
        patch.set_alpha(0.86)
        patch.set_edgecolor(C_DARK)

    # Garis pemisah tipis antarkelompok beban
    for sep_x in [4.825, 9.475]:
        ax1.axvline(sep_x, color=C_GRID, linestyle=":", linewidth=1.1)

    max_multi = max(float(np.max(arr)) for arr in data_1)
    y_top = max(23.5, max_multi * 1.38)
    for cx, gtxt in group_centers:
        ax1.text(
            cx,
            y_top * 0.785,
            gtxt,
            ha="center",
            va="center",
            fontsize=8.8,
            fontweight="bold",
            color=C_SLATE,
            bbox={"boxstyle": "round,pad=0.22", "facecolor": "#F8FAFC", "edgecolor": C_GRID},
        )

    s34_min = float(kpi[kpi["Config_Key"].isin(["S3", "S4"])]["Wq_Mean_Sec"].min())
    s34_max = float(kpi[kpi["Config_Key"].isin(["S3", "S4"])]["Wq_Mean_Sec"].max())

    ax1.set_title(
        "Multi-Server: c=3 (S3, S4) dan c=8 (S5: FCFS, S6: Priority)",
        fontweight="bold",
        fontsize=10.6,
    )
    ax1.set_ylabel("Waktu Tunggu Rata-Rata per Replikasi (detik)")
    ax1.set_xlabel("Konfigurasi Skenario per Kelompok Faktor Beban")
    ax1.set_ylim(bottom=-0.6, top=y_top)
    ax1.tick_params(axis="x", labelsize=8.4)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda x, _: id_num(x, 0)))
    ax1.text(
        0.025,
        0.96,
        f"S3 & S4 (c=3): rata-rata tunggu {id_num(s34_min, 2)} s.d. {id_num(s34_max, 2)} detik (jauh di bawah SLA 60 detik)\n"
        "S5 & S6 (c=8, real case): tepat 0,00 detik pada seluruh 600 replikasi (FCFS & Priority)",
        transform=ax1.transAxes,
        va="top",
        ha="left",
        fontsize=8.3,
        color=C_DARK,
        bbox={"boxstyle": "round,pad=0.32", "facecolor": "#F8FAFC", "edgecolor": C_GRID},
    )
    ax1.grid(True, axis="y", alpha=0.3, color=C_GRID)

    fig.suptitle(
        "Sebaran Waktu Tunggu Antar-Skenario (Boxplot 100 Replikasi, Kedatangan Eksponensial Konstan)\n"
        "Skala sumbu Y dipisahkan antara c=1 dan multi-server agar variasi kecil pada c=3 dan c=8 tetap terbaca jelas",
        fontsize=11.6,
        fontweight="bold",
    )
    fig.savefig(FIG_DIR / "1_boxplot_sebaran_waktu_tunggu.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plot_2_dinamika_shift(summary: pd.DataFrame, monitor: pd.DataFrame) -> None:
    """Line chart dinamika panjang antrean sepanjang shift 09:00-18:00 untuk 6 konfigurasi (k=1x vs k=2x)."""
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.2), constrained_layout=True)

    sc_lookup = (
        summary[["Scenario", "Config_Key", "Load_Factor"]]
        .drop_duplicates()
        .set_index(["Config_Key", "Load_Factor"])["Scenario"]
        .to_dict()
    )

    peak_s1_k2 = 0.0
    peak_s34_k2 = 0.0
    for idx_ax, (ax, k, subtitle) in enumerate(
        zip(
            axes,
            [1.0, 2.0],
            [
                "Beban Dasar (k = 1x; laju konstan 6,17 panggilan/jam)",
                "Beban Lonjakan (k = 2x; laju konstan 12,35 panggilan/jam)",
            ],
        )
    ):
        sc_names = {sc_lookup[(ckey, k)] for ckey in CONFIG_ORDER}
        part_m = monitor[monitor["Scenario"].isin(sc_names)]
        grouped = (
            part_m.groupby(["Scenario", "Time_Sec"])["Queue_Length"]
            .agg(["mean", "std", "count"])
            .reset_index()
        )

        y_top_panel = 0.0
        for ckey, ls, lw in [
            ("S1", "-", 2.1),
            ("S2", "--", 1.9),
            ("S3", "-", 1.9),
            ("S4", "--", 1.7),
            ("S5", ":", 2.1),
            ("S6", "-.", 1.7),
        ]:
            sc_name = sc_lookup[(ckey, k)]
            sub = grouped[grouped["Scenario"] == sc_name].sort_values("Time_Sec")
            x_hr = 9.0 + sub["Time_Sec"].to_numpy(dtype=float) / 3600.0
            y_mean = sub["mean"].to_numpy(dtype=float)
            ax.plot(
                x_hr,
                y_mean,
                linewidth=lw,
                linestyle=ls,
                color=CONFIG_COLORS[ckey],
                label=CONFIG_LABELS[ckey],
            )
            if ckey == "S1":
                hw = 1.9842 * sub["std"].to_numpy(dtype=float) / np.sqrt(sub["count"].to_numpy(dtype=float))
                ax.fill_between(
                    x_hr,
                    np.maximum(0.0, y_mean - hw),
                    y_mean + hw,
                    color=C_PINE,
                    alpha=0.12,
                )
                y_top_panel = max(y_top_panel, float(np.max(y_mean + hw)))
                if k == 2.0:
                    peak_s1_k2 = float(np.max(y_mean))
            else:
                y_top_panel = max(y_top_panel, float(np.max(y_mean)))
                if k == 2.0 and ckey in {"S3", "S4"}:
                    peak_s34_k2 = max(peak_s34_k2, float(np.max(y_mean)))

        ax.set_title(subtitle, fontweight="bold", fontsize=10.6)
        ax.set_xlabel("Jam Operasional Shift (09:00 s.d. 18:00)")
        ax.set_ylabel("Panjang Antrean Rata-Rata (panggilan)")
        ax.set_xticks(range(9, 19))
        ax.set_xticklabels([f"{h:02d}:00" for h in range(9, 19)], fontsize=8.4)
        ax.set_xlim(9.0, 18.0)
        if idx_ax == 0:
            ax.set_ylim(-0.02, max(0.35, y_top_panel * 1.24))
        else:
            ax.set_ylim(-0.10, max(2.6, y_top_panel * 1.18))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: id_num(x, 1)))
        ax.grid(True, alpha=0.28, color=C_GRID)
        ax.legend(frameon=True, facecolor="white", edgecolor=C_GRID, loc="upper left", fontsize=8.0, ncol=1)

    axes[1].text(
        0.97,
        0.10,
        f"Sistem mulai kosong pukul 09:00 (laju Poisson homogen):\n"
        f"S1/S2 (c=1) naik hingga ~{id_num(peak_s1_k2, 2)} panggilan menjelang tutup;\n"
        f"S3/S4 (c=3) bertahan ≤ {id_num(peak_s34_k2, 2)}; S5 & S6 (c=8) tetap 0,0",
        transform=axes[1].transAxes,
        ha="right",
        va="bottom",
        fontsize=8.1,
        color=C_DARK,
        bbox={"boxstyle": "round,pad=0.32", "facecolor": "white", "edgecolor": C_GRID, "alpha": 0.94},
    )

    fig.suptitle(
        "Dinamika Panjang Antrean Sepanjang Shift Kerja untuk 6 Konfigurasi (Cuplikan 5 Menit, 100 Replikasi)\n"
        "Skala Y dipisahkan antara k=1x dan k=2x; pita hijau tipis adalah rentang CI 95% pada S1 (c=1)",
        fontsize=11.5,
        fontweight="bold",
    )
    fig.savefig(FIG_DIR / "2_dinamika_antrean_shift.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plot_3_prioritas_dan_crn(kpi: pd.DataFrame, paired: pd.DataFrame) -> None:
    """Panel kiri: P1 vs P2 pada c=1; Panel kanan: Uji selisih berpasangan CRN S4-S3 (c=3) & catatan c=8."""
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.4), constrained_layout=True)
    factors = np.array([1.0, 1.5, 2.0])
    x_ticks = ["1x", "1,5x", "2x"]

    # Panel kiri: c=1 (S1 FCFS vs S2 Priority)
    ax0 = axes[0]
    s1 = kpi[kpi["Config_Key"] == "S1"].sort_values("Load_Factor")
    s2 = kpi[kpi["Config_Key"] == "S2"].sort_values("Load_Factor")

    ax0.errorbar(
        factors,
        s1["Wq_P1_Mean_Sec"],
        yerr=s1["Wq_P1_CI95_Sec"],
        marker="o",
        linestyle="-",
        linewidth=1.8,
        capsize=3.5,
        color=C_SLATE,
        label="P1 pada S1 (FCFS, tanpa prioritas)",
    )
    ax0.errorbar(
        factors,
        s2["Wq_P1_Mean_Sec"],
        yerr=s2["Wq_P1_CI95_Sec"],
        marker="o",
        linestyle="--",
        linewidth=2.3,
        capsize=4,
        color=C_PINE,
        label="P1 (Payment & Tech) pada S2 (Priority)",
    )
    ax0.errorbar(
        factors,
        s2["Wq_P2_Mean_Sec"],
        yerr=s2["Wq_P2_CI95_Sec"],
        marker="s",
        linestyle="--",
        linewidth=2.3,
        capsize=4,
        color=C_CRIMSON,
        label="P2 (Topik Umum) pada S2 (Priority)",
    )
    ax0.axhline(60.0, color=C_DARK, linestyle=":", linewidth=1.3, label="Ambang SLA 60 detik")

    y_p1_s2 = float(s2.loc[s2["Load_Factor"] == 2.0, "Wq_P1_Mean_Sec"].iloc[0])
    y_p1_s1 = float(s1.loc[s1["Load_Factor"] == 2.0, "Wq_P1_Mean_Sec"].iloc[0])
    y_p2_s2 = float(s2.loc[s2["Load_Factor"] == 2.0, "Wq_P2_Mean_Sec"].iloc[0])
    y_p2_s1 = float(s1.loc[s1["Load_Factor"] == 2.0, "Wq_P2_Mean_Sec"].iloc[0])
    pct_p1 = (y_p1_s2 - y_p1_s1) / y_p1_s1 * 100.0
    pct_p2 = (y_p2_s2 - y_p2_s1) / y_p2_s1 * 100.0

    y_lim_top = max(840.0, (y_p2_s2 + float(s2.loc[s2["Load_Factor"] == 2.0, "Wq_P2_CI95_Sec"].iloc[0])) * 1.18)

    ax0.annotate(
        f"P1 turun {id_num(pct_p1, 1)}%\n({id_num(y_p1_s1, 1)} → {id_num(y_p1_s2, 1)} dtk)",
        xy=(2.0, y_p1_s2),
        xytext=(1.70, 265),
        ha="center",
        fontsize=8.2,
        fontweight="bold",
        color=C_PINE,
        arrowprops={"arrowstyle": "->", "color": C_PINE, "lw": 1.2},
        bbox={"boxstyle": "round,pad=0.28", "facecolor": "white", "edgecolor": C_PINE, "alpha": 0.95},
    )
    ax0.annotate(
        f"P2 naik +{id_num(pct_p2, 1)}%\n({id_num(y_p2_s1, 1)} → {id_num(y_p2_s2, 1)} dtk)",
        xy=(2.0, y_p2_s2),
        xytext=(1.50, y_p2_s2 * 0.92),
        ha="center",
        fontsize=8.2,
        fontweight="bold",
        color=C_CRIMSON,
        arrowprops={"arrowstyle": "->", "color": C_CRIMSON, "lw": 1.2},
        bbox={"boxstyle": "round,pad=0.28", "facecolor": "white", "edgecolor": C_CRIMSON, "alpha": 0.95},
    )
    ax0.set_title("Kapasitas 1 Agen: Relokasi Tunggu S1 vs S2", fontweight="bold", fontsize=10.8)
    ax0.set_xlabel("Faktor Beban Kedatangan (k)")
    ax0.set_ylabel("Waktu Tunggu Rata-Rata per Kelas (detik)")
    ax0.set_xticks(factors, x_ticks)
    ax0.set_xlim(0.86, 2.14)
    ax0.set_ylim(0, y_lim_top)
    ax0.grid(True, alpha=0.28, color=C_GRID)
    ax0.legend(frameon=True, facecolor="white", edgecolor=C_GRID, loc="upper left", fontsize=8.3)

    # Panel kanan: Selisih berpasangan per seed S4 - S3 pada c=3
    ax1 = axes[1]
    sub_p = paired[paired["Alt_Key"].eq("S4") & paired["Base_Key"].eq("S3")].sort_values("Load_Factor")

    dx = 0.035
    y_dp1 = sub_p["Delta_Wq_P1_Sec"].to_numpy(dtype=float)
    err_p1 = [
        y_dp1 - sub_p["Delta_Wq_P1_CI95_Low"].to_numpy(dtype=float),
        sub_p["Delta_Wq_P1_CI95_High"].to_numpy(dtype=float) - y_dp1,
    ]
    y_dp2 = sub_p["Delta_Wq_P2_Sec"].to_numpy(dtype=float)
    err_p2 = [
        y_dp2 - sub_p["Delta_Wq_P2_CI95_Low"].to_numpy(dtype=float),
        sub_p["Delta_Wq_P2_CI95_High"].to_numpy(dtype=float) - y_dp2,
    ]
    y_dall = sub_p["Delta_Wq_All_Sec"].to_numpy(dtype=float)
    err_all = [
        y_dall - sub_p["Delta_Wq_All_CI95_Low"].to_numpy(dtype=float),
        sub_p["Delta_Wq_All_CI95_High"].to_numpy(dtype=float) - y_dall,
    ]

    ax1.axhline(0.0, color=C_DARK, linestyle="-", linewidth=1.1, alpha=0.75)
    ax1.errorbar(
        factors - dx,
        y_dp1,
        yerr=err_p1,
        marker="o",
        linestyle="--",
        linewidth=2.1,
        capsize=4,
        color=C_PINE,
        label="Selisih Wq P1 (S4 minus S3)",
    )
    ax1.errorbar(
        factors,
        y_dall,
        yerr=err_all,
        marker="^",
        linestyle="-",
        linewidth=1.8,
        capsize=3.5,
        color=C_SLATE,
        label="Selisih Wq Total (S4 minus S3)",
    )
    ax1.errorbar(
        factors + dx,
        y_dp2,
        yerr=err_p2,
        marker="s",
        linestyle="--",
        linewidth=2.1,
        capsize=4,
        color=C_CRIMSON,
        label="Selisih Wq P2 (S4 minus S3)",
    )

    ax1.annotate(
        f"k=2x: P1 {id_num(y_dp1[-1], 2)} dtk\nCI 95% [{id_num(sub_p['Delta_Wq_P1_CI95_Low'].iloc[-1], 2)}; "
        f"{id_num(sub_p['Delta_Wq_P1_CI95_High'].iloc[-1], 2)}]\n(signifikan < 0)",
        xy=(2.0 - dx, y_dp1[-1]),
        xytext=(1.46, -0.52),
        ha="center",
        fontsize=8.1,
        fontweight="bold",
        color=C_PINE,
        arrowprops={"arrowstyle": "->", "color": C_PINE, "lw": 1.15},
        bbox={"boxstyle": "round,pad=0.26", "facecolor": "white", "edgecolor": C_PINE, "alpha": 0.95},
    )
    ax1.text(
        0.03,
        0.04,
        "CRN (100 seed identik) membuktikan prioritas aktif pada c=3\n"
        "pada k=1,5x & 2x (P1 turun signifikan, P2 naik, < 0,4 detik).\n"
        "Pada c=8 (S6 minus S5), seluruh selisih = 0,00 detik.",
        transform=ax1.transAxes,
        fontsize=7.9,
        va="bottom",
        ha="left",
        color=C_DARK,
        bbox={"boxstyle": "round,pad=0.28", "facecolor": "#F8FAFC", "edgecolor": C_GRID},
    )

    ax1.set_title("Kapasitas 3 Agen: Selisih Berpasangan CRN (S4 minus S3)", fontweight="bold", fontsize=10.6)
    ax1.set_xlabel("Faktor Beban Kedatangan (k)")
    ax1.set_ylabel("Perubahan Waktu Tunggu S4 - S3 (detik)")
    ax1.set_xticks(factors, x_ticks)
    ax1.set_xlim(0.86, 2.14)
    ax1.set_ylim(-0.98, 0.62)
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda x, _: id_num(x, 2)))
    ax1.grid(True, alpha=0.28, color=C_GRID)
    ax1.legend(frameon=True, facecolor="white", edgecolor=C_GRID, loc="upper left", fontsize=8.3)

    fig.suptitle(
        "Evaluasi Dampak Priority Queue terhadap Kelas P1 (Kritis) dan P2 (Umum)\n"
        "Titik menunjukkan rata-rata 100 replikasi; batang galat menunjukkan Confidence Interval 95%",
        fontsize=11.6,
        fontweight="bold",
    )
    fig.savefig(FIG_DIR / "3_dampak_prioritas_p1_vs_p2.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plot_4_validasi_dan_little(val_df: pd.DataFrame, kpi: pd.DataFrame) -> None:
    """Panel kiri: Validasi Wq Teori vs Operasional (1 shift) vs Steady-State (warm-up 9 jam); Panel kanan: Hukum Little (18 kombinasi)."""
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.4), constrained_layout=True)
    factors = np.array([1.0, 1.5, 2.0])
    x_ticks = ["1×\n(ρ = 0,39)", "1,5×\n(ρ = 0,58)", "2×\n(ρ = 0,77)"]

    ax0 = axes[0]
    s1_v = val_df[val_df["Config_Key"] == "S1"].sort_values("Load_Factor")
    s2_v = val_df[val_df["Config_Key"] == "S2"].sort_values("Load_Factor")

    ax0.plot(
        factors,
        s1_v["Wq_Teori_Sec"],
        marker="D",
        linestyle="-",
        linewidth=2.2,
        markersize=6.5,
        color=C_DARK,
        label="Teori Pollaczek-Khinchine M/G/1 (S1)",
    )
    ax0.errorbar(
        factors - 0.035,
        s1_v["Wq_Operasional_Mean_Sec"],
        yerr=s1_v["Wq_Operasional_CI95_HW"],
        marker="s",
        linestyle="-.",
        linewidth=2.0,
        capsize=4,
        color=C_AMBER,
        label="Simulasi Operasional 1 Shift (mulai kosong)",
    )
    ax0.errorbar(
        factors + 0.035,
        s1_v["Wq_SteadyState_Mean_Sec"],
        yerr=s1_v["Wq_SteadyState_CI95_HW"],
        marker="o",
        linestyle="--",
        linewidth=2.0,
        capsize=4,
        color=C_TEAL,
        label="Simulasi Validasi Steady-State (warm-up 9 jam)",
    )
    ax0.plot(
        factors,
        s2_v["Wq_Teori_P1_Sec"],
        marker="^",
        linestyle=":",
        linewidth=1.9,
        color=C_PINE,
        label="Teori Cobham Kelas P1 (S2) [masuk CI 95% semua k]",
    )
    ax0.scatter(
        factors,
        s2_v["Wq_Operasional_P1_Sec"],
        s=32,
        color=C_PINE,
        zorder=5,
    )

    s1_th_k2 = float(s1_v["Wq_Teori_Sec"].iloc[-1])
    s1_op_k2 = float(s1_v["Wq_Operasional_Mean_Sec"].iloc[-1])
    ax0.annotate(
        f"k=2x: Teori {id_num(s1_th_k2, 1)} dtk masuk\n"
        f"CI 95% operasional ({id_num(s1_op_k2, 1)} ± {id_num(float(s1_v['Wq_Operasional_CI95_HW'].iloc[-1]), 1)} dtk)",
        xy=(2.0 - 0.035, s1_op_k2),
        xytext=(1.36, 385),
        ha="center",
        fontsize=8.0,
        fontweight="bold",
        color=C_AMBER,
        arrowprops={"arrowstyle": "->", "color": C_AMBER, "lw": 1.2},
        bbox={"boxstyle": "round,pad=0.28", "facecolor": "white", "edgecolor": C_AMBER, "alpha": 0.95},
    )
    ax0.set_title("Validasi Solusi Analitik vs Simulasi (Server Tunggal c=1)", fontweight="bold", fontsize=10.6)
    ax0.set_xlabel("Faktor Beban (k) dan Utilisasi Teoretis Server")
    ax0.set_ylabel("Waktu Tunggu Rata-Rata Wq (detik)")
    ax0.set_xticks(factors, x_ticks)
    ax0.set_xlim(0.84, 2.16)
    ax0.set_ylim(0, 620)
    ax0.grid(True, alpha=0.28, color=C_GRID)
    ax0.legend(frameon=True, facecolor="white", edgecolor=C_GRID, loc="upper left", fontsize=7.9)

    # Panel kanan: Verifikasi Hukum Little pada 18 kombinasi
    ax1 = axes[1]
    x_little = kpi["Lq_Little_Formula"].to_numpy(dtype=float)
    y_exact = kpi["Lq_Exact_Shift"].to_numpy(dtype=float)
    y_mon = kpi["Lq_Monitor_5Min"].to_numpy(dtype=float)
    max_val = max(float(np.max(x_little)), float(np.max(y_mon))) * 1.15

    ax1.plot([0, max_val], [0, max_val], color=C_DARK, linestyle="--", linewidth=1.4, label="Garis Ideal y = x (Hukum Little)")
    ax1.scatter(
        x_little,
        y_exact,
        s=62,
        color=C_PINE,
        alpha=0.9,
        edgecolors="white",
        linewidth=0.7,
        zorder=4,
        label="Lq Waktu-Kontinu pada Jendela Shift [0, 9 jam]",
    )
    ax1.scatter(
        x_little,
        y_mon,
        s=46,
        marker="s",
        color=C_BLUE,
        alpha=0.72,
        zorder=3,
        label="Lq Rata-Rata Pencatatan Monitor (tiap 5 menit)",
    )

    s1_k2 = kpi[(kpi["Config_Key"] == "S1") & (kpi["Load_Factor"] == 2.0)].iloc[0]
    s1_k15 = kpi[(kpi["Config_Key"] == "S1") & (kpi["Load_Factor"] == 1.5)].iloc[0]
    s1_k1 = kpi[(kpi["Config_Key"] == "S1") & (kpi["Load_Factor"] == 1.0)].iloc[0]
    for row_pt, lbl_pt, offset_xy in [
        (s1_k2, "S1/S2 (c=1, k=2x)", (max_val * 0.44, max_val * 0.80)),
        (s1_k15, "S1/S2 (c=1, k=1,5x)", (max_val * 0.42, max_val * 0.24)),
        (s1_k1, "S1/S2 (c=1, k=1x)", (max_val * 0.24, max_val * 0.04)),
    ]:
        ax1.annotate(
            lbl_pt,
            xy=(float(row_pt["Lq_Little_Formula"]), float(row_pt["Lq_Exact_Shift"])),
            xytext=offset_xy,
            fontsize=8.1,
            fontweight="bold",
            color=C_DARK,
            arrowprops={"arrowstyle": "->", "color": C_SLATE, "lw": 1.0},
            bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": C_GRID, "alpha": 0.94},
        )

    r2_exact = float(np.corrcoef(x_little, y_exact)[0, 1] ** 2)
    ax1.text(
        0.04,
        0.56,
        f"Kesesuaian 18 kombinasi (R² = {id_num(r2_exact, 4)})\n"
        "Selisih tipis pada k=2× berasal dari ekor panggilan\n"
        "yang tetap dilayani setelah pukul 18:00.",
        transform=ax1.transAxes,
        fontsize=8.2,
        color=C_DARK,
        bbox={"boxstyle": "round,pad=0.32", "facecolor": "#F8FAFC", "edgecolor": C_GRID},
    )

    ax1.set_title("Verifikasi Hukum Little pada 18 Kombinasi Skenario", fontweight="bold", fontsize=10.6)
    ax1.set_xlabel(r"Rumus Little: $\lambda_{\mathrm{efektif}} \times W_q$ (panggilan)")
    ax1.set_ylabel("Rata-Rata Panjang Antrean Terukur Lq (panggilan)")
    ax1.set_xlim(-0.05, max_val)
    ax1.set_ylim(-0.05, max_val)
    ax1.xaxis.set_major_formatter(FuncFormatter(lambda x, _: id_num(x, 1)))
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda x, _: id_num(x, 1)))
    ax1.grid(True, alpha=0.28, color=C_GRID)
    ax1.legend(frameon=True, facecolor="white", edgecolor=C_GRID, loc="upper left", fontsize=8.0)

    fig.suptitle(
        "Validasi Model terhadap Rumus Teori Antrean dan Konsistensi Hukum Little\n"
        "Kedua eksperimen memakai kedatangan Poisson homogen; dibedakan menurut ada/tidaknya warm-up 9 jam",
        fontsize=11.5,
        fontweight="bold",
    )
    fig.savefig(FIG_DIR / "4_validasi_teori_dan_little.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plot_5_tradeoff_rekomendasi(kpi: pd.DataFrame) -> None:
    """Panel kiri: Kurva trade-off SLA vs Utilisasi; Panel kanan: Bar perbandingan KPI 6 konfigurasi di k=2x."""
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.4), constrained_layout=True)

    ax0 = axes[0]
    for k, marker, ls, col_line, lbl in [
        (1.0, "o", "--", C_TEAL, "Beban Dasar (k = 1x)"),
        (1.5, "^", "-.", C_AMBER, "Beban Menengah (k = 1,5x)"),
        (2.0, "s", "-", C_PINE, "Beban Lonjakan (k = 2x)"),
    ]:
        sub = kpi[(kpi["Queue_Discipline"] == "FCFS") & (kpi["Load_Factor"] == k)].sort_values("Num_Agents")
        ax0.plot(
            sub["Util_Mean_Pct"],
            sub["SLA_Mean_Pct"],
            marker=marker,
            linestyle=ls,
            linewidth=2.1,
            markersize=7.5,
            color=col_line,
            label=lbl,
        )

    k2_fcfs = kpi[(kpi["Queue_Discipline"] == "FCFS") & (kpi["Load_Factor"] == 2.0)].set_index("Num_Agents")
    s4_k2 = kpi[(kpi["Config_Key"] == "S4") & (kpi["Load_Factor"] == 2.0)].iloc[0]

    annots = [
        (
            float(k2_fcfs.loc[8, "Util_Mean_Pct"]),
            float(k2_fcfs.loc[8, "SLA_Mean_Pct"]),
            f"c=8 (S5/S6, k=2x)\nUtil {id_num(k2_fcfs.loc[8, 'Util_Mean_Pct'], 1)}% | SLA 100%\n(kapasitas sangat longgar)",
            (3.5, 68.0),
            C_SLATE,
        ),
        (
            float(s4_k2["Util_Mean_Pct"]),
            float(s4_k2["SLA_Mean_Pct"]),
            f"c=3 (S4 Rekomendasi, k=2x)\nOptimal: SLA {id_num(s4_k2['SLA_Mean_Pct'], 1)}% | Util {id_num(s4_k2['Util_Mean_Pct'], 1)}%",
            (36.0, 94.0),
            C_PINE,
        ),
        (
            float(k2_fcfs.loc[1, "Util_Mean_Pct"]),
            float(k2_fcfs.loc[1, "SLA_Mean_Pct"]),
            f"c=1 (S1, k=2x)\nPadat: Util {id_num(k2_fcfs.loc[1, 'Util_Mean_Pct'], 1)}% | SLA {id_num(k2_fcfs.loc[1, 'SLA_Mean_Pct'], 1)}%",
            (38.0, 32.0),
            C_CRIMSON,
        ),
    ]
    for x_pt, y_pt, txt, xy_txt, col in annots:
        ax0.annotate(
            txt,
            xy=(x_pt, y_pt),
            xytext=xy_txt,
            ha="left",
            va="center",
            fontsize=8.0,
            fontweight="bold",
            color=col,
            arrowprops={"arrowstyle": "->", "color": col, "lw": 1.15},
            bbox={"boxstyle": "round,pad=0.28", "facecolor": "white", "edgecolor": col, "alpha": 0.95},
        )

    ax0.axhline(90.0, color=C_DARK, linestyle=":", linewidth=1.2, label="Acuan SLA Layanan 90%")
    ax0.set_title("Kurva Trade-off: Kepatuhan SLA vs Utilisasi Server", fontweight="bold", fontsize=10.8)
    ax0.set_xlabel("Utilisasi Server Rata-Rata (%)")
    ax0.set_ylabel("Kepatuhan SLA ≤ 60 detik (%)")
    ax0.set_xlim(0, 88)
    ax0.set_ylim(20, 108)
    ax0.grid(True, alpha=0.28, color=C_GRID)
    ax0.legend(frameon=True, facecolor="white", edgecolor=C_GRID, loc="lower left", fontsize=8.2)

    ax1 = axes[1]
    k2 = kpi[kpi["Load_Factor"] == 2.0].copy()
    k2["_ord"] = k2["Config_Key"].map({k: i for i, k in enumerate(CONFIG_ORDER)})
    k2 = k2.sort_values("_ord")
    names = [
        "S1\nFCFS\n(c=1)",
        "S2\nPrio\n(c=1)",
        "S3\nFCFS\n(c=3)",
        "S4\nPrio\n(c=3)",
        "S5\nFCFS\n(c=8)",
        "S6\nPrio\n(c=8)",
    ]
    x = np.arange(len(names))
    w = 0.25
    gap = 0.27

    b1 = ax1.bar(x - gap, k2["SLA_Mean_Pct"], width=w, color=C_PINE, label="SLA Total ≤ 60 dtk (%)")
    b2 = ax1.bar(x, k2["SLA_P1_Mean_Pct"], width=w, color=C_TEAL, label="SLA Kelas P1 ≤ 60 dtk (%)")
    b3 = ax1.bar(x + gap, k2["Util_Mean_Pct"], width=w, color=C_AMBER, label="Utilisasi Server (%)")

    for bars in [b1, b2, b3]:
        for bar in bars:
            h = float(bar.get_height())
            lbl_h = "100" if abs(h - 100.0) < 0.05 else id_num(h, 1)
            ax1.annotate(
                lbl_h,
                (bar.get_x() + bar.get_width() / 2.0, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.0,
                fontweight="bold",
                color=C_DARK,
            )

    ax1.axhline(90.0, color=C_DARK, linestyle=":", linewidth=1.2)
    ax1.set_title("Perbandingan KPI Kunci 6 Konfigurasi pada Beban Lonjakan (k = 2x)", fontweight="bold", fontsize=10.5)
    ax1.set_xticks(x, names, fontsize=8.3)
    ax1.set_ylabel("Persentase (%)")
    ax1.set_ylim(0, 120)
    ax1.grid(True, axis="y", alpha=0.28, color=C_GRID)
    ax1.legend(frameon=True, facecolor="white", edgecolor=C_GRID, loc="upper left", fontsize=8.1)

    fig.suptitle(
        "Analisis Trade-off Kualitas Layanan (SLA) terhadap Efisiensi Kapasitas Server (6 Konfigurasi)\n"
        f"S4 (3 agen + Priority) menjaga SLA {id_num(float(s4_k2['SLA_Mean_Pct']), 1)}% sekaligus menghemat 5 dari 8 agen dibanding kondisi eksisting",
        fontsize=11.4,
        fontweight="bold",
    )
    fig.savefig(FIG_DIR / "5_tradeoff_sla_utilisasi_rekomendasi.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def create_queue_animation_gif(summary: pd.DataFrame, monitor: pd.DataFrame) -> Path:
    """Buat animasi GIF dinamika antrean bergerak (09:00-18:00, beban lonjakan k=2x, 6 konfigurasi)."""
    sc_lookup = (
        summary[summary["Load_Factor"] == 2.0][["Scenario", "Config_Key"]]
        .drop_duplicates()
        .set_index("Config_Key")["Scenario"]
        .to_dict()
    )

    k2_names = set(sc_lookup.values())
    part_m = monitor[monitor["Scenario"].isin(k2_names)]
    grouped = (
        part_m.groupby(["Scenario", "Time_Sec"])["Queue_Length"]
        .mean()
        .reset_index()
    )

    # Susun matriks waktu (109 titik = 0 s.d. 32.400 detik per 5 menit)
    time_secs = np.sort(grouped["Time_Sec"].unique().astype(float))
    x_hours = 9.0 + time_secs / 3600.0

    series_map: dict[str, np.ndarray] = {}
    for ckey in CONFIG_ORDER:
        sub = grouped[grouped["Scenario"] == sc_lookup[ckey]].set_index("Time_Sec")["Queue_Length"]
        series_map[ckey] = sub.reindex(time_secs, fill_value=0.0).to_numpy(dtype=float)

    y_max = max(float(np.max(v)) for v in series_map.values()) * 1.34
    peak_s34 = max(float(np.max(series_map["S3"])), float(np.max(series_map["S4"])))

    # Subsample setiap 2 langkah (tiap 10 menit = 55 frame) + tahan 12 frame di akhir agar mudah dibaca
    step_indices = list(range(0, len(time_secs), 2))
    if step_indices[-1] != len(time_secs) - 1:
        step_indices.append(len(time_secs) - 1)
    frame_indices = step_indices + [len(time_secs) - 1] * 12

    fig, (ax_line, ax_bar) = plt.subplots(
        1,
        2,
        figsize=(12.2, 5.1),
        gridspec_kw={"width_ratios": [1.55, 1.0]},
    )
    fig.patch.set_facecolor("white")
    fig.subplots_adjust(left=0.065, right=0.97, top=0.82, bottom=0.14, wspace=0.28)

    # Setup panel kiri (line chart progresif)
    ax_line.set_xlim(9.0, 18.0)
    ax_line.set_ylim(-0.08, y_max)
    ax_line.set_xticks(range(9, 19))
    ax_line.set_xticklabels([f"{h:02d}:00" for h in range(9, 19)], fontsize=8.3)
    ax_line.set_xlabel("Jam Operasional Shift (09:00 s.d. 18:00)", fontsize=9.2)
    ax_line.set_ylabel("Panjang Antrean Rata-Rata (panggilan)", fontsize=9.2)
    ax_line.set_title("Perkembangan Antrean Sepanjang Shift (k = 2x)", fontweight="bold", fontsize=10.5)
    ax_line.yaxis.set_major_formatter(FuncFormatter(lambda x, _: id_num(x, 1)))
    ax_line.grid(True, alpha=0.28, color=C_GRID)

    style_map = {
        "S1": ("-", 2.3),
        "S2": ("--", 2.1),
        "S3": ("-", 2.0),
        "S4": ("--", 1.8),
        "S5": (":", 2.2),
        "S6": ("-.", 1.8),
    }

    lines = {}
    dots = {}
    for ckey in CONFIG_ORDER:
        ls, lw = style_map[ckey]
        (ln,) = ax_line.plot([], [], linestyle=ls, linewidth=lw, color=CONFIG_COLORS[ckey], label=CONFIG_LABELS[ckey])
        (dt,) = ax_line.plot([], [], marker="o", markersize=6.2, color=CONFIG_COLORS[ckey], markeredgecolor="white", markeredgewidth=0.9)
        lines[ckey] = ln
        dots[ckey] = dt

    cursor_line = ax_line.axvline(9.0, color=C_CRIMSON, linestyle=":", linewidth=1.2, alpha=0.65)
    ax_line.legend(frameon=True, facecolor="white", edgecolor=C_GRID, loc="upper left", fontsize=7.8)

    clock_text = ax_line.text(
        0.97,
        0.94,
        "Jam: 09:00",
        transform=ax_line.transAxes,
        ha="right",
        va="top",
        fontsize=10.2,
        fontweight="bold",
        color=C_DARK,
        bbox={"boxstyle": "round,pad=0.32", "facecolor": "#FEF3C7", "edgecolor": C_AMBER},
    )

    # Setup panel kanan (live bar chart 6 konfigurasi)
    bar_labels = [
        "S1 (FCFS, c=1)",
        "S2 (Prio, c=1)",
        "S3 (FCFS, c=3)",
        "S4 (Prio, c=3)",
        "S5 (FCFS, c=8)",
        "S6 (Prio, c=8)",
    ]
    y_pos = np.arange(len(CONFIG_ORDER))[::-1]
    bars = ax_bar.barh(
        y_pos,
        np.zeros(len(CONFIG_ORDER)),
        height=0.60,
        color=[CONFIG_COLORS[k] for k in CONFIG_ORDER],
        alpha=0.88,
        edgecolor=C_DARK,
        linewidth=0.7,
    )
    val_texts = [
        ax_bar.text(0.03, y_p, "0,00", va="center", ha="left", fontsize=8.4, fontweight="bold", color=C_DARK)
        for y_p in y_pos
    ]
    ax_bar.set_yticks(y_pos, bar_labels, fontsize=8.5)
    ax_bar.set_xlim(0.0, y_max * 1.12)
    ax_bar.set_xlabel("Antrean Rata-Rata Saat Ini (panggilan)", fontsize=9.2)
    ax_bar.set_title("Perbandingan Real-Time 6 Konfigurasi", fontweight="bold", fontsize=10.5)
    ax_bar.xaxis.set_major_formatter(FuncFormatter(lambda x, _: id_num(x, 1)))
    ax_bar.grid(True, axis="x", alpha=0.28, color=C_GRID)

    fig.suptitle(
        "Animasi Simulasi Antrean Customer Service Digital PhoneNow (100 Replikasi, Beban Lonjakan k = 2x)\n"
        f"1 agen (S1/S2) menumpuk hingga > 2 panggilan, 3 agen (S3/S4) tetap stabil ≤ {id_num(peak_s34, 2)}, dan 8 agen (S5/S6) tepat 0,00",
        fontsize=11.0,
        fontweight="bold",
        y=0.96,
    )

    def update(frame_num: int):
        idx = frame_indices[frame_num]
        cur_hr = x_hours[idx]
        total_min = int(round(time_secs[idx] / 60.0))
        hh = 9 + total_min // 60
        mm = total_min % 60

        cursor_line.set_xdata([cur_hr, cur_hr])
        clock_text.set_text(f"Jam Shift: {hh:02d}:{mm:02d}")

        for i, ckey in enumerate(CONFIG_ORDER):
            ys = series_map[ckey][: idx + 1]
            xs = x_hours[: idx + 1]
            cur_val = float(ys[-1])
            lines[ckey].set_data(xs, ys)
            dots[ckey].set_data([cur_hr], [cur_val])
            bars[i].set_width(cur_val)
            val_texts[i].set_position((cur_val + y_max * 0.025, y_pos[i]))
            val_texts[i].set_text(id_num(cur_val, 2))

        return [*lines.values(), *dots.values(), cursor_line, clock_text, *bars, *val_texts]

    anim = FuncAnimation(fig, update, frames=len(frame_indices), interval=120, blit=False)
    gif_path = FIG_DIR / "6_animasi_dinamika_antrean.gif"
    anim.save(gif_path, writer=PillowWriter(fps=8), dpi=130)
    plt.close(fig)
    return gif_path


def main() -> None:
    summary = attach_config_key(pd.read_csv(OUTPUT_DIR / "simulation_summary.csv"))
    events = pd.read_csv(OUTPUT_DIR / "simulation_results.csv")
    monitor = pd.read_csv(OUTPUT_DIR / "simulation_queue_monitor.csv")
    oper_val = pd.read_csv(OUTPUT_DIR / "theoretical_validation.csv")
    steady_val = pd.read_csv(OUTPUT_DIR / "steady_state_theoretical_validation.csv")

    kpi = build_kpi_table(summary, events, monitor)
    paired = build_paired_comparisons(summary)
    val_df = build_validation_summary(steady_val, oper_val)

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    kpi.to_csv(OUTPUT_DIR / "kpi_18_kombinasi.csv", index=False)
    paired.to_csv(OUTPUT_DIR / "perbandingan_berpasangan_crn.csv", index=False)
    val_df.to_csv(OUTPUT_DIR / "validasi_teori_ringkas.csv", index=False)

    plot_1_boxplot(summary, kpi)
    plot_2_dinamika_shift(summary, monitor)
    plot_3_prioritas_dan_crn(kpi, paired)
    plot_4_validasi_dan_little(val_df, kpi)
    plot_5_tradeoff_rekomendasi(kpi)
    gif_path = create_queue_animation_gif(summary, monitor)

    kpi_cols = [
        "Config_Key",
        "Load_Factor",
        "Throughput_Mean",
        "Wq_Mean_Sec",
        "Wq_CI95_Sec",
        "Wq_P95_Call_Sec",
        "Wq_P1_Mean_Sec",
        "Wq_P2_Mean_Sec",
        "SLA_Mean_Pct",
        "SLA_P1_Mean_Pct",
        "Util_Mean_Pct",
        "Lq_Exact_Shift",
        "Lq_Little_Formula",
        "MaxQ_Mean",
    ]
    paired_cols = [
        "Perbandingan",
        "Load_Factor",
        "Delta_Wq_All_Sec",
        "Sig_Wq_All",
        "Delta_Wq_P1_Sec",
        "Sig_Wq_P1",
        "Delta_Wq_P2_Sec",
        "Sig_Wq_P2",
        "Delta_SLA_PP",
        "Delta_SLA_P1_PP",
        "Delta_Util_PP",
    ]
    val_cols = [
        "Config_Key",
        "Load_Factor",
        "Wq_Teori_Sec",
        "Wq_Operasional_Mean_Sec",
        "Teori_Masuk_CI95_Operasional",
        "Wq_SteadyState_Mean_Sec",
        "Error_Relatif_SteadyState_Pct",
        "Teori_Masuk_CI95_SteadyState",
        "Wq_Teori_P1_Sec",
        "Wq_SteadyState_P1_Sec",
    ]

    report_lines = [
        "RINGKASAN ANALISIS SIMULASI CUSTOMER SERVICE DIGITAL (KELOMPOK 4)",
        f"Total baris event log operasional : {len(events):,} panggilan",
        f"Total baris monitor antrean       : {len(monitor):,} cuplikan",
        f"Total replikasi operasional       : {len(summary):,} (18 kombinasi x 100 replikasi)",
        "",
        "1. TABEL KPI 18 KOMBINASI SKENARIO (MODEL EKSPONENSIAL KONSTAN / POISSON HOMOGEN)",
        kpi[kpi_cols].round(3).to_string(index=False),
        "",
        "2. UJI SELISIH BERPASANGAN PER SEED (COMMON RANDOM NUMBERS, n=100)",
        paired[paired_cols].round(3).to_string(index=False),
        "",
        "3. RINGKASAN VALIDASI TEORI (OPERASIONAL 1 SHIFT VS STEADY-STATE WARM-UP 9 JAM)",
        val_df[val_cols].round(3).to_string(index=False),
    ]
    report_text = "\n".join(report_lines) + "\n"
    (OUTPUT_DIR / "ringkasan_analisis.txt").write_text(report_text, encoding="utf-8")
    print(report_text)
    print(f"Seluruh tabel CSV, 5 grafik PNG, dan 1 animasi GIF ({gif_path.name}) tersimpan di: {FIG_DIR}")


if __name__ == "__main__":
    main()
