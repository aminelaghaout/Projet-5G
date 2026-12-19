import csv
import math
import statistics
from pathlib import Path

ROOT = Path("results/p5-43")
OUT = ROOT / "figures"
OUT.mkdir(parents=True, exist_ok=True)

with (ROOT / "P5-43_runs.csv").open(newline="") as f:
    rows = list(csv.DictReader(f))

profiles = ["2x5", "4x5", "2x10"]
scenarios = ["A", "B", "C"]

metrics = [
    ("video_total_mbps", "Débit vidéo reçu (Mbps)", "P5-43_video_throughput.svg"),
    ("urllc_loss_percent", "Pertes URLLC (%)", "P5-43_urllc_loss.svg"),
    ("cpu_mean_percent", "CPU moyen (%)", "P5-43_cpu_usage.svg"),
]

summary = []
for profile in profiles:
    for scenario in scenarios:
        selected = [
            r for r in rows
            if r["profile"] == profile and r["scenario"] == scenario
        ]
        if len(selected) != 3:
            raise ValueError(f"Répétitions incorrectes : {profile}/{scenario}")

        item = {"profile": profile, "scenario": scenario, "repetitions": 3}
        for key, _, _ in metrics:
            values = [float(r[key]) for r in selected]
            item[key + "_mean"] = round(statistics.mean(values), 6)
            item[key + "_std"] = round(statistics.stdev(values), 6)
        summary.append(item)

with (ROOT / "P5-43_profile_scenario_summary.csv").open("w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(summary[0]))
    writer.writeheader()
    writer.writerows(summary)

colors = {"2x5": "#64748b", "4x5": "#2563eb", "2x10": "#d97706"}

def make_chart(metric, title, filename):
    values = [
        float(r[metric]) for r in rows
    ]
    ymax = max(values) * 1.15
    ymax = max(ymax, 1)
    if metric == "cpu_mean_percent":
        ymax = 100

    W, H = 900, 520
    left, top, plot_w, plot_h = 85, 75, 550, 350
    xs = [left, left + plot_w / 2, left + plot_w]

    def y(v):
        return top + plot_h - max(0, min(v, ymax)) / ymax * plot_h

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">',
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="450" y="35" text-anchor="middle" font-size="21" font-weight="bold">{title}</text>'
    ]

    for i in range(5):
        value = ymax * i / 4
        yy = y(value)
        svg.append(f'<line x1="{left}" y1="{yy}" x2="{left+plot_w}" y2="{yy}" stroke="#dddddd"/>')
        svg.append(f'<text x="{left-12}" y="{yy+5}" text-anchor="end" font-size="13">{value:.2f}</text>')

    svg.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#333"/>')
    svg.append(f'<line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}" stroke="#333"/>')

    for i, scenario in enumerate(scenarios):
        svg.append(f'<text x="{xs[i]}" y="{top+plot_h+28}" text-anchor="middle" font-size="15">Scénario {scenario}</text>')

    for profile in profiles:
        means, coords = [], []
        for scenario in scenarios:
            selected = [
                float(r[metric]) for r in rows
                if r["profile"] == profile and r["scenario"] == scenario
            ]
            mean = statistics.mean(selected)
            sd = statistics.stdev(selected)
            means.append(mean)
            coords.append((mean, sd))

        path = " ".join(
            f"{'M' if i == 0 else 'L'} {xs[i]} {y(v[0])}"
            for i, v in enumerate(coords)
        )
        color = colors[profile]
        svg.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="3"/>')

        for i, (mean, sd) in enumerate(coords):
            yy1, yy2 = y(mean + sd), y(max(0, mean - sd))
            svg.append(f'<line x1="{xs[i]}" y1="{yy1}" x2="{xs[i]}" y2="{yy2}" stroke="{color}" stroke-width="2"/>')
            svg.append(f'<circle cx="{xs[i]}" cy="{y(mean)}" r="6" fill="{color}"/>')

    for i, profile in enumerate(profiles):
        yy = 125 + i * 35
        svg.append(f'<line x1="690" y1="{yy}" x2="720" y2="{yy}" stroke="{colors[profile]}" stroke-width="3"/>')
        svg.append(f'<text x="730" y="{yy+5}" font-size="15">{profile}</text>')

    svg.append('<text x="450" y="490" text-anchor="middle" font-size="13">Moyenne ± écart-type sur 3 répétitions</text>')
    svg.append('</svg>')

    (OUT / filename).write_text("\n".join(svg), encoding="utf-8")

for metric, title, filename in metrics:
    make_chart(metric, title, filename)

print("Consolidation graphique terminée.")
print("Synthèse :", ROOT / "P5-43_profile_scenario_summary.csv")
for p in sorted(OUT.glob("*.svg")):
    print("Graphique :", p)
