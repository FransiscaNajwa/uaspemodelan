"""Fitting distribusi, statistik kalibrasi, CI Monte Carlo, dan validasi teori antrean.

File ini memakai dataset PhoneNow, konfigurasi dari konfigurasi_simulasi.py, serta hasil
replikasi ``outputs/simulation_summary.csv``. Dapat dijalankan langsung dengan:
    python analisis_model.py

Rumus teori:
- S1 M/G/1 FCFS: Pollaczek-Khinchine.
- S2 M/G/1 non-preemptive priority: rumus Cobham untuk dua kelas.
- S3 dan S5-FCFS M/G/c: Erlang C dengan koreksi Allen-Cunneen.
- S4 Priority c=3 dan S6 Priority c=8: tidak diberi pembanding teori karena tidak ada rumus tertutup
  sederhana yang digunakan; evaluasi dilakukan lewat simulasi.
"""

from __future__ import annotations

import math
import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from konfigurasi_simulasi import SimConfig, load_scenarios


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "call-center-dataset" / "01 Call-Center-Dataset.xlsx"
OUTPUT_DIR = BASE_DIR / "outputs"

SIM_CONFIG = SimConfig()
OBSERVATION_DAYS = SIM_CONFIG.observation_days
SHIFT_HOURS = SIM_CONFIG.shift_hours
SERVICE_MIN_SEC = SIM_CONFIG.service_min_seconds
SERVICE_MAX_SEC = SIM_CONFIG.service_max_seconds
SLA_SECONDS = SIM_CONFIG.sla_seconds
HIGH_PRIORITY_TOPICS = SIM_CONFIG.high_priority_topics
KS_BOOTSTRAP_SAMPLES = 499
FIT_DISTRIBUTIONS = (
    ("Uniform", stats.uniform),
    ("Weibull", stats.weibull_min),
    ("Gamma", stats.gamma),
    ("Lognormal", stats.lognorm),
    ("Eksponensial", stats.expon),
)


def read_dataset() -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Dataset tidak ditemukan: {DATA_PATH}")
    raw = pd.read_excel(DATA_PATH, sheet_name=0)

    answered = raw.loc[raw["Answered (Y/N)"].astype(str).str.upper() == "Y"].copy()
    service = pd.to_timedelta(answered["AvgTalkDuration"].astype(str), errors="coerce")
    service_seconds = service.dt.total_seconds().dropna().to_numpy(dtype=float)
    if not len(service_seconds):
        raise ValueError("Tidak ada durasi layanan valid pada dataset.")

    stamps = pd.to_datetime(
        raw["Date"].astype(str).str.strip() + " " + raw["Time"].astype(str).str.strip(),
        errors="coerce",
    )
    timestamp_rows = pd.DataFrame({"timestamp": stamps}).dropna()
    timestamp_rows["date"] = timestamp_rows["timestamp"].dt.date
    timestamp_rows = timestamp_rows.sort_values(["date", "timestamp"], kind="stable")
    # Pertahankan setiap panggilan, termasuk beberapa panggilan dengan timestamp sama.
    # Selisih lintas tanggal dikeluarkan agar jeda malam/hari non-operasional tidak
    # dianggap sebagai waktu antar-kedatangan selama sistem beroperasi.
    within_day_gaps = timestamp_rows.groupby("date", sort=False)["timestamp"].diff()
    interarrival_seconds = within_day_gaps.dt.total_seconds().dropna().to_numpy(dtype=float)
    if np.any(interarrival_seconds < 0):
        raise ValueError("Timestamp dataset tidak terurut setelah pengelompokan tanggal.")
    return raw, service_seconds, interarrival_seconds


def arrival_count_diagnostics(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Assess a homogeneous Poisson assumption using 9 x 1-hour bins per day."""
    stamps = pd.to_datetime(
        raw["Date"].astype(str).str.strip() + " " + raw["Time"].astype(str).str.strip(),
        errors="coerce",
    )
    data = pd.DataFrame({"Timestamp": stamps}).dropna()
    data["Tanggal"] = data["Timestamp"].dt.date
    hour = data["Timestamp"].dt.hour
    at_close = (hour == 18) & (data["Timestamp"].dt.minute == 0) & (data["Timestamp"].dt.second == 0)
    in_window = ((hour >= 9) & (hour < 18)) | at_close
    off_window_count = int((~in_window).sum())
    data = data.loc[in_window].copy()
    data["Jam_Bin"] = data["Timestamp"].dt.hour.clip(upper=17)

    dates = sorted(data["Tanggal"].unique())
    operating_hours = list(range(9, 18))
    grid = pd.MultiIndex.from_product([dates, operating_hours], names=["Tanggal", "Jam_Bin"])
    counts = data.groupby(["Tanggal", "Jam_Bin"]).size().reindex(grid, fill_value=0)
    bin_table = counts.rename("Jumlah_Kedatangan").reset_index()

    n_bins = len(bin_table)
    daily_counts = data.groupby("Tanggal").size()
    daily_mean = float(daily_counts.mean())
    daily_variance = float(daily_counts.var(ddof=1))
    daily_dispersion = daily_variance / daily_mean if daily_mean > 0 else np.nan
    daily_excess_variance = daily_variance - daily_mean
    daily_gamma_shape = daily_mean**2 / daily_excess_variance if daily_excess_variance > 0 else np.nan
    mean_count = float(counts.mean())
    variance_count = float(counts.var(ddof=1))
    dispersion = variance_count / mean_count if mean_count > 0 else np.nan
    hourly_totals = bin_table.groupby("Jam_Bin")["Jumlah_Kedatangan"].sum().reindex(operating_hours)
    hourly_expected = float(hourly_totals.sum() / len(operating_hours))
    hour_stat = float((((hourly_totals - hourly_expected) ** 2) / hourly_expected).sum())
    hour_p = float(stats.chi2.sf(hour_stat, df=len(operating_hours) - 1))

    # Pearson GOF with upper count categories pooled so expected cell counts are >=5.
    count_values = counts.to_numpy(dtype=int)
    cutoff = 1
    while n_bins * stats.poisson.pmf(cutoff, mean_count) >= 5:
        cutoff += 1
    observed = [int(np.count_nonzero(count_values == k)) for k in range(cutoff)]
    observed.append(int(np.count_nonzero(count_values >= cutoff)))
    expected = [float(n_bins * stats.poisson.pmf(k, mean_count)) for k in range(cutoff)]
    expected.append(float(n_bins * stats.poisson.sf(cutoff - 1, mean_count)))
    poisson_stat = float(np.sum((np.asarray(observed) - expected) ** 2 / expected))
    poisson_df = len(observed) - 2  # categories - 1 - one estimated lambda
    poisson_p_numeric = float(stats.chi2.sf(poisson_stat, df=poisson_df)) if poisson_df > 0 else np.nan
    poisson_p: float | str = (
        "<1e-300" if poisson_p_numeric == 0.0 else poisson_p_numeric
    )

    diagnostics = pd.DataFrame(
        [
            ("Jumlah hari teramati", len(dates), "hari", "Tanggal dengan timestamp valid"),
            ("Lama tiap bin", 1, "jam", "Bin clock-hour 09.00–18.00; 18.00 tepat masuk bin terakhir"),
            ("Jumlah bin hari-jam", n_bins, "bin", "Semua kombinasi tanggal x 9 jam; termasuk bin nol"),
            ("Kedatangan di luar jendela 09.00–18.00", off_window_count, "panggilan", "Tidak masuk uji karena paparan model 9 jam per hari"),
            ("Mean kedatangan per bin", mean_count, "panggilan/jam", "Jumlah seluruh kedatangan / jumlah bin"),
            ("Varians kedatangan per bin", variance_count, "panggilan^2", "Varians sampel hitungan bin"),
            ("Indeks dispersi", dispersion, "rasio", "Varians / mean; Poisson homogen mengharapkan sekitar 1"),
            ("Uji Poisson Pearson chi-square", poisson_stat, "statistik chi-square", f"df={poisson_df}; kategori atas digabung; lambda diestimasi dari data"),
            ("p-value uji Poisson Pearson", poisson_p, "p-value", "p kecil menunjukkan hitungan bin tidak sesuai Poisson homogen"),
            ("Uji kesamaan intensitas antar jam", hour_stat, "statistik chi-square", f"df={len(operating_hours)-1}; frekuensi total per jam dibandingkan sama"),
            ("p-value kesamaan intensitas antar jam", hour_p, "p-value", "p kecil menunjukkan indikasi laju berubah menurut jam"),
            ("Mean jumlah panggilan per hari", daily_mean, "panggilan/hari", "Hitungan pada 90 tanggal pengamatan"),
            ("Varians jumlah panggilan per hari", daily_variance, "panggilan^2", "Varians sampel hitungan harian"),
            ("Indeks dispersi harian", daily_dispersion, "rasio", "Varians harian / mean harian; Poisson homogen mengharapkan sekitar 1"),
            ("Shape Gamma-Poisson historis (diagnostik saja)", daily_gamma_shape, "shape", "Statistik diagnostik hitungan harian; tidak dipakai untuk membangkitkan kedatangan DES"),
        ],
        columns=["Diagnostik", "Nilai", "Satuan", "Definisi"],
    )
    hourly = (
        bin_table.groupby("Jam_Bin")["Jumlah_Kedatangan"]
        .agg(Jumlah_Panggilan="sum", Rata_Rata_Per_Hari="mean", Varians_Per_Hari="var")
        .reset_index()
    )
    hourly["Jam"] = hourly["Jam_Bin"].map(lambda h: f"{h:02d}:00-{h+1:02d}:00")
    overall_hourly_mean = float(hourly["Jumlah_Panggilan"].sum() / (len(dates) * len(operating_hours)))
    hourly["Laju_Estimasi_Panggilan_Per_Jam"] = hourly["Rata_Rata_Per_Hari"]
    hourly["Faktor_Laju_dari_Rata_Rata"] = hourly["Rata_Rata_Per_Hari"] / overall_hourly_mean
    return diagnostics, hourly

def fit_distribution_candidates(sample: np.ndarray, component: str) -> pd.DataFrame:
    """Fit kandidat distribusi; K-S dikalibrasi dengan bootstrap parametris."""
    all_x = np.asarray(sample, dtype=float)
    all_x = all_x[np.isfinite(all_x)]
    zero_ties = int(np.count_nonzero(all_x == 0)) if component.startswith("Interarrival") else 0
    # Distribusi kandidat kontinu hanya dapat difit pada jeda positif. Jeda nol
    # tetap dihitung dan dilaporkan sebagai ikatan timestamp, bukan dihapus diam-diam.
    x = all_x[all_x > 0] if component.startswith("Interarrival") else all_x
    if len(x) < 2:
        raise ValueError(f"Sampel {component} terlalu kecil untuk fitting.")
    rows: list[dict[str, Any]] = []
    bootstrap_rng = np.random.default_rng(73021)

    for label, distribution in FIT_DISTRIBUTIONS:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                if label == "Uniform":
                    # Uniform MLE memakai batas bawah dan rentang sampel.
                    params = tuple(float(p) for p in distribution.fit(x))
                    parameter_count = len(params)
                    shape_names = distribution.shapes.split(", ") if distribution.shapes else []
                    guess = dict(zip([*shape_names, "loc", "scale"], params))
                    goodness = stats.goodness_of_fit(
                        distribution,
                        x,
                        guessed_params=guess,
                        statistic="ks",
                        n_mc_samples=KS_BOOTSTRAP_SAMPLES,
                        rng=bootstrap_rng,
                    )
                else:
                    # Durasi dan antar-kedatangan berdukungan non-negatif; tetapkan
                    # loc=0 agar bentuk standar distribusi diuji tanpa shift ekstra.
                    params = tuple(float(p) for p in distribution.fit(x, floc=0.0))
                    shape_names = distribution.shapes.split(", ") if distribution.shapes else []
                    parameter_count = len(params) - 1
                    guess = dict(zip([*shape_names, "scale"], [*params[:-2], params[-1]]))
                    goodness = stats.goodness_of_fit(
                        distribution,
                        x,
                        known_params={"loc": 0.0},
                        guessed_params=guess,
                        statistic="ks",
                        n_mc_samples=KS_BOOTSTRAP_SAMPLES,
                        rng=bootstrap_rng,
                    )
            ks = float(goodness.statistic)
            critical = float(np.quantile(goodness.null_distribution, 0.95))
            log_likelihood = float(np.sum(distribution.logpdf(x, *params)))
            aic = 2.0 * parameter_count - 2.0 * log_likelihood
            if not np.isfinite(aic):
                aic = np.inf
            rows.append(
                {
                    "Komponen": component,
                    "n": len(x),
                    "n_interval_nol": zero_ties,
                    "Proporsi_interval_nol": zero_ties / len(all_x) if len(all_x) else np.nan,
                    "Distribusi": label,
                    "Statistik_KS": ks,
                    "Nilai_Kritis_KS_5pct": critical,
                    "P_Value_KS_Bootstrap": float(goodness.pvalue),
                    "Lolos_KS": bool(goodness.pvalue >= 0.05),
                    "AIC": aic,
                    "Parameter_Fit_Scipy": ", ".join(f"{p:.6g}" for p in params),
                    "Jumlah_Parameter": parameter_count,
                    "Metode_KS": f"Bootstrap parametrik, {KS_BOOTSTRAP_SAMPLES} sampel; parameter di-fit ulang",
                }
            )
        except Exception as exc:
            rows.append(
                {
                    "Komponen": component,
                    "n": len(x),
                    "n_interval_nol": zero_ties,
                    "Proporsi_interval_nol": zero_ties / len(all_x) if len(all_x) else np.nan,
                    "Distribusi": label,
                    "Statistik_KS": np.nan,
                    "Nilai_Kritis_KS_5pct": np.nan,
                    "P_Value_KS_Bootstrap": np.nan,
                    "Lolos_KS": False,
                    "AIC": np.inf,
                    "Parameter_Fit_Scipy": f"FIT ERROR: {exc}",
                    "Jumlah_Parameter": np.nan,
                    "Metode_KS": f"Bootstrap parametrik, {KS_BOOTSTRAP_SAMPLES} sampel; parameter di-fit ulang",
                }
            )
    return pd.DataFrame(rows)


def calibration_statistics(
    raw: pd.DataFrame, service_seconds: np.ndarray, interarrival_seconds: np.ndarray
) -> tuple[pd.DataFrame, float, float]:
    n_calls = int(raw["Call Id"].notna().sum())
    answered = int((raw["Answered (Y/N)"].astype(str).str.upper() == "Y").sum())
    not_answered = int((raw["Answered (Y/N)"].astype(str).str.upper() == "N").sum())
    exposure_sec = OBSERVATION_DAYS * SHIFT_HOURS * 3600.0
    lambda_base = n_calls / exposure_sec

    a, b = SERVICE_MIN_SEC, SERVICE_MAX_SEC
    service_mean_model = (a + b) / 2.0
    service_variance_model = (b - a) ** 2 / 12.0
    service_sd_model = math.sqrt(service_variance_model)
    service_second_moment_model = service_variance_model + service_mean_model**2
    cv_model = service_sd_model / service_mean_model

    topics = raw["Topic"].astype(str).value_counts()
    high_count = int(topics.reindex(HIGH_PRIORITY_TOPICS, fill_value=0).sum())
    high_share = high_count / n_calls

    rows = [
        ("Jumlah panggilan", n_calls, "panggilan", "Dataset PhoneNow"),
        ("Panggilan dijawab", answered, "panggilan", "Dataset PhoneNow"),
        ("Panggilan tidak dijawab", not_answered, "panggilan", "Tidak dianggap abandonment"),
        ("Lama pengamatan", OBSERVATION_DAYS, "hari", "Konfigurasi kode"),
        ("Jam layanan per hari", SHIFT_HOURS, "jam", "Konfigurasi kode"),
        ("Lambda dasar", lambda_base * 3600.0, "panggilan/jam", "Jumlah panggilan / paparan waktu"),
        ("Lambda dasar", lambda_base, "panggilan/detik", "Jumlah panggilan / paparan waktu"),
        ("Mean interarrival dalam tanggal", float(np.mean(interarrival_seconds)), "detik", "Jeda setiap panggilan dalam tanggal yang sama; jeda lintas tanggal dikeluarkan"),
        ("n interarrival dalam tanggal", len(interarrival_seconds), "interval", "Semua panggilan dihitung; termasuk interval nol untuk timestamp sama"),
        ("Interarrival nol", int(np.count_nonzero(interarrival_seconds == 0)), "interval", "Timestamp panggilan sama; interval nol tidak masuk fit distribusi kontinu"),
        ("Proporsi interarrival nol", float(np.mean(interarrival_seconds == 0)), "proporsi", "Dilaporkan terpisah; fitting lima distribusi bersyarat pada interval positif"),
        ("Mean layanan empiris", float(np.mean(service_seconds)), "detik", "Durasi panggilan dijawab"),
        ("SD layanan empiris", float(np.std(service_seconds, ddof=1)), "detik", "Durasi panggilan dijawab"),
        ("Layanan Uniform: minimum", a, "detik", "Konfigurasi kode"),
        ("Layanan Uniform: maksimum", b, "detik", "Konfigurasi kode"),
        ("E[S] model", service_mean_model, "detik", "Uniform(a,b): (a+b)/2"),
        ("Var[S] model", service_variance_model, "detik^2", "Uniform(a,b): (b-a)^2/12"),
        ("SD[S] model", service_sd_model, "detik", "Akar Var[S]"),
        ("E[S^2] model", service_second_moment_model, "detik^2", "Var[S] + E[S]^2"),
        ("CV layanan model", cv_model, "rasio", "SD[S] / E[S]"),
        ("Proporsi P1", high_share, "proporsi", "Payment related + Technical Support"),
        ("Proporsi P2", 1.0 - high_share, "proporsi", "Topik lain"),
    ]
    table = pd.DataFrame(rows, columns=["Statistik", "Nilai", "Satuan", "Sumber/Definisi"])
    return table, lambda_base, high_share


def erlang_c(offered_load: float, servers: int) -> float:
    if offered_load < 0 or servers < 1 or offered_load >= servers:
        return np.nan
    terms = [offered_load**n / math.factorial(n) for n in range(servers)]
    tail = offered_load**servers / math.factorial(servers) * servers / (servers - offered_load)
    return tail / (sum(terms) + tail)


def theoretical_wait(
    scenario_id: str,
    discipline: str,
    agents: int,
    factor: float,
    lambda_base: float,
    high_share: float,
) -> dict[str, Any]:
    lam = lambda_base * factor
    mean_s = (SERVICE_MIN_SEC + SERVICE_MAX_SEC) / 2.0
    variance_s = (SERVICE_MAX_SEC - SERVICE_MIN_SEC) ** 2 / 12.0
    second_moment = variance_s + mean_s**2
    cv_squared = variance_s / mean_s**2
    offered_load = lam * mean_s
    rho = offered_load / agents
    stable = offered_load < agents

    model = "Tidak tersedia"
    p_wait = np.nan
    wq = np.nan
    wq_p1 = np.nan
    wq_p2 = np.nan

    if stable and scenario_id == "S1":
        model = "Pollaczek-Khinchine M/G/1"
        wq = lam * second_moment / (2.0 * (1.0 - offered_load))
    elif stable and scenario_id == "S2":
        model = "Cobham non-preemptive M/G/1 priority"
        rho_p1 = offered_load * high_share
        residual_work = lam * second_moment / 2.0
        wq_p1 = residual_work / (1.0 - rho_p1)
        wq_p2 = residual_work / ((1.0 - rho_p1) * (1.0 - offered_load))
        wq = high_share * wq_p1 + (1.0 - high_share) * wq_p2
    elif stable and (
        scenario_id == "S3"
        or (scenario_id == "S5 (real case)" and discipline.strip().lower() == "fcfs")
    ):
        model = "Erlang C + Allen-Cunneen M/G/c"
        p_wait = erlang_c(offered_load, agents)
        service_rate = 1.0 / mean_s
        wq = ((1.0 + cv_squared) / 2.0) * p_wait / (agents * service_rate - lam)
    elif scenario_id == "S4" or (
        scenario_id == "S6 (real case)" and discipline.strip().lower() == "priority"
    ):
        model = "Tidak ada rumus tertutup yang dipakai (Priority multi-server)"

    return {
        "Scenario_ID": scenario_id,
        "Queue_Discipline": discipline,
        "Num_Agents": agents,
        "Load_Factor": factor,
        "Lambda_per_Hour": lam * 3600.0,
        "Offered_Load_Erlang": offered_load,
        "Utilization_Per_Server_Theory": rho,
        "Stable_Theory": stable,
        "Theory_Model": model,
        "ErlangC_Probability_Wait": p_wait,
        "Theory_Wait_P1_Sec": wq_p1,
        "Theory_Wait_P2_Sec": wq_p2,
        "Theory_Wait_Overall_Sec": wq,
    }


def summarize_replications(summary: pd.DataFrame) -> pd.DataFrame:
    group_cols = ["Scenario_ID", "Queue_Discipline", "Num_Agents", "Load_Factor"]
    metrics = [
        "Avg_Wait_All_Sec",
        "Avg_Wait_P1_Sec",
        "Avg_Wait_P2_Sec",
        "SLA_Compliance_Pct",
        "SLA_P1_Pct",
        "SLA_P2_Pct",
        "Agent_Utilization_Pct",
        "Max_Queue_Length",
    ]
    rows = []
    for keys, group in summary.groupby(group_cols, sort=False):
        row: dict[str, Any] = dict(zip(group_cols, keys))
        n = len(group)
        row["Replications"] = n
        for metric in metrics:
            values = group[metric].dropna().astype(float)
            mean = float(values.mean()) if len(values) else np.nan
            sd = float(values.std(ddof=1)) if len(values) > 1 else 0.0
            critical = float(stats.t.ppf(0.975, len(values) - 1)) if len(values) > 1 else np.nan
            half_width = critical * sd / math.sqrt(len(values)) if len(values) > 1 else np.nan
            row[f"{metric}_Mean"] = mean
            row[f"{metric}_SD"] = sd
            row[f"{metric}_CI95_Low"] = mean - half_width if np.isfinite(half_width) else np.nan
            row[f"{metric}_CI95_High"] = mean + half_width if np.isfinite(half_width) else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def create_theory_validation(
    summary: pd.DataFrame,
    lambda_base: float,
    high_share: float,
    simulation_condition: str | None = None,
) -> pd.DataFrame:
    reps = summarize_replications(summary)
    theory_rows = [
        theoretical_wait(
            scenario.scenario_id,
            scenario.queue_discipline,
            scenario.agents,
            scenario.load_factor,
            lambda_base,
            high_share,
        )
        for scenario in load_scenarios()
    ]
    theory = pd.DataFrame(theory_rows)
    merged = theory.merge(
        reps,
        on=["Scenario_ID", "Queue_Discipline", "Num_Agents", "Load_Factor"],
        how="left",
    )
    sim_mean_col = "Avg_Wait_All_Sec_Mean"
    sim_low_col = "Avg_Wait_All_Sec_CI95_Low"
    sim_high_col = "Avg_Wait_All_Sec_CI95_High"
    merged["Theory_Minus_Sim_Mean_Sec"] = merged["Theory_Wait_Overall_Sec"] - merged[sim_mean_col]
    merged["Abs_Difference_Sec"] = merged["Theory_Minus_Sim_Mean_Sec"].abs()
    merged["Theory_Within_Simulation_CI95"] = (
        (merged["Theory_Wait_Overall_Sec"] >= merged[sim_low_col])
        & (merged["Theory_Wait_Overall_Sec"] <= merged[sim_high_col])
    )
    merged["Theory_Within_CI95_or_1sec"] = (
        (merged["Theory_Wait_Overall_Sec"] >= merged[sim_low_col] - 1.0)
        & (merged["Theory_Wait_Overall_Sec"] <= merged[sim_high_col] + 1.0)
    )
    for class_label, theory_col, metric_prefix in (
        ("P1", "Theory_Wait_P1_Sec", "Avg_Wait_P1_Sec"),
        ("P2", "Theory_Wait_P2_Sec", "Avg_Wait_P2_Sec"),
    ):
        mean_col = f"{metric_prefix}_Mean"
        low_col = f"{metric_prefix}_CI95_Low"
        high_col = f"{metric_prefix}_CI95_High"
        merged[f"Theory_Minus_Sim_{class_label}_Sec"] = merged[theory_col] - merged[mean_col]
        within_ci = (merged[theory_col] >= merged[low_col]) & (merged[theory_col] <= merged[high_col])
        merged[f"Theory_{class_label}_Within_Simulation_CI95"] = within_ci.where(
            merged[theory_col].notna(), np.nan
        )
    merged["Theory_Condition"] = (
        "Steady-state M/G/1 atau pendekatan M/G/c dengan laju rata-rata konstan"
    )
    merged["Simulation_Condition"] = (
        simulation_condition
        or "Satu shift 9 jam; sistem kosong; waktu antar-kedatangan Eksponensial dengan laju konstan; tanpa warm-up"
    )
    merged["Comparison_Note"] = (
        "Validasi khusus memakai waktu antar-kedatangan Eksponensial dengan laju konstan dan warm-up untuk menyamai asumsi teori; Allen-Cunneen tetap pendekatan."
        if simulation_condition
        else "Simulasi operasional juga memakai waktu antar-kedatangan Eksponensial dengan laju konstan; perbandingan teori tetap memperhatikan kondisi awal kosong dan tidak adanya warm-up."
    )
    return merged


def compare_s4_priority_with_s3_fcfs(summary: pd.DataFrame) -> pd.DataFrame:
    """Paired S4-vs-S3 comparison using common replication seeds."""
    metrics = [
        "Avg_Wait_All_Sec",
        "Avg_Wait_P1_Sec",
        "Avg_Wait_P2_Sec",
        "SLA_Compliance_Pct",
        "SLA_P1_Pct",
        "SLA_P2_Pct",
        "Agent_Utilization_Pct",
        "Max_Queue_Length",
    ]
    rows: list[dict[str, Any]] = []
    left = summary.loc[summary["Scenario_ID"] == "S3"].copy()
    right = summary.loc[summary["Scenario_ID"] == "S4"].copy()
    join_cols = ["Load_Factor", "Replication", "Random_Seed"]
    paired = left.merge(right, on=join_cols, suffixes=("_S3_FCFS", "_S4_Priority"))
    for factor, group in paired.groupby("Load_Factor", sort=True):
        for metric in metrics:
            a = group[f"{metric}_S4_Priority"].astype(float)
            b = group[f"{metric}_S3_FCFS"].astype(float)
            delta = (a - b).dropna()
            n = len(delta)
            mean = float(delta.mean()) if n else np.nan
            sd = float(delta.std(ddof=1)) if n > 1 else np.nan
            half = float(stats.t.ppf(0.975, n - 1) * sd / math.sqrt(n)) if n > 1 else np.nan
            rows.append(
                {
                    "Perbandingan": "S4 Priority (c=3) - S3 FCFS (c=3)",
                    "Load_Factor": factor,
                    "Metrik": metric,
                    "Satuan_Arah_Selisih": "S4 minus S3; negatif berarti nilai S4 lebih rendah",
                    "Pasangan_Replikasi": n,
                    "Rata_Rata_Selisih": mean,
                    "CI95_Bawah": mean - half if np.isfinite(half) else np.nan,
                    "CI95_Atas": mean + half if np.isfinite(half) else np.nan,
                }
            )
    return pd.DataFrame(rows)


def metric_definitions() -> pd.DataFrame:
    rows = [
        ("Avg_Wait_All_Sec", "Rata-rata Arrival ke Service_Start untuk panggilan yang datang pada jendela ukur."),
        ("Avg_Wait_P1_Sec / Avg_Wait_P2_Sec", "Rata-rata waktu tunggu untuk panggilan kelas P1/P2 yang datang pada jendela ukur."),
        ("SLA_Compliance_Pct", "Persentase panggilan dengan waktu tunggu <= 60 detik; dihitung keseluruhan/P1/P2."),
        ("Agent_Utilization_Pct", "Total waktu agen sibuk yang overlap dengan jendela ukur dibagi jumlah agen x durasi jendela ukur."),
        ("Max_Queue_Length", "Panjang maksimum antrean menunggu, diperbarui pada setiap kedatangan setelah request resource masuk; tidak termasuk yang sedang dilayani."),
        ("Queue_Length_On_Arrival", "Jumlah yang sudah menunggu tepat sebelum panggilan saat itu mengajukan request."),
        ("In_System_At_Close", "Panggilan kohor jendela ukur yang selesai setelah akhir jendela ukur; semua tetap diproses sampai selesai."),
        ("KPI window", "KPI kohor memakai panggilan yang datang dalam jendela ukur; utilitas memakai overlap waktu layanan."),
    ]
    return pd.DataFrame(rows, columns=["Metrik", "Definisi"])


def analysis_method_notes() -> pd.DataFrame:
    rows = [
        ("Uji K-S", f"Bootstrap parametrik {KS_BOOTSTRAP_SAMPLES} sampel; parameter di-fit ulang; seed bootstrap 73021."),
        ("Ketelitian p bootstrap", f"Resolusi Monte Carlo sekitar 1/{KS_BOOTSTRAP_SAMPLES + 1} = {1/(KS_BOOTSTRAP_SAMPLES + 1):.4f}; nilai p di dekat 0,05 perlu ditafsirkan hati-hati."),
        ("Parameter distribusi", "Uniform mengestimasi lokasi dan skala; Weibull, Gamma, Lognormal, dan Eksponensial difit dengan loc=0."),
        ("Interarrival nol", "Semua baris panggilan dipertahankan. Interval nol dilaporkan, sedangkan kandidat kontinu diuji bersyarat pada interval positif."),
        ("Model kedatangan DES", "Waktu antar-kedatangan Eksponensial dengan rate konstan lambda hasil total panggilan dibagi paparan 90 x 9 jam, kemudian dikalikan faktor beban dari konfigurasi kode."),
        ("Keterbatasan asumsi kedatangan", "Diagnostik data menunjukkan dispersi hitungan berlebih dan indikasi perbedaan antarjam; model tetap memakai laju konstan sesuai rancangan eksperimen dan hasil ditafsirkan dengan batasan ini."),
        ("Panjang antrean maksimum", "Dihitung pada setiap event kedatangan setelah request masuk; monitor berkala hanya untuk deret waktu, bukan untuk menentukan maksimum."),
        ("Validasi teori", "Eksperimen operasional memakai jeda Eksponensial dengan laju konstan mulai dari sistem kosong; eksperimen pembanding teori memakai laju yang sama dengan warm-up 9 jam. Allen-Cunneen tetap pendekatan; Priority multi-server tidak memakai rumus tertutup."),
    ]
    return pd.DataFrame(rows, columns=["Topik", "Metode_dan_Batasan"])


def run_model_analysis() -> dict[str, Path]:
    raw, service_seconds, interarrival_seconds = read_dataset()
    fit = pd.concat(
        [
            fit_distribution_candidates(service_seconds, "Waktu layanan (detik)"),
            fit_distribution_candidates(interarrival_seconds, "Interarrival positif dalam tanggal (detik)"),
        ],
        ignore_index=True,
    )
    stats_table, lambda_base, high_share = calibration_statistics(raw, service_seconds, interarrival_seconds)
    arrival_diagnostics, hourly_arrivals = arrival_count_diagnostics(raw)

    summary_path = OUTPUT_DIR / "simulation_summary.csv"
    if not summary_path.exists():
        raise FileNotFoundError(
            f"Hasil replikasi belum ada: {summary_path}. Jalankan simulasi_cs.py terlebih dahulu."
        )
    simulation_summary = pd.read_csv(summary_path)
    steady_summary_path = OUTPUT_DIR / "steady_state_validation_simulation.csv"
    if not steady_summary_path.exists():
        raise FileNotFoundError(
            f"Hasil validasi steady-state belum ada: {steady_summary_path}. "
            "Jalankan simulasi_cs.py terlebih dahulu."
        )
    steady_summary = pd.read_csv(steady_summary_path)
    ci_table = summarize_replications(simulation_summary)
    theory = create_theory_validation(simulation_summary, lambda_base, high_share)
    steady_theory = create_theory_validation(
        steady_summary,
        lambda_base,
        high_share,
        simulation_condition=(
            "Validasi rumus terpisah; satu shift warm-up (9 jam) + satu shift ukur (9 jam); "
            "waktu antar-kedatangan Eksponensial dengan lambda konstan; KPI hanya dari kohor shift ukur"
        ),
    )
    s4_comparison = compare_s4_priority_with_s3_fcfs(simulation_summary)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    paths = {
        "distribution_fit": OUTPUT_DIR / "distribution_fit.csv",
        "calibration_statistics": OUTPUT_DIR / "calibration_statistics.csv",
        "confidence_intervals": OUTPUT_DIR / "simulation_confidence_intervals.csv",
        "theoretical_validation": OUTPUT_DIR / "theoretical_validation.csv",
        "steady_state_theoretical_validation": OUTPUT_DIR / "steady_state_theoretical_validation.csv",
        "s4_priority_comparison": OUTPUT_DIR / "s4_priority_comparison.csv",
        "arrival_count_diagnostics": OUTPUT_DIR / "arrival_count_diagnostics.csv",
        "arrival_hourly_counts": OUTPUT_DIR / "arrival_hourly_counts.csv",
        "arrival_hourly_bin_counts": OUTPUT_DIR / "arrival_hourly_bin_counts.csv",
        "metric_definitions": OUTPUT_DIR / "metric_definitions.csv",
        "analysis_method_notes": OUTPUT_DIR / "analysis_method_notes.csv",
    }
    fit.to_csv(paths["distribution_fit"], index=False)
    stats_table.to_csv(paths["calibration_statistics"], index=False)
    ci_table.to_csv(paths["confidence_intervals"], index=False)
    theory.to_csv(paths["theoretical_validation"], index=False)
    steady_theory.to_csv(paths["steady_state_theoretical_validation"], index=False)
    s4_comparison.to_csv(paths["s4_priority_comparison"], index=False)
    arrival_diagnostics.to_csv(paths["arrival_count_diagnostics"], index=False)
    hourly_arrivals.to_csv(paths["arrival_hourly_counts"], index=False)
    # The full per-date x hour table makes zero-count bins auditable.
    stamps = pd.to_datetime(
        raw["Date"].astype(str).str.strip() + " " + raw["Time"].astype(str).str.strip(), errors="coerce"
    )
    count_data = pd.DataFrame({"Timestamp": stamps}).dropna()
    count_data["Tanggal"] = count_data["Timestamp"].dt.date
    hour = count_data["Timestamp"].dt.hour
    at_close = (hour == 18) & (count_data["Timestamp"].dt.minute == 0) & (count_data["Timestamp"].dt.second == 0)
    count_data = count_data.loc[((hour >= 9) & (hour < 18)) | at_close].copy()
    count_data["Jam_Bin"] = count_data["Timestamp"].dt.hour.clip(upper=17)
    dates = sorted(count_data["Tanggal"].unique())
    grid = pd.MultiIndex.from_product([dates, range(9, 18)], names=["Tanggal", "Jam_Bin"])
    bin_counts = count_data.groupby(["Tanggal", "Jam_Bin"]).size().reindex(grid, fill_value=0)
    bin_counts.rename("Jumlah_Kedatangan").reset_index().to_csv(paths["arrival_hourly_bin_counts"], index=False)
    metric_definitions().to_csv(paths["metric_definitions"], index=False)
    analysis_method_notes().to_csv(paths["analysis_method_notes"], index=False)

    return paths


def main() -> None:
    paths = run_model_analysis()
    print("Analisis fitting, statistik, CI Monte Carlo, dan teori antrean selesai.")
    for name, path in paths.items():
        print(f"{name}: {path}")

    fits = pd.read_csv(paths["distribution_fit"])
    print("\nDistribusi yang lolos K-S:")
    print(fits[fits["Lolos_KS"]][["Komponen", "Distribusi", "Statistik_KS", "AIC"]].to_string(index=False))
    arrival_diagnostics = pd.read_csv(paths["arrival_count_diagnostics"])
    print("\nDiagnostik hitungan kedatangan per jam:")
    print(arrival_diagnostics.to_string(index=False))
    validation = pd.read_csv(paths["theoretical_validation"])
    cols = [
        "Scenario_ID",
        "Num_Agents",
        "Load_Factor",
        "Theory_Model",
        "Theory_Wait_Overall_Sec",
        "Avg_Wait_All_Sec_Mean",
        "Avg_Wait_All_Sec_CI95_Low",
        "Avg_Wait_All_Sec_CI95_High",
        "Abs_Difference_Sec",
    ]
    print("\nValidasi teori antrean:")
    print(validation[cols].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
