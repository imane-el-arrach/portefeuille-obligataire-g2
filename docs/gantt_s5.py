"""Generate the editable seven-week Gantt workbook and its two PNG views."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
WORKBOOK = DOCS / "gantt_source.xlsx"
PLANNED_PNG = DOCS / "gantt_previsionnel.png"
ACTUAL_PNG = DOCS / "gantt.png"

TASK_HEADERS = [
    "ID",
    "Phase",
    "Tâche",
    "Responsable",
    "Début prévu (S)",
    "Fin prévue (S)",
    "Début réel (S)",
    "Fin réelle (S)",
    "Période réalisée",
    "Statut",
    "Preuves / note",
]
MILESTONE_HEADERS = ["ID", "Semaine prévue", "Jalon", "Statut réel", "Preuve / note"]
EVIDENCE_HEADERS = ["ID", "Source", "Constat / limite"]

OWNER_COLORS = {
    "Ikram": "#8A4FA3",
    "Aya": "#2878B5",
    "Imane": "#187451",
    "Zineb": "#D08027",
    "Toute l'équipe": "#65717E",
}
STATUSES = ("Terminé", "En cours", "En retard", "À faire", "À confirmer")


def task(task_id, phase, title, owner, start, end, status, evidence):
    return {
        "ID": task_id,
        "Phase": phase,
        "Tâche": title,
        "Responsable": owner,
        "Début prévu (S)": start,
        "Fin prévue (S)": end,
        "Début réel (S)": None,
        "Fin réelle (S)": None,
        "Période réalisée": "À confirmer",
        "Statut": status,
        "Preuves / note": evidence,
    }


DEFAULT_TASKS = [
    task("T01", "S1 – Cadrage et théorie", "Création du dépôt GitHub", "Zineb", 1, 1, "Terminé", "E01; dépôt et historique Git disponibles; semaine réelle non déduite."),
    task("T02", "S1 – Cadrage et théorie", "Installation Docker et Odoo", "Imane", 1, 1, "À confirmer", "E02; fichiers de configuration présents, installation effective non vérifiée."),
    task("T03", "S1 – Cadrage et théorie", "Fiche de lecture", "Zineb", 1, 1, "À confirmer", "E03; PDF présent, finalisation/validation à confirmer."),
    task("T04", "S1 – Cadrage et théorie", "Schéma de base de données", "Imane", 1, 1, "Terminé", "E04; modèles Odoo versionnés."),
    task("T05", "S1 – Cadrage et théorie", "Gantt prévisionnel", "Zineb", 1, 1, "Terminé", "E05; ancien planning conservé dans Sheet1 et archive PNG."),
    task("T06", "S2 – Prototype Python", "Données des obligations", "Aya", 2, 2, "Terminé", "E06; data/bonds.csv et code source versionnés."),
    task("T07", "S2 – Prototype Python", "Valorisation et calcul du YTM", "Aya", 2, 2, "Terminé", "E07; fonctions et tests Python; 70 tests passent."),
    task("T08", "S2 – Prototype Python", "Duration de Macaulay et duration modifiée", "Aya", 2, 2, "Terminé", "E07; fonctions et tests Python; 70 tests passent."),
    task("T09", "S2 – Prototype Python", "Bootstrap de la courbe zéro-coupon", "Aya", 2, 2, "Terminé", "E08; notebook avec résultats et tests Python."),
    task("T10", "S2 – Prototype Python", "Tests pytest", "Ikram", 2, 2, "Terminé", "E07; exécution observée: 70 passed."),
    task("T11", "S3 – Extension Odoo", "Création du modèle cours.obligation", "Imane", 3, 3, "Terminé", "E09; commits du modèle, vues et données de démonstration."),
    task("T12", "S3 – Extension Odoo", "Intégration des calculs financiers", "Imane + Aya", 3, 3, "Terminé", "E10; intégration Odoo versionnée; tests Odoo non exécutés ici."),
    task("T13", "S3 – Extension Odoo", "Vues liste et formulaire", "Imane", 3, 3, "Terminé", "E09; vues Odoo versionnées."),
    task("T14", "S3 – Extension Odoo", "Tests Odoo", "Ikram", 3, 3, "À confirmer", "E11; tests présents, exécution impossible sans Docker Engine."),
    task("T15", "S4 – Vues et IA", "Coloration des lignes et filtre d'échéance", "Imane", 4, 4, "Terminé", "E12; fonctionnalités et tests Odoo versionnés; suite non exécutée ici."),
    task("T16", "S4 – Vues et IA", "Modèles cours.portefeuille et cours.taux_zero", "Imane", 4, 4, "Terminé", "E13; modèles et tests Odoo versionnés."),
    task("T17", "S4 – Vues et IA", "Entraînement du modèle IA", "Ikram", 4, 4, "Terminé", "E14; notebook avec modèle sauvegardé et résultats."),
    task("T18", "S4 – Vues et IA", "Validation Leave-One-Out et comparaison MAE/RMSE", "Ikram", 4, 4, "Terminé", "E14; notebook: polynomial degré 2, MAE 0,030986 et RMSE 0,036266 point de %."),
    task("T19", "S4 – Vues et IA", "Création de src/courbe.py", "Ikram", 4, 4, "Terminé", "E15; commit et tests Python."),
    task("T20", "S4 – Vues et IA", "Rotation des rôles", "Toute l'équipe", 4, 4, "Terminé", "E16; rôles après rotation inscrits dans README et ancien Gantt."),
    task("T21", "S5 – Intégration", "Intégration des calculs financiers dans Odoo", "Aya + Zineb", 5, 5, "Terminé", "E17; intégration versionnée; 70 tests Python passent."),
    task("T22", "S5 – Intégration", "Boutons de calcul du portefeuille et de la courbe zéro-coupon", "Aya", 5, 5, "Terminé", "E18; boutons et tests d'intégration Odoo versionnés."),
    task("T23", "S5 – Intégration", "Intégration du modèle IA dans Odoo", "Imane", 5, 5, "Terminé", "E19; prédiction IA et tests versionnés."),
    task("T24", "S5 – Intégration", "Prédiction des taux à 6 et 7 ans", "Imane + Zineb", 5, 5, "Terminé", "E20; horizon borné et tests versionnés."),
    task("T25", "S5 – Intégration", "Tests d'intégration Python/Odoo/IA", "Ikram + Aya + Imane", 5, 5, "À confirmer", "E11; tests Odoo présents mais non exécutés, Docker Engine indisponible."),
    task("T26", "S6 – Tests et rédaction", "Finalisation du module Odoo", "Aya", 6, 6, "À confirmer", "E21; état final du module et validation Odoo à confirmer."),
    task("T27", "S6 – Tests et rédaction", "Correction des anomalies", "Toute l'équipe", 6, 6, "À confirmer", "E21; aucun registre des anomalies résolues fourni."),
    task("T28", "S6 – Tests et rédaction", "Tests finaux", "Imane", 6, 6, "À confirmer", "E07; tests Python passent; tests Odoo finaux non exécutés."),
    task("T29", "S6 – Tests et rédaction", "Rapport final rédigé à 80 %", "Ikram", 6, 6, "À confirmer", "E22; avancement du rapport non vérifiable dans les fichiers examinés."),
    task("T30", "S6 – Tests et rédaction", "Mise à jour du Gantt", "Ikram", 6, 6, "Terminé", "Gantt_source.xlsx et les deux PNG générés par ce script; semaine réelle à confirmer."),
    task("T31", "S7 – Soutenance", "Finalisation du rapport", "Ikram", 7, 7, "À confirmer", "E22; version finale à confirmer."),
    task("T32", "S7 – Soutenance", "Préparation des diapositives", "Ikram", 7, 7, "À confirmer", "E22; fichier de présentation non vérifié."),
    task("T33", "S7 – Soutenance", "Démonstration de l'application", "Aya + Imane", 7, 7, "À confirmer", "E02; démonstration Odoo à confirmer."),
    task("T34", "S7 – Soutenance", "Remise du code source ZIP", "Ikram", 7, 7, "À confirmer", "E22; archive de remise non vérifiée."),
    task("T35", "S7 – Soutenance", "Soutenance orale de 15 minutes", "Toute l'équipe", 7, 7, "À confirmer", "E22; réalisation à confirmer."),
]

DEFAULT_MILESTONES = [
    ("M01", 1, "Mini-compte rendu S1", "À confirmer", "Jalon prévisionnel demandé; réalisation non documentée."),
    ("M02", 2, "Mini-compte rendu S2", "À confirmer", "Jalon prévisionnel demandé; réalisation non documentée."),
    ("M03", 3, "Mini-compte rendu S3", "À confirmer", "Jalon prévisionnel demandé; réalisation non documentée."),
    ("M04", 4, "Mini-compte rendu S4", "À confirmer", "Jalon prévisionnel demandé; réalisation non documentée."),
    ("M05", 4, "Rotation des rôles à la fin de S4", "Terminé", "Rôles après rotation documentés dans README et Gantt S4."),
    ("M06", 6, "Rapport final à 80 %", "À confirmer", "Avancement du rapport non vérifiable."),
    ("M07", 7, "Soutenance orale de 15 minutes", "À confirmer", "Réalisation à confirmer."),
]

DEFAULT_EVIDENCE = [
    ("E01", "Historique Git; dépôt imane-el-arrach/portefeuille-obligataire-g2; commit 0ce21f1", "Dépôt et historique disponibles; la date de création dans la semaine de projet n'est pas établie."),
    ("E02", "Dockerfile; docker-compose.yml; vérification Docker de cette session", "Configuration présente; le moteur Docker ne répond pas (pipe Docker Desktop absent), donc installation et tests Odoo runtime non vérifiés."),
    ("E03", "docs/Fiche de lecture théorique.pdf", "PDF présent; sa validation et son état final ne sont pas attestés."),
    ("E04", "addons/cours_derives/models/; commit 8975e3a", "Modèles Odoo actuels et commits associés au schéma/modèle."),
    ("E05", "docs/gantt_source.xlsx; docs/gantt.png; commits 8992e74 et 8dd6320", "Planning historique S2/S4. Le PNG S4 d'origine est archivé dans docs/gantt_s4.png."),
    ("E06", "data/bonds.csv; src/data.py; commit ff61b51", "Données et code de préparation présents/versionnés."),
    ("E07", "python -m pytest -q (session actuelle); tests/; src/pricing.py", "Résultat observé: 70 passed en 1,98 s. pytest.ini cible tests Python, pas les tests Odoo."),
    ("E08", "notebooks/02_modele_python.ipynb; notebooks/03_ia_courbe.ipynb", "Bootstrap et résultats de courbe enregistrés dans le notebook."),
    ("E09", "Commit 8975e3a; addons/cours_derives/models/obligation.py; vues et données de démonstration", "Implémentation Odoo versionnée; exécution des tests Odoo non vérifiée."),
    ("E10", "Commit a26afeb; addons/cours_derives/models/obligation.py; src/pricing.py", "Branchement des calculs financiers dans le modèle."),
    ("E11", "addons/cours_derives/tests/; Docker compose ps", "Tests Odoo présents; impossible de les lancer car le moteur Docker est indisponible."),
    ("E12", "Commit 2e51c73; addons/cours_derives/views/obligation_views.xml", "Colorations et filtre d'échéance versionnés."),
    ("E13", "Commit e6d3039; addons/cours_derives/models/portefeuille.py et taux_zero.py", "Deux modèles Odoo et tests associés présents."),
    ("E14", "Commit beb3f29; notebook 03_ia_courbe.ipynb", "LOO exécuté; polynôme degré 2: MAE 0,030986 et RMSE 0,036266 point de pourcentage."),
    ("E15", "Commit 9a0c80d; src/courbe.py; tests/test_modele_courbe.py", "Modèle de courbe et tests versionnés; la suite Python observée passe."),
    ("E16", "README.md; commit 0d3df10; docs/gantt_s4.png", "La composition des rôles avant/après et la rotation à la fin de S4 sont documentées."),
    ("E17", "Commit 321e1e3; addons/cours_derives/models/portefeuille.py", "Calculs de portefeuille raccordés dans Odoo."),
    ("E18", "Commits b29e6d4 et cd6681a; vues et tests portefeuille", "Boutons et tests d'intégration Odoo versionnés; exécution Odoo non vérifiée."),
    ("E19", "Commits 5715b95, cd18cad et 738e71e; src/courbe.py et tests", "Prédiction IA Odoo et garde-fou d'horizon avec tests versionnés."),
    ("E20", "Commit f7b185c; notebook 03_ia_courbe.ipynb", "Prédictions de maturité 6 et 7 ans présentes; tests de limite versionnés."),
    ("E21", "Historique Git jusqu'au 14 décembre 2026", "Des commits d'intégration et de correction existent; pas de checklist finale ni de registre d'anomalies fourni."),
    ("E22", "Fichiers visibles du dépôt", "Aucun rapport final, diaporama ou ZIP de remise identifiable dans les fichiers examinés; absence de fichier ne prouve pas l'absence de réalisation."),
]


def read_sheet_rows(ws, headers):
    values = list(ws.iter_rows(min_row=2, values_only=True))
    return [dict(zip(headers, row)) for row in values if row and row[0] is not None]


def style_sheet(ws, widths):
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor="1B5B45")
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 30
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
        if row[0].row % 2 == 0:
            for cell in row:
                cell.fill = PatternFill("solid", fgColor="F2F6F4")
    for column, width in widths.items():
        ws.column_dimensions[column].width = width


def ensure_workbook():
    if WORKBOOK.exists():
        wb = load_workbook(WORKBOOK)
    else:
        wb = Workbook()
        wb.active.title = "Historique"

    if "Planning 7 semaines" not in wb.sheetnames:
        ws = wb.create_sheet("Planning 7 semaines")
        ws.append(TASK_HEADERS)
        for item in DEFAULT_TASKS:
            ws.append([item.get(header) for header in TASK_HEADERS])
        validation = DataValidation(type="list", formula1='"Terminé,En cours,En retard,À faire,À confirmer"')
        ws.add_data_validation(validation)
        validation.add(f"J2:J{ws.max_row}")
        style_sheet(ws, {"A": 8, "B": 29, "C": 53, "D": 22, "E": 17, "F": 15, "G": 15, "H": 14, "I": 20, "J": 16, "K": 68})

    if "Jalons" not in wb.sheetnames:
        ws = wb.create_sheet("Jalons")
        ws.append(MILESTONE_HEADERS)
        for milestone in DEFAULT_MILESTONES:
            ws.append(milestone)
        style_sheet(ws, {"A": 10, "B": 18, "C": 44, "D": 18, "E": 68})

    if "Éléments probants" not in wb.sheetnames:
        ws = wb.create_sheet("Éléments probants")
        ws.append(EVIDENCE_HEADERS)
        for item in DEFAULT_EVIDENCE:
            ws.append(item)
        style_sheet(ws, {"A": 12, "B": 74, "C": 100})

    wb.save(WORKBOOK)


def load_data():
    wb = load_workbook(WORKBOOK, data_only=True)
    tasks = read_sheet_rows(wb["Planning 7 semaines"], TASK_HEADERS)
    milestones = read_sheet_rows(wb["Jalons"], MILESTONE_HEADERS)
    return tasks, milestones


def get_owner_color(owner):
    names = str(owner or "").split(" + ")
    return OWNER_COLORS.get(names[0], OWNER_COLORS["Toute l'équipe"])


def format_period(item):
    start = item.get("Début réel (S)")
    end = item.get("Fin réelle (S)")
    if isinstance(start, (int, float)) and isinstance(end, (int, float)):
        if start == end:
            return f"S{int(start)}"
        return f"S{int(start)}–S{int(end)}"
    return str(item.get("Période réalisée") or "À confirmer")


def render_gantt(tasks, milestones, actual, output):
    phases = []
    grouped = {}
    for item in tasks:
        phase = str(item["Phase"])
        if phase not in grouped:
            phases.append(phase)
            grouped[phase] = []
        grouped[phase].append(item)

    rows = []
    phase_spans = []
    y = 0.0
    for phase in phases:
        first = y
        for item in grouped[phase]:
            rows.append((y, item))
            y += 1
        phase_spans.append((phase, first, y - 1))
        y += 0.35
    last_y = rows[-1][0]
    top_y = -1.75
    bottom_y = last_y + 2.25

    if actual:
        width_ratios = [1.55, 4.25, 0.95, 0.85, 0.9, 5.15]
        columns = ["Phase", "Tâche", "Resp.", "Période\nréelle", "Statut"]
    else:
        width_ratios = [1.55, 4.25, 1.0, 5.15]
        columns = ["Phase", "Tâche", "Resp."]

    fig = plt.figure(figsize=(15, 10.61), facecolor="white")
    grid = fig.add_gridspec(1, len(width_ratios), width_ratios=width_ratios, left=0.025, right=0.985, top=0.88, bottom=0.29, wspace=0.025)
    label_axes = [fig.add_subplot(grid[0, i]) for i in range(len(width_ratios) - 1)]
    timeline = fig.add_subplot(grid[0, -1])

    for axis in [*label_axes, timeline]:
        axis.set_ylim(bottom_y, top_y)
        axis.set_yticks([])
        axis.tick_params(left=False, right=False, labelleft=False)
        for spine in axis.spines.values():
            spine.set_visible(False)

    for index, axis in enumerate(label_axes):
        axis.set_xlim(0, 1)
        axis.set_xticks([])
        axis.text(0.02, top_y + 0.28, columns[index], ha="left", va="center", fontsize=7.1, weight="bold", color="#174C3A", clip_on=False)

    timeline.set_xlim(0, 7)
    timeline.set_xticks([i + 0.5 for i in range(7)], [f"S{i}" for i in range(1, 8)])
    timeline.xaxis.tick_top()
    timeline.tick_params(axis="x", labelsize=8, length=0, pad=5)
    timeline.grid(False)
    timeline.set_axisbelow(True)

    for week in range(8):
        timeline.axvline(week, color="#CDD8D3", linewidth=0.6, linestyle="--", zorder=0)

    for phase, first, last in phase_spans:
        shade = "#F2F6F4"
        for axis in [*label_axes, timeline]:
            axis.axhspan(first - 0.46, last + 0.46, color=shade, zorder=-2)
            axis.axhline(last + 0.5, color="#B5C9C0", linewidth=0.7, zorder=0)
        phase_label = phase.replace(" – ", "\n").replace(" et ", " & ")
        label_axes[0].text(0.5, (first + last) / 2, phase_label, ha="center", va="center", fontsize=6.6, color="#174C3A", weight="bold", wrap=True)

    for position, item in rows:
        owner = str(item.get("Responsable", ""))
        color = get_owner_color(owner)
        label_axes[1].text(0.02, position, str(item.get("Tâche", "")), ha="left", va="center", fontsize=6.9, color="#172A23")
        label_axes[2].text(0.02, position, owner, ha="left", va="center", fontsize=5.9, color=color, weight="bold")
        if actual:
            period = format_period(item)
            period_color = "#56645E" if period != "À confirmer" else "#8A5A00"
            status = str(item.get("Statut") or "À confirmer")
            status_colors = {"Terminé": "#187451", "En cours": "#2878B5", "En retard": "#B13A32", "À faire": "#65717E", "À confirmer": "#8A5A00"}
            label_axes[3].text(0.02, position, period, ha="left", va="center", fontsize=5.8, color=period_color)
            label_axes[4].text(0.02, position, status, ha="left", va="center", fontsize=5.8, color=status_colors.get(status, "#56645E"), weight="bold")

        plan_start = float(item["Début prévu (S)"]) - 1
        plan_end = float(item["Fin prévue (S)"])
        timeline.barh(position - 0.12, plan_end - plan_start - 0.12, left=plan_start + 0.06, height=0.16, color=color, alpha=0.27, edgecolor=color, linewidth=0.4, zorder=2)

        if actual:
            real_start = item.get("Début réel (S)")
            real_end = item.get("Fin réelle (S)")
            if isinstance(real_start, (int, float)) and isinstance(real_end, (int, float)):
                real_left = float(real_start) - 1
                real_width = float(real_end) - real_left
                timeline.barh(position + 0.12, real_width, left=real_left, height=0.16, color=color, edgecolor=color, linewidth=0.4, zorder=3)

    rotation_x = 4
    timeline.axvline(rotation_x, color="#C66A00", linewidth=1.35, linestyle="-", zorder=4)
    timeline.text(rotation_x + 0.04, top_y + 0.79, "ROTATION FIN S4", ha="left", va="center", color="#A75300", fontsize=6.8, weight="bold", clip_on=False)
    for axis in label_axes:
        axis.axhline(last_y + 0.5, color="#B5C9C0", linewidth=0.7)

    title = "GANTT — PLANNING INITIAL" if not actual else "GANTT — PRÉVU / RÉALISÉ"
    subtitle = (
        "Planning initial sur 7 semaines — rôles et tâches selon le cadrage fourni."
        if not actual
        else "Les semaines réelles ne sont pas déductibles des preuves disponibles; elles restent « À confirmer »."
    )
    fig.suptitle(title, x=0.025, y=0.973, ha="left", fontsize=16, weight="bold", color="#174C3A")
    fig.text(0.025, 0.936, subtitle, ha="left", va="center", fontsize=8.5, color="#52635B")

    role_line_1 = "Rôles S1–S4 : Ikram — IA / Tests   •   Aya — Quant / Data   •   Imane — Développeuse Odoo   •   Zineb — Cheffe de projet"
    role_line_2 = "Rôles S5–S7 : Ikram — Cheffe de projet   •   Aya — Développeuse Odoo   •   Imane — IA / Tests   •   Zineb — Quant / Data"
    fig.text(0.025, 0.235, role_line_1, ha="left", va="center", fontsize=7.1, color="#273A32")
    fig.text(0.025, 0.208, role_line_2, ha="left", va="center", fontsize=7.1, color="#273A32")
    milestone_labels = "   •   ".join(
        f"S{int(item['Semaine prévue'])} {item['Jalon']}"
        for item in milestones
    )
    fig.text(0.025, 0.168, f"Jalons prévisionnels : {milestone_labels}", ha="left", va="center", fontsize=6.7, color="#273A32")

    owner_handles = [Patch(facecolor=color, label=name) for name, color in OWNER_COLORS.items()]
    owner_legend = fig.legend(handles=owner_handles, loc="lower left", bbox_to_anchor=(0.025, 0.075), ncol=5, frameon=False, fontsize=6.8, title="Couleur = responsable", title_fontsize=6.8)
    fig.add_artist(owner_legend)
    if actual:
        style_handles = [
            Patch(facecolor="#7A9C8C", alpha=0.27, edgecolor="#7A9C8C", label="Prévu"),
            Patch(facecolor="#187451", label="Réalisé (semaine connue)"),
        ]
        fig.legend(handles=style_handles, loc="lower left", bbox_to_anchor=(0.54, 0.075), ncol=2, frameon=False, fontsize=6.8)
        fig.text(0.025, 0.035, "Statut et preuves détaillés dans le classeur. Une barre réalisée vide signifie que la semaine effective n'est pas établie, pas que la tâche n'a pas été faite.", ha="left", va="center", fontsize=6.6, color="#52635B")
    else:
        fig.text(0.025, 0.035, "Barre claire = durée prévue. Les jalons du planning sont prévisionnels; leur réalisation reste à confirmer.", ha="left", va="center", fontsize=6.6, color="#52635B")

    fig.savefig(output, dpi=300, facecolor="white")
    plt.close(fig)
    with Image.open(output) as image:
        image.convert("RGB").save(output, format="PNG", dpi=(300, 300), optimize=True)


def main():
    DOCS.mkdir(exist_ok=True)
    ensure_workbook()
    tasks, milestones = load_data()
    render_gantt(tasks, milestones, actual=False, output=PLANNED_PNG)
    render_gantt(tasks, milestones, actual=True, output=ACTUAL_PNG)
    print(f"Source Excel: {WORKBOOK}")
    print(f"Planning initial: {PLANNED_PNG}")
    print(f"Prevu / realise: {ACTUAL_PNG}")
    print(f"Tâches: {len(tasks)}; jalons: {len(milestones)}")
    print("Periodes reelles sans semaine prouvee: A confirmer.")


if __name__ == "__main__":
    main()
