const pptxgen = require("pptxgenjs");
const path = require("path");
const fs = require("fs");

const pptx = new pptxgen();

pptx.layout = "LAYOUT_WIDE";
pptx.author = "Equipe Projet 5G - ENSA Marrakech";
pptx.subject = "Network Slicing eMBB et URLLC";
pptx.title = "Réseau 5G privé et Network Slicing";

const ROOT = path.resolve(__dirname, "..");
const FIGURES = path.join(ROOT, "figures/p547");
const OUTPUT = path.join(ROOT, "docs/p552/presentation_finale.pptx");

const NAVY = "17365D";
const BLUE = "147DAB";
const GREEN = "15803D";
const GRAY = "475569";
const WHITE = "FFFFFF";

function text(slide, value, x, y, w, h, options = {}) {
    slide.addText(value, {
        x, y, w, h,
        fontFace: "Arial",
        fontSize: 19,
        color: NAVY,
        margin: 0,
        valign: "mid",
        ...options
    });
}

function rect(slide, x, y, w, h, color) {
    slide.addShape(pptx.ShapeType.rect, {
        x, y, w, h,
        line: { color, transparency: 100 },
        fill: { color }
    });
}

function base(title, source = "") {
    const slide = pptx.addSlide();

    slide.background = { color: WHITE };

    rect(slide, 0, 0, 13.333, 0.13, BLUE);

    text(slide, title, 0.5, 0.35, 12.3, 0.8, {
        fontSize: 30,
        bold: true
    });

    text(slide, source, 0.5, 7.03, 11.8, 0.3, {
        fontSize: 10,
        color: GRAY
    });

    text(slide, String(pptx._slides.length),
         12.45, 7.03, 0.4, 0.3, {
        fontSize: 10,
        color: GRAY,
        align: "right"
    });

    return slide;
}

function points(slide, items, x = 0.7, y = 1.6, w = 11.5) {
    items.forEach((item, i) => {
        rect(slide, x, y + i * 0.88 + 0.22,
             0.08, 0.22, BLUE);

        text(slide, item, x + 0.25, y + i * 0.88,
             w - 0.25, 0.7, {
            fontSize: 21
        });
    });
}

function figure(slide, file, x, y, w, h) {

    const image = path.join(FIGURES, file);

    if (!fs.existsSync(image)) {
        throw new Error("Figure absente : " + image);
    }

    const png = fs.readFileSync(image);

    if (
        png.length < 24 ||
        png.toString("hex", 0, 8) !== "89504e470d0a1a0a"
    ) {
        throw new Error("Image PNG invalide : " + image);
    }

    const pixelWidth = png.readUInt32BE(16);
    const pixelHeight = png.readUInt32BE(20);

    if (!pixelWidth || !pixelHeight) {
        throw new Error("Dimensions invalides : " + image);
    }

    const ratio = Math.min(
        w / pixelWidth,
        h / pixelHeight
    );

    const imageWidth = pixelWidth * ratio;
    const imageHeight = pixelHeight * ratio;

    slide.addImage({
        path: image,
        x: x + (w - imageWidth) / 2,
        y: y + (h - imageHeight) / 2,
        w: imageWidth,
        h: imageHeight
    });
}

function graphSlide(title, file, value, explanation, source) {

    const slide = base(title, source);

    figure(slide, file, 0.4, 1.35, 8.7, 5.4);

    text(slide, value, 9.35, 1.85, 3.5, 1.35, {
        fontSize: 32,
        bold: true,
        color: GREEN
    });

    text(slide, explanation, 9.35, 3.3, 3.45, 2.8, {
        fontSize: 20,
        color: GRAY
    });

    return slide;
}

function table(slide, rows, widths) {

    const data = rows.map((row, i) =>
        row.map(value => ({
            text: value,
            options: {
                bold: i === 0,
                color: i === 0 ? WHITE : NAVY,
                fill: i === 0 ? NAVY : "F1F5F9"
            }
        }))
    );

    slide.addTable(data, {
        x: 0.7,
        y: 1.5,
        colW: widths,
        rowH: 0.75,
        fontFace: "Arial",
        fontSize: 17,
        margin: 0.12,
        color: NAVY,
        border: {
            type: "solid",
            pt: 0.5,
            color: "CBD5E1"
        },
        autoPage: false
    });
}

// 1. Page de garde

{
    const slide = pptx.addSlide();

    slide.background = { color: NAVY };

    rect(slide, 0.65, 1.25, 0.13, 3.6, "38BDF8");

    text(slide, "ENSA Marrakech", 1, 0.65, 10, 0.5, {
        fontSize: 21,
        color: WHITE
    });

    text(slide, "Réseau 5G privé\net Network Slicing",
         1, 1.35, 11.3, 2, {
        fontSize: 41,
        bold: true,
        color: WHITE
    });

    text(slide, "Étude des services eMBB et URLLC\npour la commande de grues industrielles",
         1, 3.6, 11.2, 1.1, {
        fontSize: 23,
        color: "BAE6FD"
    });

    text(slide, "Génie Réseaux, Systèmes et Services Programmables\nÉquipe M1–M5 | 2026–2027",
         1, 5.65, 11.2, 1, {
        fontSize: 18,
        color: WHITE
    });
}

// 2. Problématique

{
    const s = base("Vidéo et commandes sur un réseau partagé");

    points(s, [
        "La vidéo eMBB exige un débit important.",
        "Les commandes URLLC nécessitent une réponse rapide et fiable.",
        "La congestion peut dégrader le service de commande.",
        "Objectif : évaluer la séparation logique et la priorité IP."
    ]);
}

// 3. Architecture

{
    const s = base(
        "Architecture de la maquette 5G",
        "Sources : P5-36 et P5-50"
    );

    const nodes = [
        ["UE", "UERANSIM"],
        ["gNB", "UERANSIM"],
        ["UPF", "Open5GS"],
        ["Salle de contrôle", "10.200.0.12"]
    ];

    nodes.forEach((n, i) => {
        const x = 0.5 + i * 3.22;

        rect(s, x, 1.8, 2.65, 1.5, NAVY);

        text(s, n[0], x + 0.1, 2.05, 2.45, 0.45, {
            color: WHITE,
            bold: true,
            align: "center",
            fontSize: 20
        });

        text(s, n[1], x + 0.1, 2.6, 2.45, 0.45, {
            color: WHITE,
            align: "center",
            fontSize: 16
        });

        if (i < 3) {
            text(s, "→", x + 2.7, 2.2, 0.5, 0.6, {
                fontSize: 24,
                bold: true,
                align: "center"
            });
        }
    });

    text(s, "eMBB : SST 1 / DNN embb / 10.45.0.0/16",
         0.75, 4.05, 11.8, 0.6);

    text(s, "URLLC : SST 2 / DNN urllc / 10.46.0.0/16",
         0.75, 4.85, 11.8, 0.6);

    text(s, "Transport GTP-U, isolation par namespaces et QoS IP sur vh2",
         0.75, 5.65, 11.8, 0.6, {
            color: GRAY
        });
}

// 4. Scénarios

{
    const s = base("Les trois scénarios expérimentaux",
                   "Source : P5-40");

    table(s, [
        ["Scénario", "Sessions PDU", "Traitement IP"],
        ["A", "Session partagée", "Plafond agrégé"],
        ["B", "eMBB et URLLC distinctes", "Plafond agrégé"],
        ["C", "eMBB et URLLC distinctes", "Priorité URLLC avec HTB"]
    ], [2, 4.8, 5.1]);

    text(s, "A/B : effet de la séparation logique",
         0.8, 5, 11.5, 0.6);

    text(s, "B/C : effet de la priorisation IP",
         0.8, 5.8, 11.5, 0.6, {
            bold: true,
            color: BLUE
        });
}

// 5. Automatisation

{
    const s = base("Orchestration et collecte des KPI",
                   "Sources : P5-39 et P5-47");

    points(s, [
        "Préparation des UE et validation des sessions PDU.",
        "Application du plafond UL et des règles Linux tc.",
        "Lancement simultané des flux vidéo et des commandes UDP.",
        "Surveillance CPU/RAM et sauvegarde des données brutes.",
        "Calcul des KPI et génération automatique des figures."
    ]);
}

// 6. Campagnes

{
    const s = base("Protocole expérimental T1, T2 et T3",
                   "Source : manifeste P5-46");

    table(s, [
        ["Campagne", "Variable étudiée", "Entrées"],
        ["T1", "1, 2, 3 et 5 grues", "36"],
        ["T2", "25, 50 et 100 Mbit/s", "27"],
        ["T3", "2×5, 4×5 et 2×10 Mbit/s", "27"],
        ["Total", "81 essais distincts et 9 réutilisés", "90"]
    ], [2.1, 7.6, 2.2]);

    text(s, "Trois répétitions de 60 secondes par configuration.",
         0.8, 5.55, 11.5, 0.5);

    text(s, "La réutilisation T1/T3 reste soumise à approbation formelle.",
         0.8, 6.2, 11.5, 0.5, {
            fontSize: 16,
            color: "B45309"
        });
}

// 7. T1

graphSlide(
    "T1 : le RTT augmente avec le nombre de grues",
    "T1/T1_urllc_rtt_mean_ms.png",
    "1 à 5 grues",
    "À 5 grues :\nA : 5,28 ms\nB : 5,55 ms\nC : 6,16 ms\n\nCPU : 100 %.",
    "Source : P5-47, campagne T1, n = 3 par configuration"
);

// 8. T2 RTT

graphSlide(
    "T2 : la priorité IP réduit le RTT sous congestion",
    "T2/T2_urllc_rtt_mean_ms.png",
    "−99,46 %",
    "À 25 Mbit/s :\nB : 402,82 ms\nC : 2,18 ms\n\np95 : 414,55 à 6,38 ms.",
    "Sources : P5-47 et P5-49, campagne T2, n = 3, 3 grues"
);

// 9. T2 pertes

graphSlide(
    "T2 : protection des commandes sous congestion",
    "T2/T2_urllc_loss_percent.png",
    "0 % de perte",
    "À 25 Mbit/s :\nA : 22,72 %\nB : 24,25 %\nC : 0 %\n\nLe débit vidéo reste proche de 24 Mbit/s.",
    "Sources : P5-47 et P5-49, campagne T2, n = 3, 3 grues"
);

// 10. T3

{
    const s = base(
        "T3 : le nombre de flux vidéo affecte les résultats",
        "Sources : P5-47 et P5-49, T3, n = 3 par configuration"
    );

    figure(s, "T3/T3_video_total_mbps.png",
           0.35, 1.45, 6.2, 4.25);

    figure(s, "T3/T3_urllc_rtt_p95_ms.png",
           6.75, 1.45, 6.2, 4.25);

    text(s,
        "À 60 Mbit/s offerts, le profil 4×5 dégrade le p95. En C : 23,17 ms et 2,62 % de pertes.",
        0.6, 5.85, 12.1, 0.9, {
            fontSize: 19,
            bold: true
        });
}

// 11. Limites

graphSlide(
    "La saturation CPU accompagne la dégradation",
    "T1/T1_cpu_mean_percent.png",
    "2 vCPU",
    "CPU proche de 100 %.\n\nLes mesures incluent les limites de la VM et des composants logiciels.\n\nAucune mesure physique radio NR.",
    "Sources : P5-41, P5-46 et P5-47"
);

// 12. Démonstration

{
    const s = base(
        "Démonstration : baseline B et priorité C",
        "Source : pilotes P5-40, 1 répétition par scénario"
    );

    table(s, [
        ["KPI", "B : baseline", "C : priorité"],
        ["RTT moyen", "1 226,59 ms", "2,83 ms"],
        ["RTT p95", "1 331,91 ms", "4,29 ms"],
        ["Pertes", "49,80 %", "0,47 %"],
        ["Débit vidéo", "7,706 Mbit/s", "7,652 Mbit/s"]
    ], [4.0, 3.95, 3.95]);

    text(s,
        "1 grue, 2 caméras de 5 Mbit/s, plafond UL de 8 Mbit/s.",
        0.8, 5.6, 11.6, 0.6);

    text(s,
        "Démonstration en direct ou restitution des mesures enregistrées.",
        0.8, 6.25, 11.6, 0.6, {
            fontSize: 17,
            color: GRAY
        });
}

// 13. Conclusion

{
    const s = base("Conclusion et perspectives");

    points(s, [
        "La séparation logique distingue les deux services.",
        "La priorité IP réduit fortement le RTT sous congestion UL.",
        "La saturation CPU limite les performances à forte charge.",
        "Les résultats caractérisent une maquette logicielle 5G.",
        "Perspectives : ressources supplémentaires et validation radio."
    ]);
}

pptx.writeFile({ fileName: OUTPUT })
    .then(() => {
        console.log("=== PRESENTATION P5-52 ===");
        console.log("Diapositives :", pptx._slides.length);
        console.log("Fichier :", OUTPUT);
        console.log("GENERATION PPTX : OK");
    })
    .catch(error => {
        console.error(error);
        process.exitCode = 1;
    });
