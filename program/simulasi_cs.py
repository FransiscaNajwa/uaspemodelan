"""Simulasi antrean PhoneNow untuk tugas Anggota 2.

Konfigurasi eksperimen berada di konfigurasi_simulasi.py. Dataset kalibrasi:
data/call-center-dataset/01 Call-Center-Dataset.xlsx.

Semua 18 kombinasi konfigurasi kode dijalankan:
S1-S4, S5 FCFS, dan S6 Priority; masing-masing diuji pada faktor beban 1/1.5/2.

Jalankan dari direktori mana pun dengan: python simulasi_cs.py
Hasil ditulis ke folder outputs/.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import simpy

from konfigurasi_simulasi import Scenario, SimConfig, load_scenarios


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "call-center-dataset" / "01 Call-Center-Dataset.xlsx"
OUTPUT_DIR = BASE_DIR / "outputs"


def load_calibration(
    config: SimConfig,
) -> tuple[float, tuple[str, ...], np.ndarray, int]:
    """Load constant exponential interarrival rate and empirical topic proportions."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {DATA_PATH}\n"
            "Pastikan file Kaggle sudah diekstrak di data/call-center-dataset/."
        )

    raw = pd.read_excel(DATA_PATH, sheet_name=0)
    required = {"Call Id", "Topic"}
    missing = required.difference(raw.columns)
    if missing:
        raise ValueError(f"Kolom dataset tidak ditemukan: {sorted(missing)}")
    raw = raw.dropna(subset=["Call Id", "Topic"])
    if raw.empty:
        raise ValueError("Dataset tidak memiliki baris panggilan yang valid.")

    topics = tuple(sorted(raw["Topic"].astype(str).unique()))
    if not set(config.high_priority_topics).issubset(topics):
        raise ValueError("Topik prioritas tidak cocok dengan kategori pada dataset.")

    topic_probs = (
        raw["Topic"].astype(str).value_counts(normalize=True).reindex(topics, fill_value=0.0).to_numpy()
    )
    observed_seconds = config.observation_days * config.shift_hours * 60.0 * 60.0
    arrival_rate_per_second = len(raw) / observed_seconds
    return float(arrival_rate_per_second), topics, topic_probs, len(raw)

# lingkungan DES dan memilih Resource atau PriorityResource:
class CallCenterSimulation:
    """Satu replikasi DES dengan waktu dalam detik."""

    def __init__(
        self,
        config: SimConfig,
        scenario: Scenario,
        replication: int,
        seed: int,
        arrival_rate: float,
        topics: tuple[str, ...],
        topic_probs: np.ndarray,
    ) -> None:
        self.config = config
        self.scenario = scenario
        self.replication = replication
        self.seed = seed
        self.arrival_rate = arrival_rate * scenario.load_factor
        self.topics = topics
        self.topic_probs = topic_probs
        self.rng = np.random.default_rng(seed)
        self.env = simpy.Environment()
        if scenario.priority_queue:
            self.agents = simpy.PriorityResource(self.env, capacity=scenario.agents)
        else:
            self.agents = simpy.Resource(self.env, capacity=scenario.agents)
        self.events: list[dict[str, Any]] = []
        self.monitor: list[dict[str, Any]] = []
        self.arrivals = 0
        self.busy_time_in_shift = 0.0
        self.max_queue_length = 0
        self.measurement_start = config.warmup_seconds
        self.measurement_end = self.measurement_start + config.shift_seconds

    # Generator untuk menghasilkan kedatangan panggilan
    def arrival_generator(self):
        while True:
            if self.env.now >= self.measurement_end:
                return
            # Interarrival time is exponential with one constant rate per run.
            interarrival = float(self.rng.exponential(scale=1.0 / self.arrival_rate))
            if self.env.now + interarrival >= self.measurement_end:
                return
            yield self.env.timeout(interarrival)

            self.arrivals += 1
            call_number = self.arrivals
            arrival = self.env.now
            topic = str(self.rng.choice(self.topics, p=self.topic_probs))
            priority = 0 if topic in self.config.high_priority_topics else 1
            service = float(
                self.rng.uniform(self.config.service_min_seconds, self.config.service_max_seconds) # Distribusi uniform untuk durasi layanan
            )
            self.env.process(self.handle_call(call_number, arrival, topic, priority, service))

# Handler untuk setiap panggilan, termasuk antrean, layanan, dan pencatatan
    def handle_call(self, call_number: int, arrival: float, topic: str, priority: int, service: float):
        queue_length_on_arrival = len(self.agents.queue)
        if self.scenario.priority_queue:
            request = self.agents.request(priority=priority)
        else:
            request = self.agents.request()
        if self.measurement_start <= arrival < self.measurement_end:
            self.max_queue_length = max(self.max_queue_length, len(self.agents.queue))

        with request:
            yield request
            service_start = self.env.now
            wait = service_start - arrival
            # Slot ID menunjukkan posisi resource saat mulai melayani, bukan identitas pegawai tetap.
            slot = self.agents.users.index(request) + 1
            agent_id = f"Agent-{slot:02d}"
            yield self.env.timeout(service)
            departure = self.env.now

            overlap = max(
                0.0,
                min(departure, self.measurement_end) - max(service_start, self.measurement_start),
            )
            self.busy_time_in_shift += overlap
            self.events.append(
                {
                    "Scenario": self.scenario.name,
                    "Scenario_ID": self.scenario.scenario_id,
                    "Queue_Discipline": self.scenario.queue_discipline,
                    "Load_Factor": self.scenario.load_factor,
                    "Replication": self.replication,
                    "Random_Seed": self.seed,
                    "Num_Agents": self.scenario.agents,
                    "Call_ID": f"CALL-{self.replication:03d}-{call_number:05d}",
                    "Topic": topic,
                    "Priority_Class": "P1" if priority == 0 else "P2",
                    "Priority_Rank": priority,
                    "Arrival_Time_Sec": arrival,
                    "Service_Start_Sec": service_start,
                    "Departure_Time_Sec": departure,
                    "Wait_Time_Sec": wait,
                    "Service_Duration_Sec": service,
                    "Queue_Length_On_Arrival": queue_length_on_arrival,
                    "Agent_ID": agent_id,
                    "Status": "Answered",
                    "SLA_Met": wait <= self.config.sla_seconds,
                    "Arrival_In_Measurement_Window": (
                        self.measurement_start <= arrival < self.measurement_end
                    ),
                }
            )

    def queue_monitor(self):
        if self.measurement_start > self.env.now:
            yield self.env.timeout(self.measurement_start - self.env.now)
        self.max_queue_length = max(self.max_queue_length, len(self.agents.queue))
        time = self.env.now
        while time <= self.measurement_end:
            busy = self.agents.count
            self.monitor.append(
                {
                    "Scenario": self.scenario.name,
                    "Replication": self.replication,
                    "Time_Sec": self.env.now,
                    "Queue_Length": len(self.agents.queue),
                    "Agents_Busy": busy,
                    "Total_Agents": self.scenario.agents,
                    "Instant_Utilization_Pct": busy / self.scenario.agents * 100.0,
                }
            )
            yield self.env.timeout(self.config.monitor_interval_seconds)
            time = self.env.now

# Menjalankan proses simulasi dan mengembalikan hasil sebagai DataFrame dan ringkasan
    def run(self) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
        self.env.process(self.arrival_generator())
        self.env.process(self.queue_monitor())
        # env.run() menutup kedatangan setelah shift dan menguras seluruh panggilan yang tersisa.
        self.env.run()

        all_events = pd.DataFrame(self.events)
        monitor = pd.DataFrame(self.monitor)
        events = all_events.loc[all_events["Arrival_In_Measurement_Window"]].copy()
        if events.empty:
            raise RuntimeError("Tidak ada panggilan yang dihasilkan pada replikasi ini.")

        high = events[events["Priority_Class"] == "P1"]
        normal = events[events["Priority_Class"] == "P2"]
        calls_in_system_at_close = int((events["Departure_Time_Sec"] > self.measurement_end).sum())
        summary = {
            "Scenario": self.scenario.name,
            "Scenario_ID": self.scenario.scenario_id,
            "Queue_Discipline": self.scenario.queue_discipline,
            "Load_Factor": self.scenario.load_factor,
            "Replication": self.replication,
            "Random_Seed": self.seed,
            "Num_Agents": self.scenario.agents,
            "Total_Arrivals": len(events),
            "Warmup_Arrivals": self.arrivals - len(events),
            "Answered_Calls": len(events),
            "In_System_At_Close": calls_in_system_at_close,
            "Avg_Wait_All_Sec": events["Wait_Time_Sec"].mean(),
            "Avg_Wait_P1_Sec": high["Wait_Time_Sec"].mean() if not high.empty else np.nan,
            "Avg_Wait_P2_Sec": normal["Wait_Time_Sec"].mean() if not normal.empty else np.nan,
            "SLA_Compliance_Pct": events["SLA_Met"].mean() * 100.0,
            "SLA_P1_Pct": high["SLA_Met"].mean() * 100.0 if not high.empty else np.nan,
            "SLA_P2_Pct": normal["SLA_Met"].mean() * 100.0 if not normal.empty else np.nan,
            "Agent_Utilization_Pct": self.busy_time_in_shift
            / (self.scenario.agents * (self.measurement_end - self.measurement_start))
            * 100.0,
            "Max_Queue_Length": self.max_queue_length,
        }
        return events, monitor, summary


def verify_results(events: pd.DataFrame, summaries: pd.DataFrame) -> None:
    """Sanity checks integritas waktu, jumlah entitas, dan prioritas hasil simulasi."""
    if (events["Wait_Time_Sec"] < 0).any():
        raise AssertionError("Ada waktu tunggu negatif.")
    if (events["Service_Duration_Sec"] <= 0).any():
        raise AssertionError("Ada durasi layanan tidak positif.")
    delta = (
        events["Departure_Time_Sec"]
        - events["Arrival_Time_Sec"]
        - events["Wait_Time_Sec"]
        - events["Service_Duration_Sec"]
    ).abs()
    if (delta > 1e-6).any():
        raise AssertionError("Timestamp departure tidak konsisten dengan arrival + wait + service.")
    if not (summaries["Total_Arrivals"] == summaries["Answered_Calls"]).all():
        raise AssertionError("Konservasi entitas gagal: seluruh panggilan harus selesai dilayani.")


def run_experiments(config: SimConfig) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    arrival_rate, topics, topic_probs, dataset_rows = load_calibration(config)
    scenarios = load_scenarios()
    all_events: list[pd.DataFrame] = []
    all_monitors: list[pd.DataFrame] = []
    all_summaries: list[dict[str, Any]] = []

    for scenario in scenarios:
        for replication in range(1, config.replications + 1):
            # Seed sama per nomor replikasi untuk common random numbers antar-skenario.
            seed = config.base_seed + replication
            sim = CallCenterSimulation(
                config,
                scenario,
                replication,
                seed,
                arrival_rate,
                topics,
                topic_probs,
            )
            events, monitor, summary = sim.run()
            all_events.append(events)
            all_monitors.append(monitor)
            all_summaries.append(summary)

    events_df = pd.concat(all_events, ignore_index=True)
    monitor_df = pd.concat(all_monitors, ignore_index=True)
    summaries_df = pd.DataFrame(all_summaries)
    verify_results(events_df, summaries_df)
    calibration = {
        "dataset_rows": dataset_rows,
        "scenario_count": len(scenarios),
        "arrival_rate_per_hour": arrival_rate * 3600.0,
        "arrival_rate_per_second": arrival_rate,
        "topics": topics,
        "topic_probabilities": topic_probs,
        "interarrival_distribution": "Eksponensial(rate=lambda_k)",
    }
    return events_df, monitor_df, summaries_df, calibration


def run_steady_state_validation(config: SimConfig) -> pd.DataFrame:
    """Compare queueing formulas after warm-up under a constant exponential arrival rate."""
    arrival_rate, topics, topic_probs, _ = load_calibration(config)
    warmup_config = replace(config, warmup_seconds=config.shift_seconds)
    applicable = {
        ("S1", "fcfs"),
        ("S2", "priority"),
        ("S3", "fcfs"),
        ("S5 (real case)", "fcfs"),
    }
    validation_scenarios = [
        s for s in load_scenarios()
        if (s.scenario_id, s.queue_discipline.strip().lower()) in applicable
    ]
    rows: list[dict[str, Any]] = []
    for scenario in validation_scenarios:
        for replication in range(1, config.replications + 1):
            seed = config.base_seed + replication
            simulation = CallCenterSimulation(
                warmup_config,
                scenario,
                replication,
                seed,
                arrival_rate,
                topics,
                topic_probs,
            )
            _, _, summary = simulation.run()
            rows.append(summary)
    result = pd.DataFrame(rows)
    result.to_csv(OUTPUT_DIR / "steady_state_validation_simulation.csv", index=False)
    return result


def main() -> None:
    config = SimConfig()
    events, monitor, summaries, calibration = run_experiments(config)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    events.to_csv(OUTPUT_DIR / "simulation_results.csv", index=False)
    monitor.to_csv(OUTPUT_DIR / "simulation_queue_monitor.csv", index=False)
    summaries.to_csv(OUTPUT_DIR / "simulation_summary.csv", index=False)
    steady_state_summaries = run_steady_state_validation(config)
    steady_state_summaries.to_csv(OUTPUT_DIR / "steady_state_validation_simulation.csv", index=False)

    print("Simulasi selesai.")
    print(f"Dataset: {calibration['dataset_rows']:,} panggilan")
    print(f"Lambda: {calibration['arrival_rate_per_hour']:.4f} panggilan/jam")
    print(
        f"Durasi shift: {config.shift_hours:g} jam | "
        f"Kombinasi eksperimen: {calibration['scenario_count']} | "
        f"Replikasi: {config.replications}/kombinasi"
    )
    print(f"Proporsi topik: {dict(zip(calibration['topics'], calibration['topic_probabilities'].round(4)))}")
    print("Kedatangan: Eksponensial dengan laju konstan per replikasi (lambda x faktor beban).")
    metrics = [
        "Total_Arrivals",
        "Avg_Wait_All_Sec",
        "Avg_Wait_P1_Sec",
        "Avg_Wait_P2_Sec",
        "SLA_Compliance_Pct",
        "Agent_Utilization_Pct",
        "Max_Queue_Length",
    ]
    print("\nRata-rata KPI antar-replikasi:")
    print(summaries.groupby("Scenario", sort=False)[metrics].mean().round(3).to_string())
    print(f"\nCSV tersimpan di: {OUTPUT_DIR}")
    print(
        "Validasi steady-state terpisah selesai: "
        f"warm-up {config.shift_hours:g} jam + pengukuran {config.shift_hours:g} jam, "
        f"{len(steady_state_summaries)} replikasi-skenario dengan jeda Eksponensial dan laju konstan untuk mencocokkan asumsi rumus."
    )

    # Lengkapi keluaran simulasi dengan fitting, CI Monte Carlo, dan validasi teori.
    from analisis_model import run_model_analysis

    analysis_paths = run_model_analysis()
    print("\nAnalisis statistik dan validasi model selesai:")
    for name, path in analysis_paths.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
