#!/usr/bin/env python3
import csv
import json
import math
import statistics
from pathlib import Path

M5 = Path.home() / "workspaces/m5-integration"
OUT = Path.home() / "workspaces/m3-embb/results/p5-43"
OUT.mkdir(parents=True, exist_ok=True)

BASE_FIELDS = [
    "run_id", "profile", "source_campaign", "scenario",
    "cranes", "repetition", "capacity_ul_mbps", "data_type",
    "flow_id", "service", "protocol", "direction", "duration_s",
    "sent_bytes", "received_bytes", "total_packets", "lost_packets",
    "sent_throughput_mbps", "received_throughput_mbps",
    "throughput_mbps", "loss_percent", "iperf_jitter_ms",
    "sent_commands", "received_commands", "lost_commands",
    "rtt_mean_ms", "rtt_p95_ms", "jitter_ms",
    "flow_status", "run_path"
]

SUMMARY_FIELDS = [
    "run_id", "profile", "source_campaign", "scenario",
    "cranes", "repetition", "capacity_ul_mbps",
    "cameras_per_crane", "camera_bitrate_mbps",
    "camera_flows", "video_target_mbps",
    "video_total_sent_mbps", "video_total_received_mbps",
    "video_total_mbps",
    "video_mean_flow_loss_percent",
    "urllc_sent_commands", "urllc_received_commands",
    "urllc_lost_commands", "urllc_loss_percent",
    "urllc_rtt_mean_ms", "urllc_rtt_p95_ms", "urllc_jitter_ms",
    "cpu_mean_percent", "cpu_max_percent",
    "cpu_saturation_percent", "ram_mean_percent", "ram_max_percent",
    "valid_flows", "invalid_flows", "run_status", "run_path"
]

def write_csv(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def n(value):
    if value in (None, ""):
        return None
    return float(value)

def camera_iperf_metrics(run, flow_id):
    raw_path = run / "raw" / f"{flow_id}.json"

    if not raw_path.is_file():
        raise FileNotFoundError(
            f"JSON iPerf3 manquant pour {flow_id}: {raw_path}"
        )

    data = json.loads(raw_path.read_text(encoding="utf-8"))
    end = data.get("end", {})

    sent = end.get("sum_sent")
    received = end.get("sum_received")

    if not isinstance(sent, dict) or not isinstance(received, dict):
        raise ValueError(
            f"sum_sent/sum_received absent dans {raw_path}"
        )

    try:
        return {
            "sent_bytes": int(sent["bytes"]),
            "received_bytes": int(received["bytes"]),
            "sent_throughput_mbps": round(
                float(sent["bits_per_second"]) / 1_000_000, 6
            ),
            "received_throughput_mbps": round(
                float(received["bits_per_second"]) / 1_000_000, 6
            ),
        }
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(
            f"Mesures iPerf3 invalides dans {raw_path}: {exc}"
        ) from exc


def stats(values):
    values = sorted(values)
    if not values:
        return None, None, None
    mean = statistics.mean(values)
    p95 = values[math.ceil(0.95 * len(values)) - 1]
    jitter = statistics.pstdev(values) if len(values) > 1 else 0.0
    return round(mean, 6), round(p95, 6), round(jitter, 6)

# Les R1 proviennent des pilotes. Pour A, on retient la première série R2/R3.
official = [
    ("4x5", "A", 1, "PILOT_P2_4X5_A/20261219T145323_666986Z_A_r01"),
    ("4x5", "A", 2, "P2_4x5/20261219T152117_066626Z_A_r02"),
    ("4x5", "A", 3, "P2_4x5/20261219T152306_686528Z_A_r03"),
    ("4x5", "B", 1, "P2_4x5/20261219T160030_439126Z_B_r01"),
    ("4x5", "B", 2, "P2_4x5/20261219T160221_811855Z_B_r02"),
    ("4x5", "B", 3, "P2_4x5/20261219T160413_246486Z_B_r03"),
    ("4x5", "C", 1, "P2_4x5/20261219T171143_911491Z_C_r01"),
    ("4x5", "C", 2, "P2_4x5/20261219T171335_116852Z_C_r02"),
    ("4x5", "C", 3, "P2_4x5/20261219T171526_368483Z_C_r03"),

    ("2x10", "A", 1, "PILOT_P3_2X10_A/20261219T145932_865229Z_A_r01"),
    ("2x10", "A", 2, "P3_2x10/20261219T152456_698893Z_A_r02"),
    ("2x10", "A", 3, "P3_2x10/20261219T152646_565006Z_A_r03"),
    ("2x10", "B", 1, "P3_2x10/20261219T160604_483253Z_B_r01"),
    ("2x10", "B", 2, "P3_2x10/20261219T160755_000960Z_B_r02"),
    ("2x10", "B", 3, "P3_2x10/20261219T160946_037778Z_B_r03"),
    ("2x10", "C", 1, "P3_2x10/20261219T171718_242401Z_C_r01"),
    ("2x10", "C", 2, "P3_2x10/20261219T171909_214183Z_C_r02"),
    ("2x10", "C", 3, "P3_2x10/20261219T172100_056928Z_C_r03"),
]

extras = [
    ("4x5", "P2_4x5/20261219T153414_321986Z_A_r02"),
    ("4x5", "P2_4x5/20261219T153604_245604Z_A_r03"),
    ("2x10", "P3_2x10/20261219T153754_259276Z_A_r02"),
    ("2x10", "P3_2x10/20261219T153943_538141Z_A_r03"),
]

def read_t3(profile, relative):
    run = M5 / "results/raw/T3" / relative
    meta = json.loads((run / "metadata.json").read_text())
    validation = json.loads((run / "validation.json").read_text())
    cfg = meta["configuration"]
    traffic = cfg["traffic"]
    scenario = cfg["scenario"]
    repetition = meta["repetition"]
    run_id = meta["run_id"]

    invalid = [x for x in validation if x.get("status") != "valid"]
    if invalid:
        raise ValueError(f"Flux non valide dans {run}: {invalid}")

    vmap = {x["flow_id"]: x for x in validation}
    flows = []
    video = []

    for kp in sorted((run / "kpi").glob("*_kpi.json")):
        flow_id = kp.stem.removesuffix("_kpi")
        d = json.loads(kp.read_text())
        if flow_id not in vmap or vmap[flow_id].get("status") != "valid":
            raise ValueError(f"Validation vidéo absente/invalide: {flow_id}")

        camera_metrics = camera_iperf_metrics(run, flow_id)

        row = {
            "run_id": run_id, "profile": profile,
            "source_campaign": "T3", "scenario": scenario,
            "cranes": 3, "repetition": repetition,
            "capacity_ul_mbps": cfg["network"]["aggregate_capacity_mbps"],
            "data_type": "real", "flow_id": flow_id,
            "service": "video", "protocol": d.get("protocol", "UDP"),
            "direction": d.get("direction", "UL"),
            "duration_s": d.get("duration_s"),
            "sent_bytes": camera_metrics["sent_bytes"],
            "received_bytes": camera_metrics["received_bytes"],
            "total_packets": d.get("total_packets"),
            "lost_packets": d.get("lost_packets"),
            "sent_throughput_mbps": camera_metrics["sent_throughput_mbps"],
            "received_throughput_mbps": camera_metrics["received_throughput_mbps"],
            "throughput_mbps": camera_metrics["received_throughput_mbps"],
            "loss_percent": d.get("loss_percent"),
            "iperf_jitter_ms": d.get("iperf_jitter_ms"),
            "flow_status": "valid",
            "run_path": str(run.relative_to(M5))
        }
        flows.append(row)
        video.append(row)

    expected_cameras = 12 if profile == "4x5" else 6
    if len(video) != expected_cameras:
        raise ValueError(
            f"{run_id}: {len(video)} caméras au lieu de {expected_cameras}"
        )

    all_rtts = []
    sent_total = received_total = lost_total = 0

    for command_file in sorted((run / "raw").glob("crane*_urllc.csv")):
        crane_id = command_file.stem.split("_")[0]
        flow_id = f"{crane_id}_urllc"

        with command_file.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            required = {"seq", "t_envoi_ns", "t_recu_ns", "rtt_ms", "perdu"}
            if not required.issubset(reader.fieldnames or []):
                raise ValueError(f"Format URLLC inattendu : {command_file}")
            rows = list(reader)

        sent = len(rows)
        lost = sum(int(r["perdu"]) for r in rows)
        rtts = [
            float(r["rtt_ms"]) for r in rows
            if int(r["perdu"]) == 0 and r["rtt_ms"].strip()
        ]
        received = sent - lost

        checked = vmap.get(flow_id)
        if not checked:
            raise ValueError(f"Validation URLLC absente : {flow_id}")
        if (sent, received, lost) != (
            checked["sent"], checked["received"], checked["lost"]
        ):
            raise ValueError(f"Écart CSV/validation pour {run_id} {flow_id}")

        mean, p95, jitter = stats(rtts)
        all_rtts.extend(rtts)
        sent_total += sent
        received_total += received
        lost_total += lost

        flows.append({
            "run_id": run_id, "profile": profile,
            "source_campaign": "T3", "scenario": scenario,
            "cranes": 3, "repetition": repetition,
            "capacity_ul_mbps": cfg["network"]["aggregate_capacity_mbps"],
            "data_type": "real", "flow_id": flow_id,
            "service": "urllc", "direction": "DL_UL",
            "sent_commands": sent, "received_commands": received,
            "lost_commands": lost,
            "loss_percent": round(100 * lost / sent, 6) if sent else None,
            "rtt_mean_ms": mean, "rtt_p95_ms": p95, "jitter_ms": jitter,
            "flow_status": "valid",
            "run_path": str(run.relative_to(M5))
        })

    if len([f for f in flows if f["service"] == "urllc"]) != 3:
        raise ValueError(f"Il manque un flux URLLC dans {run_id}")

    resource_file = run / "monitoring/resource_summary.json"
    resources = json.loads(resource_file.read_text())
    mean, p95, jitter = stats(all_rtts)

    summary = {
        "run_id": run_id, "profile": profile,
        "source_campaign": "T3", "scenario": scenario,
        "cranes": 3, "repetition": repetition,
        "capacity_ul_mbps": cfg["network"]["aggregate_capacity_mbps"],
        "cameras_per_crane": traffic["cameras_per_crane"],
        "camera_bitrate_mbps": traffic["camera_bitrate_mbps"],
        "camera_flows": len(video),
        "video_target_mbps": len(video) * traffic["camera_bitrate_mbps"],
        "video_total_sent_mbps": round(
            sum(float(x["sent_throughput_mbps"]) for x in video), 6
        ),
        "video_total_received_mbps": round(
            sum(float(x["received_throughput_mbps"]) for x in video), 6
        ),
        "video_total_mbps": round(
            sum(float(x["received_throughput_mbps"]) for x in video), 6
        ),
        "video_mean_flow_loss_percent": round(
            statistics.mean(float(x["loss_percent"]) for x in video), 6
        ),
        "urllc_sent_commands": sent_total,
        "urllc_received_commands": received_total,
        "urllc_lost_commands": lost_total,
        "urllc_loss_percent": round(100 * lost_total / sent_total, 6),
        "urllc_rtt_mean_ms": mean, "urllc_rtt_p95_ms": p95,
        "urllc_jitter_ms": jitter,
        "cpu_mean_percent": resources.get("cpu_mean_percent"),
        "cpu_max_percent": resources.get("cpu_max_percent"),
        "cpu_saturation_percent": resources.get("cpu_saturation_percent"),
        "ram_mean_percent": resources.get("ram_mean_percent"),
        "ram_max_percent": resources.get("ram_max_percent"),
        "valid_flows": len(validation), "invalid_flows": 0,
        "run_status": meta.get("status"),
        "run_path": str(run.relative_to(M5))
    }
    return flows, summary

# T1 : profil de référence 2 caméras x 5 Mbps, trois grues.
t1_flows_path = M5 / "results/raw/T1/consolidated/t1_flows.csv"
t1_summary_path = M5 / "results/raw/T1/consolidated/t1_summary.csv"

with t1_flows_path.open(encoding="utf-8-sig", newline="") as f:
    t1_flows = [
        r for r in csv.DictReader(f)
        if r["cranes"] == "3" and r["scenario"] in "ABC"
    ]

with t1_summary_path.open(encoding="utf-8-sig", newline="") as f:
    t1_summaries = {
        r["run_id"]: r for r in csv.DictReader(f)
        if r["cranes"] == "3" and r["scenario"] in "ABC"
    }

t1_groups = {}
for r in t1_flows:
    t1_groups.setdefault(r["run_id"], []).append(r)

if len(t1_groups) != 9:
    raise ValueError(f"T1 : 9 runs attendus, {len(t1_groups)} trouvés")

flow_rows = []
summary_rows = []

for run_id, items in sorted(t1_groups.items()):
    meta = items[0]
    t1_video_rows = []
    t1_run = M5 / "results/raw/T1" / run_id

    for r in items:
        row = dict(r)

        if row.get("service") == "video":
            camera_metrics = camera_iperf_metrics(t1_run, row["flow_id"])
            row.update(camera_metrics)
            row["throughput_mbps"] = camera_metrics["received_throughput_mbps"]
            t1_video_rows.append(row)

        row.update({
            "profile": "2x5",
            "source_campaign": "T1_REUSED",
            "run_path": f"results/raw/T1/{run_id}",
            "flow_status": "validated_in_T1"
        })
        flow_rows.append(row)

    s = t1_summaries.get(run_id, {})
    videos = t1_video_rows
    commands = [r for r in items if r["service"] == "urllc"]

    video_sent_total = round(
        sum(float(x["sent_throughput_mbps"]) for x in videos), 6
    )
    video_received_total = round(
        sum(float(x["received_throughput_mbps"]) for x in videos), 6
    )

    summary_rows.append({
        "run_id": run_id, "profile": "2x5",
        "source_campaign": "T1_REUSED", "scenario": meta["scenario"],
        "cranes": 3, "repetition": meta["repetition"],
        "capacity_ul_mbps": 100, "cameras_per_crane": 2,
        "camera_bitrate_mbps": 5, "camera_flows": len(videos),
        "video_target_mbps": 30,
        "video_total_sent_mbps": video_sent_total,
        "video_total_received_mbps": video_received_total,
        "video_total_mbps": video_received_total,
        "video_mean_flow_loss_percent": round(
            statistics.mean(float(x["loss_percent"]) for x in videos), 6
        ),
        "urllc_sent_commands": s.get("urllc_sent_commands"),
        "urllc_received_commands": s.get("urllc_received_commands"),
        "urllc_lost_commands": s.get("urllc_lost_commands"),
        "urllc_loss_percent": s.get("urllc_loss_percent"),
        "urllc_rtt_mean_ms": s.get("urllc_rtt_mean_ms"),
        "urllc_rtt_p95_ms": s.get("urllc_rtt_p95_ms"),
        "urllc_jitter_ms": s.get("urllc_jitter_ms"),
        "cpu_mean_percent": s.get("cpu_mean_percent"),
        "cpu_max_percent": s.get("cpu_max_percent"),
        "cpu_saturation_percent": s.get("cpu_saturation_percent"),
        "ram_mean_percent": s.get("ram_mean_percent"),
        "ram_max_percent": s.get("ram_max_percent"),
        "valid_flows": len(items), "invalid_flows": 0,
        "run_status": "validated_in_T1",
        "run_path": f"results/raw/T1/{run_id}"
    })

# T3 : 18 répétitions officielles des deux profils supplémentaires.
for profile, scenario, repetition, relative in official:
    flows, summary = read_t3(profile, relative)
    flow_rows.extend(flows)
    summary_rows.append(summary)

# Les quatre répétitions A supplémentaires sont conservées à part.
extra_rows = []
for profile, relative in extras:
    flows, _ = read_t3(profile, relative)
    for r in flows:
        r["source_campaign"] = "T3_EXTRA_A"
    extra_rows.extend(flows)

if len(summary_rows) != 27:
    raise ValueError(f"27 expériences attendues, {len(summary_rows)} trouvées")

if len({r["run_id"] for r in summary_rows}) != 27:
    raise ValueError("Doublon dans les 27 expériences officielles")

# Vérification de la couverture 3 profils x 3 scénarios x 3 répétitions.
for profile in ("2x5", "4x5", "2x10"):
    for scenario in "ABC":
        subset = [
            r for r in summary_rows
            if r["profile"] == profile and r["scenario"] == scenario
        ]
        reps = sorted(int(r["repetition"]) for r in subset)
        if reps != [1, 2, 3]:
            raise ValueError(
                f"Couverture incorrecte {profile}/{scenario}: {reps}"
            )

write_csv(OUT / "P5-43_runs.csv", summary_rows, SUMMARY_FIELDS)
write_csv(OUT / "P5-43_flows.csv", flow_rows, BASE_FIELDS)
write_csv(OUT / "P5-43_extra_A_repeats.csv", extra_rows, BASE_FIELDS)

readme = """# P5-43 — Campagne T3

## Couverture consolidée
- 2x5 Mbps : 9 essais T1 réutilisés (3 scénarios x 3 répétitions, 3 grues).
- 4x5 Mbps : 9 essais T3.
- 2x10 Mbps : 9 essais T3.
- Total principal : 27 essais.
- Quatre répétitions A supplémentaires conservées séparément dans
  `P5-43_extra_A_repeats.csv`, exclues du calcul principal.

## Fichiers
- `P5-43_runs.csv` : un enregistrement par essai.
- `P5-43_flows.csv` : mesures par caméra et par grue/flux URLLC.
- `P5-43_extra_A_repeats.csv` : essais A supplémentaires, conservés à part.

## Calcul des commandes URLLC
Les journaux T3 utilisent les colonnes `seq`, `t_envoi_ns`,
`t_recu_ns`, `rtt_ms`, `perdu`. Les KPI sont recalculés directement
depuis ces CSV. Les débits vidéo émis et reçus proviennent des JSON
iPerf3 `raw/{flow_id}.json` (`end.sum_sent` et `end.sum_received`).
Les pertes, paquets et jitter vidéo proviennent des fichiers `*_kpi.json`.
Les fichiers bruts sources n'ont pas été modifiés.

## Limite expérimentale
La VM dispose de 2 vCPU. Les campagnes présentent un CPU moyen proche
de 99 à 100 %, alors que la RAM moyenne reste autour de 16 à 17 %.
Les résultats sont donc à interpréter en tenant compte de la saturation
CPU : les dégradations ne peuvent pas être attribuées exclusivement
à la congestion réseau.
"""
(OUT / "README.md").write_text(readme, encoding="utf-8")

print("CONSOLIDATION TERMINEE")
print("Essais officiels :", len(summary_rows))
print("Flux consolidés :", len(flow_rows))
print("Flux des essais A supplémentaires :", len(extra_rows))
print("Dossier :", OUT)
for p in sorted(OUT.iterdir()):
    print(p.name, p.stat().st_size, "octets")
