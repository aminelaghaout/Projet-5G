#!/usr/bin/env python3

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/sprint6"

METRICS = [
    "video_total_mbps",
    "urllc_rtt_mean_ms",
    "urllc_rtt_p95_ms",
    "urllc_jitter_ms",
    "urllc_loss_percent",
    "cpu_mean_percent",
    "ram_mean_percent"
]


def main():

    df = pd.read_csv(OUT / "kpi_runs.csv")

    assert len(df) == 90

    assert not df.duplicated(
        ["campaign", "run_id"]
    ).any()

    configurations = {
        "T1": ("cranes", [1, 2, 3, 5]),
        "T2": ("capacity_ul_mbps", [25, 50, 100]),
        "T3": ("profile", ["2x5", "4x5", "2x10"])
    }

    results = []

    for campaign, (parameter, values) in configurations.items():

        for value in values:

            for scenario in ("A", "B", "C"):

                group = df[
                    (df["campaign"] == campaign)
                    & (df[parameter] == value)
                    & (df["scenario"] == scenario)
                ]

                assert len(group) == 3
                assert set(group["repetition"]) == {1, 2, 3}
                assert group["run_id"].nunique() == 3

                for metric in METRICS:

                    samples = group[metric].astype(float)

                    assert np.isfinite(samples).all()

                    results.append({
                        "campaign": campaign,
                        "parameter": parameter,
                        "value": value,
                        "scenario": scenario,
                        "metric": metric,
                        "repetitions": len(samples),
                        "mean": samples.mean(),
                        "std": samples.std(ddof=1),
                        "minimum": samples.min(),
                        "maximum": samples.max()
                    })

    result = pd.DataFrame(results)

    assert len(result) == 210

    result.to_csv(
        OUT / "kpi_aggregated.csv",
        index=False
    )

    print("=== AGREGATION KPI P5-47 ===")
    print("Entrees experimentales :", len(df))
    print("Groupes experimentaux :", len(result) // len(METRICS))
    print("KPI par groupe :", len(METRICS))
    print("Lignes agregees :", len(result))
    print("Repetitions par groupe : 3")
    print("Barres d'erreur : ecart-type echantillonnal")
    print("AGREGATION : OK")


if __name__ == "__main__":
    main()
