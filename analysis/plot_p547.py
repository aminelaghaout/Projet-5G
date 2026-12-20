#!/usr/bin/env python3

from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "results/sprint6/kpi_aggregated.csv"
OUT = ROOT / "figures/p547"

METRICS = {
    "video_total_mbps": "Debit video total (Mbit/s)",
    "urllc_rtt_mean_ms": "RTT moyen (ms)",
    "urllc_rtt_p95_ms": "RTT p95 (ms)",
    "urllc_jitter_ms": "Gigue RTT (ms)",
    "urllc_loss_percent": "Pertes URLLC (%)",
    "cpu_mean_percent": "Utilisation CPU (%)",
    "ram_mean_percent": "Utilisation RAM (%)"
}

CAMPAIGNS = {
    "T1": {
        "values": [1, 2, 3, 5],
        "xlabel": "Nombre de grues"
    },
    "T2": {
        "values": [25, 50, 100],
        "xlabel": "Capacite UL configuree (Mbit/s)"
    },
    "T3": {
        "values": ["2x5", "4x5", "2x10"],
        "xlabel": "Profil video par grue"
    }
}

STYLES = {
    "A": {
        "color": "#475569",
        "marker": "o",
        "label": "A - Session partagee"
    },
    "B": {
        "color": "#2563eb",
        "marker": "s",
        "label": "B - Separation logique"
    },
    "C": {
        "color": "#059669",
        "marker": "^",
        "label": "C - Separation + QoS IP"
    }
}


def plot_metric(df, campaign, metric):

    config = CAMPAIGNS[campaign]
    values = config["values"]

    subset = df[
        (df["campaign"] == campaign)
        & (df["metric"] == metric)
    ].copy()

    if campaign == "T3":
        x = np.arange(len(values), dtype=float)
        subset["value"] = subset["value"].astype(str)
    else:
        x = np.asarray(values, dtype=float)
        subset["value"] = pd.to_numeric(subset["value"])

    fig, ax = plt.subplots(figsize=(9, 5.5))

    for index, (scenario, style) in enumerate(STYLES.items()):

        group = (
            subset[subset["scenario"] == scenario]
            .set_index("value")
            .reindex(values)
        )

        assert len(group) == len(values)
        assert group["mean"].notna().all()
        assert group["std"].notna().all()
        assert (group["repetitions"] == 3).all()

        positions = x.copy()

        if campaign == "T3":
            positions += (index - 1) * 0.09

        ax.errorbar(
            positions,
            group["mean"],
            yerr=group["std"],
            color=style["color"],
            marker=style["marker"],
            label=style["label"],
            linestyle="none" if campaign == "T3" else "-",
            linewidth=2,
            markersize=6,
            capsize=4
        )

    ax.set_title(
        f"{campaign} - {METRICS[metric]}",
        fontsize=14,
        fontweight="bold",
        pad=12
    )

    ax.set_xlabel(config["xlabel"])
    ax.set_ylabel(METRICS[metric])
    ax.set_xticks(x)

    if campaign == "T3":
        ax.set_xticklabels([
            "2x5\n30 Mbit/s",
            "4x5\n60 Mbit/s",
            "2x10\n60 Mbit/s"
        ])
    else:
        ax.set_xticklabels(values)

    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="best", fontsize=9)

    fig.text(
        0.5, 0.02,
        "Moyenne +/- 1 ecart-type sur 3 repetitions",
        ha="center",
        fontsize=9,
        color="#475569"
    )

    fig.tight_layout(rect=[0, 0.06, 1, 1])

    directory = OUT / campaign
    directory.mkdir(parents=True, exist_ok=True)

    for extension in ("png", "svg"):

        path = directory / f"{campaign}_{metric}.{extension}"

        fig.savefig(
            path,
            dpi=300,
            bbox_inches="tight"
        )

    plt.close(fig)

    print(f"{campaign} | {metric} : OK")


def main():

    df = pd.read_csv(SOURCE)

    assert len(df) == 210

    total = 0

    for campaign in CAMPAIGNS:

        for metric in METRICS:

            plot_metric(df, campaign, metric)
            total += 1

    assert total == 21

    print("\n=== GRAPHIQUES P5-47 ===")
    print("Graphiques generes :", total)
    print("Fichiers PNG :", total)
    print("Fichiers SVG :", total)
    print("GENERATION : OK")


if __name__ == "__main__":
    main()
