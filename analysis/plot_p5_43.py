#!/usr/bin/env python3
import csv
import statistics
import math
from pathlib import Path
from html import escape

ROOT = Path("results/p5-43")
FIGDIR = ROOT / "figures"
FIGDIR.mkdir(parents=True, exist_ok=True)

PROFILES = ["2x5", "4x5", "2x10"]
SCENARIOS = ["A", "B", "C"]

METRICS = [
    ("video_total_sent_mbps", "Débit vidéo émis", "Mbps",
     "P5-43_video_sent_throughput.svg", False),
    ("video_total_received_mbps", "Débit vidéo reçu", "Mbps",
     "P5-43_video_throughput.svg", False),
    ("urllc_loss_percent", "Pertes des commandes URLLC", "%",
     "P5-43_urllc_loss.svg", False),
    ("cpu_mean_percent", "Utilisation moyenne du CPU", "%",
     "P5-43_cpu_usage.svg", True),
]

SUMMARY_METRICS = [
    "video_total_sent_mbps",
    "video_total_received_mbps",
    "video_mean_flow_loss_percent",
    "urllc_loss_percent",
    "cpu_mean_percent",
]


COLORS = {
    "2x5": "#2878B5",
    "4x5": "#E58A2B",
    "2x10": "#39966B",
}


def read_runs():
    path = ROOT / "P5-43_runs.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    if len(rows) != 27:
        raise ValueError(f"27 expériences attendues, {len(rows)} trouvées")

    required = {
        "run_id", "profile", "scenario",
        "video_total_sent_mbps",
        "video_total_received_mbps",
        "video_mean_flow_loss_percent",
        "urllc_loss_percent",
        "cpu_mean_percent",
    }

    missing = required - set(rows[0])
    if missing:
        raise ValueError(f"Colonnes manquantes : {sorted(missing)}")

    return rows


def calculate_summary(rows):
    summary = []

    for profile in PROFILES:
        for scenario in SCENARIOS:
            selected = [
                r for r in rows
                if r["profile"] == profile
                and r["scenario"] == scenario
            ]

            if len(selected) != 3:
                raise ValueError(
                    f"3 répétitions attendues pour {profile}/{scenario}"
                )

            item = {
                "profile": profile,
                "scenario": scenario,
                "repetitions": 3,
            }

            for metric in SUMMARY_METRICS:
                values = [float(r[metric]) for r in selected]
                item[metric + "_mean"] = round(
                    statistics.mean(values), 6
                )
                item[metric + "_std"] = round(
                    statistics.stdev(values), 6
                )

            # Compatibilité avec l'ancien indicateur.
            item["video_total_mbps_mean"] = item[
                "video_total_received_mbps_mean"
            ]
            item["video_total_mbps_std"] = item[
                "video_total_received_mbps_std"
            ]

            summary.append(item)

    path = ROOT / "P5-43_profile_scenario_summary.csv"

    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(summary)

    return summary


def make_svg(rows, metric, title, unit, filename, focused_axis=False):
    width, height = 1000, 590
    left, right, top, bottom = 105, 245, 100, 100

    plot_width = width - left - right
    plot_height = height - top - bottom

    grouped = {}

    for profile in PROFILES:
        for scenario in SCENARIOS:
            selected = [
                r for r in rows
                if r["profile"] == profile
                and r["scenario"] == scenario
            ]

            values = [float(r[metric]) for r in selected]

            if len(values) != 3:
                raise ValueError(
                    f"Répétitions invalides : {profile}/{scenario}"
                )

            grouped[(profile, scenario)] = (
                statistics.mean(values),
                statistics.stdev(values),
            )

    lows = [m - s for m, s in grouped.values()]
    highs = [m + s for m, s in grouped.values()]

    if focused_axis:
        ymin = max(0, math.floor((min(lows) - 0.08) * 10) / 10)
        ymax = math.ceil((max(highs) + 0.08) * 10) / 10
    else:
        ymin = 0
        ymax = max(highs) * 1.12

    if ymax <= ymin:
        ymax = ymin + 1

    def x_position(index):
        return left + index * plot_width / 2

    def y_position(value):
        return top + (ymax - value) * plot_height / (ymax - ymin)

    elements = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
    ]

    def add_text(x, y, content, size=14, anchor="middle", weight="normal"):
        elements.append(
            f'<text x="{x:.1f}" y="{y:.1f}" '
            f'font-family="Arial, sans-serif" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}" '
            f'fill="#252525">{escape(str(content))}</text>'
        )

    # Titres.
    add_text(width / 2, 38, title, 22, weight="bold")
    add_text(
        width / 2, 65,
        "Moyenne ± écart-type sur 3 répétitions",
        13
    )

    # Grille et graduations Y.
    tick_count = 5

    for i in range(tick_count + 1):
        value = ymin + (ymax - ymin) * i / tick_count
        y = y_position(value)

        elements.append(
            f'<line x1="{left}" y1="{y:.1f}" '
            f'x2="{left + plot_width}" y2="{y:.1f}" '
            f'stroke="#dddddd" stroke-width="1"/>'
        )

        label = f"{value:.2f}" if focused_axis else f"{value:.1f}"
        add_text(left - 12, y + 5, label, 12, "end")

    # Axes.
    elements.extend([
        f'<line x1="{left}" y1="{top}" '
        f'x2="{left}" y2="{top + plot_height}" '
        f'stroke="#444444" stroke-width="1.5"/>',
        f'<line x1="{left}" y1="{top + plot_height}" '
        f'x2="{left + plot_width}" y2="{top + plot_height}" '
        f'stroke="#444444" stroke-width="1.5"/>',
    ])

    # Axe X.
    for i, scenario in enumerate(SCENARIOS):
        add_text(x_position(i), top + plot_height + 27, scenario, 14)

    add_text(
        left + plot_width / 2,
        height - 25,
        "Scénario expérimental",
        14
    )

    # Axe Y.
    add_text(
        25, top + plot_height / 2, unit, 14
    )

    # Courbes et barres d'erreur.
    for profile in PROFILES:
        points = []

        for i, scenario in enumerate(SCENARIOS):
            mean, std = grouped[(profile, scenario)]
            x = x_position(i)
            y = y_position(mean)

            points.append((x, y))

            upper = y_position(mean + std)
            lower = y_position(mean - std)
            color = COLORS[profile]

            elements.extend([
                f'<line x1="{x:.1f}" y1="{upper:.1f}" '
                f'x2="{x:.1f}" y2="{lower:.1f}" '
                f'stroke="{color}" stroke-width="2"/>',
                f'<line x1="{x-6:.1f}" y1="{upper:.1f}" '
                f'x2="{x+6:.1f}" y2="{upper:.1f}" '
                f'stroke="{color}" stroke-width="2"/>',
                f'<line x1="{x-6:.1f}" y1="{lower:.1f}" '
                f'x2="{x+6:.1f}" y2="{lower:.1f}" '
                f'stroke="{color}" stroke-width="2"/>',
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" '
                f'fill="{color}"/>',
            ])

        point_string = " ".join(
            f"{x:.1f},{y:.1f}" for x, y in points
        )

        elements.append(
            f'<polyline points="{point_string}" '
            f'fill="none" stroke="{COLORS[profile]}" '
            f'stroke-width="3" stroke-linejoin="round"/>'
        )

    # Légende.
    legend_x = left + plot_width + 35
    legend_y = top + 35

    add_text(legend_x, legend_y - 15, "Profil vidéo", 14, "start", "bold")

    for i, profile in enumerate(PROFILES):
        y = legend_y + i * 32

        elements.extend([
            f'<line x1="{legend_x}" y1="{y}" '
            f'x2="{legend_x+28}" y2="{y}" '
            f'stroke="{COLORS[profile]}" stroke-width="3"/>',
            f'<circle cx="{legend_x+14}" cy="{y}" r="4" '
            f'fill="{COLORS[profile]}"/>',
        ])

        add_text(legend_x + 38, y + 5, profile, 13, "start")

    if focused_axis:
        add_text(
            legend_x, legend_y + 120,
            f"Axe Y resserré à partir de {ymin:.1f} %",
            11, "start"
        )

    add_text(
        width / 2, height - 5,
        "Barres verticales : ± écart-type",
        11
    )

    elements.append("</svg>")

    output = FIGDIR / filename
    output.write_text("\n".join(elements), encoding="utf-8")
    print("[SVG]", output)


def main():
    rows = read_runs()
    summary = calculate_summary(rows)

    print("[OK] Synthèse statistique :", len(summary), "combinaisons")

    for metric, title, unit, filename, focused in METRICS:
        make_svg(rows, metric, title, unit, filename, focused)

    print("\nGRAPHIQUES ET SYNTHESE GENERES")
    print("Essais analysés :", len(rows))
    print("Combinaisons :", len(summary))
    print("Dépendances externes : aucune")


if __name__ == "__main__":
    main()
