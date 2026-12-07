"""Konfigurasi eksperimen call center yang menjadi sumber parameter kode.

Workbook parameter tetap digunakan sebagai dokumen referensi. Simulasi dan
analisis membaca pengaturan eksperimen dari modul ini.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SimConfig:
    observation_days: int = 90
    shift_hours: float = 9.0
    shift_seconds: float = 9.0 * 60.0 * 60.0
    replications: int = 100
    base_seed: int = 2026
    monitor_interval_seconds: float = 300.0
    sla_seconds: float = 60.0
    warmup_seconds: float = 0.0
    service_min_seconds: float = 30.0
    service_max_seconds: float = 420.0
    high_priority_topics: tuple[str, ...] = ("Payment related", "Technical Support")


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    queue_discipline: str
    agents: int
    load_factor: float

    @property
    def priority_queue(self) -> bool:
        return self.queue_discipline.strip().lower() == "priority"

    @property
    def name(self) -> str:
        return f"{self.scenario_id}: {self.queue_discipline} (c={self.agents}, k={self.load_factor:g})"


# Enam konfigurasi sistem: S1-S4 dan S5 dengan FCFS maupun Priority.
SCENARIO_CONFIGS: tuple[tuple[str, str, int], ...] = (
    ("S1", "FCFS", 1),
    ("S2", "Priority", 1),
    ("S3", "FCFS", 3),
    ("S4", "Priority", 3),
    ("S5 (real case)", "FCFS", 8),
    ("S5 (real case)", "Priority", 8),
)
LOAD_FACTORS: tuple[float, ...] = (1.0, 1.5, 2.0)


def load_scenarios() -> tuple[Scenario, ...]:
    """Bangun seluruh kombinasi konfigurasi dan faktor beban dari kode."""
    scenarios = tuple(
        Scenario(scenario_id, discipline, agents, factor)
        for scenario_id, discipline, agents in SCENARIO_CONFIGS
        for factor in LOAD_FACTORS
    )
    if len(scenarios) != len(SCENARIO_CONFIGS) * len(LOAD_FACTORS):
        raise RuntimeError("Jumlah kombinasi skenario tidak sesuai konfigurasi.")
    return scenarios
