#!/usr/bin/env python3

import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
from PIL import Image

from plot_p547 import METRICS, CAMPAIGNS

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results/sprint6"
FIGURES = ROOT / "figures/p547"


def main():

    reference = pd.read_csv(
        ROOT / "results/sprint5/final/runs.csv"
    )

    calculated = pd.read_csv(OUT / "kpi_runs.csv")
    flows = pd.read_csv(OUT / "kpi_flows.csv")
    aggregated = pd.read_csv(OUT / "kpi_aggregated.csv")

    assert len(reference) == len(calculated) == 90
    assert calculated["run_id"].nunique() == 81
    assert len(flows) == 837
    assert len(aggregated) == 210

    assert not flows.duplicated(
        ["campaign", "run_id", "flow_id"]
    ).any()

    assert (flows["data_type"] == "real").all()
    assert (aggregated["repetitions"] == 3).all()

    if "video_total_received_mbps" in reference.columns:
        reference["video_total_mbps"] = (
            reference["video_total_mbps"].fillna(
                reference["video_total_received_mbps"]
            )
        )

    keys = ["campaign", "run_id"]

    merged = reference.merge(
        calculated,
        on=keys,
        suffixes=("_p546", "_p547"),
        validate="one_to_one"
    )

    assert len(merged) == 90

    results = []

    for metric in METRICS:

        original = merged[f"{metric}_p546"]
        recalculated = merged[f"{metric}_p547"]

        valid = np.isclose(
            original,
            recalculated,
            atol=0.00002,
            rtol=0
        )

        # T3 : certaines valeurs p95 sources sont arrondies a 4 decimales.
        if metric == "urllc_rtt_p95_ms":
            rounded_reference = np.isclose(
                original, np.round(original, 4),
                atol=1e-10, rtol=0
            )

            rounding_match = (
                (merged["campaign"] == "T3")
                & rounded_reference
                & np.isclose(
                    original,
                    np.round(recalculated, 4),
                    atol=1e-10,
                    rtol=0
                )
            )

            valid = valid | rounding_match

        for index, row in merged.iterrows():

            results.append({
                "campaign": row["campaign"],
                "run_id": row["run_id"],
                "metric": metric,
                "p546": original.iloc[index],
                "p547": recalculated.iloc[index],
                "difference": abs(
                    original.iloc[index] - recalculated.iloc[index]
                ),
                "status": "OK" if valid[index] else "REVIEW"
            })

    audit = pd.DataFrame(results)

    audit.to_csv(
        OUT / "kpi_validation.csv",
        index=False
    )

    errors = audit[audit["status"] != "OK"]

    print("=== VALIDATION DES KPI ===")
    print("KPI compares :", len(audit))
    print("Differences hors tolerance :", len(errors))

    if not errors.empty:
        print(errors.to_string(index=False))
        raise RuntimeError("KPI a examiner")

    png = 0
    svg = 0

    for campaign in CAMPAIGNS:

        for metric in METRICS:

            base = FIGURES / campaign / f"{campaign}_{metric}"

            with Image.open(base.with_suffix(".png")) as image:
                image.verify()

            ET.parse(base.with_suffix(".svg"))

            png += 1
            svg += 1

    assert png == svg == 21

    summary = {
        "status": "validated",
        "matrix_entries": 90,
        "unique_runs": 81,
        "flow_entries": 837,
        "experimental_groups": 30,
        "repetitions_per_group": 3,
        "kpi_checked": len(audit),
        "kpi_differences": len(errors),
        "png_valid": png,
        "svg_valid": svg
    }

    (OUT / "validation_p547.json").write_text(
        json.dumps(summary, indent=4) + "\n"
    )

    print("\n=== VALIDATION DES FIGURES ===")
    print("PNG valides :", png)
    print("SVG valides :", svg)
    print("VALIDATION P5-47 : OK")


if __name__ == "__main__":
    main()
