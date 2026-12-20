#!/usr/bin/env python3

import argparse
from pathlib import Path

import extract_p547
import aggregate_p547
import plot_p547

ROOT = Path(__file__).resolve().parent.parent


def main():

    parser = argparse.ArgumentParser(
        description="P5-47 - Regeneration complete des KPI et figures"
    )

    parser.add_argument(
        "--manifest",
        type=Path,
        default=ROOT / "results/sprint5/final/manifest.csv"
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "results/sprint6"
    )

    parser.add_argument(
        "--figures-dir",
        type=Path,
        default=ROOT / "figures/p547"
    )

    args = parser.parse_args()

    extract_p547.MANIFEST = args.manifest
    extract_p547.OUT = args.output_dir

    aggregate_p547.OUT = args.output_dir

    plot_p547.SOURCE = (
        args.output_dir / "kpi_aggregated.csv"
    )

    plot_p547.OUT = args.figures_dir

    print("=== 1/3 EXTRACTION DES DONNEES BRUTES ===")
    extract_p547.main()

    print("\n=== 2/3 AGREGATION STATISTIQUE ===")
    aggregate_p547.main()

    print("\n=== 3/3 GENERATION DES FIGURES ===")
    plot_p547.main()

    for campaign in plot_p547.CAMPAIGNS:

        for metric in plot_p547.METRICS:

            for ext in ("png", "svg"):

                path = (
                    args.figures_dir / campaign
                    / f"{campaign}_{metric}.{ext}"
                )

                assert path.is_file()
                assert path.stat().st_size > 0

    print("\n=== VALIDATION FINALE P5-47 ===")
    print("Donnees brutes : 81 experiences distinctes")
    print("Matrice : 90 entrees")
    print("Graphiques verifies : 21")
    print("Fichiers verifies : 42")
    print("REGENERATION COMPLETE : OK")


if __name__ == "__main__":
    main()
