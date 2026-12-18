import csv
import html
from pathlib import Path

base = Path.home() / "workspaces/m5-integration/results/p5-31"
files = [
    ("Avec capture", base / "kpi_summary.csv"),
    ("Sans capture", base / "kpi_summary_no_capture.csv"),
]

data = []
for label, path in files:
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["slice"] == "eMBB":
                data.append({
                    "label": f'{label} — {row["flow_id"]}',
                    "target": float(row["target_mbps"]),
                    "received": float(row["throughput_mbps"]),
                })

if not data:
    raise SystemExit("Aucune mesure eMBB trouvée.")

width, height = 900, 150 + len(data) * 65
x0, scale = 270, 90
svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
    '<rect width="100%" height="100%" fill="white"/>',
    '<style>text{font-family:Arial,sans-serif;fill:#333}.title{font-size:22px;font-weight:bold}.label{font-size:15px}.value{font-size:14px}.grid{stroke:#ddd;stroke-width:1}</style>',
    '<text x="40" y="38" class="title">Débit eMBB reçu — mesures P5-31</text>',
    '<text x="40" y="68" class="label">Comparaison du débit reçu avec la cible de 5 Mbit/s</text>',
]

for tick in range(6):
    x = x0 + tick * scale
    svg.append(f'<line x1="{x}" y1="95" x2="{x}" y2="{height-35}" class="grid"/>')
    svg.append(f'<text x="{x}" y="{height-12}" text-anchor="middle" class="value">{tick}</text>')

for i, item in enumerate(data):
    y = 120 + i * 65
    bar_width = item["received"] * scale
    target_x = x0 + item["target"] * scale
    svg.append(f'<text x="40" y="{y+19}" class="label">{html.escape(item["label"])}</text>')
    svg.append(f'<rect x="{x0}" y="{y}" width="{bar_width:.2f}" height="26" rx="4" fill="#b58b63"/>')
    svg.append(f'<line x1="{target_x}" y1="{y-5}" x2="{target_x}" y2="{y+31}" stroke="#7b3f24" stroke-width="3"/>')
    svg.append(f'<text x="{x0+bar_width+8:.2f}" y="{y+19}" class="value">{item["received"]:.6f} Mbps</text>')

svg.append(f'<text x="{x0}" y="{height-12}" class="value">Débit (Mbit/s)</text>')
svg.append('</svg>')

out = Path.home() / "workspaces/m3-embb/analysis/figures/p548_embb_throughput.svg"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(svg), encoding="utf-8")
print(f"Graphique créé : {out}")
print(f"Nombre de mesures eMBB : {len(data)}")
