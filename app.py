"""
© 2026 Coach Kamusona — Tous droits réservés.
Simulateur Quinté — prototype personnel (version 2 : tickets + couleurs).
Lancer en local :  streamlit run app.py
"""

import datetime as dt
import html
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

import pmu_client as pmu
from demo import COURSE_DEMO, partants_demo
from scoring import POIDS_PAR_DEFAUT, calculer

st.set_page_config(page_title="Simulateur Quinté — Coach Kamusona", page_icon="🏇", layout="centered")

# ---------------------------------------------------------------- couleurs
BLEU, ROUGE, VERT = "#1565C0", "#D62828", "#0E8A4F"
BLEU_FONCE = "#0B3D91"

# Couleur de la pastille de chaque numéro (tourne en boucle)
COULEURS_NUMEROS = [ROUGE, BLEU, VERT, "#F4A100", "#6A1B9A", "#00838F", "#C2185B", "#37474F"]

# Les tickets : (clé PMU, nom, nb de chevaux, ordre compte ?, couleur, explication)
TICKETS = [
    ("QUINTE", "Quinté+", 5, True, ROUGE, "5 chevaux · ordre ou désordre"),
    ("QUARTE", "Quarté+", 4, True, BLEU, "4 chevaux · ordre ou désordre"),
    ("TIERCE", "Tiercé", 3, True, VERT, "3 chevaux · ordre ou désordre"),
    ("TRIO", "Trio", 3, False, "#6A1B9A", "3 premiers · peu importe l'ordre"),
    ("SUPER_QUATRE", "Super 4", 4, True, "#00838F", "4 premiers dans l'ordre"),
    ("DEUX_SUR_QUATRE", "2 sur 4", 2, False, "#F57C00", "2 chevaux dans les 4 premiers"),
    ("COUPLE", "Couplé", 2, False, "#F4A100", "2 premiers · gagnant ou placé"),
    ("SIMPLE", "Simple", 1, False, "#37474F", "1 cheval · gagnant ou placé"),
]

CSS = f"""
<style>
.ck-hero {{background: linear-gradient(135deg, {BLEU_FONCE} 0%, {BLEU} 50%, {VERT} 100%);
  border-radius: 18px; padding: 18px 20px; color: #fff; margin-bottom: 14px;
  border-bottom: 6px solid {ROUGE}; box-shadow: 0 4px 14px rgba(11,61,145,.25);}}
.ck-hero .t {{font-size: 1.75rem; font-weight: 800; line-height: 1.1;}}
.ck-hero .s {{opacity: .9; margin-top: 4px; font-size: .95rem;}}
.ck-card {{background: #fff; color: #1b1b1b; border-radius: 16px; padding: 14px;
  border: 1px solid #e3e8f0; box-shadow: 0 2px 8px rgba(0,0,0,.06); margin: 6px 0 12px;}}
.ck-course {{display: flex; gap: 14px; align-items: center;}}
.ck-badge {{background: {ROUGE}; color: #fff; border-radius: 12px; padding: 8px 10px;
  font-weight: 800; text-align: center; line-height: 1.05; min-width: 60px; font-size: 1.1rem;}}
.ck-badge small {{display: block; font-size: .75rem; font-weight: 600; opacity: .9;}}
.ck-cname {{font-weight: 800; font-size: 1.1rem;}}
.ck-chip {{display: inline-block; background: #EAF1FB; color: {BLEU_FONCE}; border-radius: 999px;
  padding: 3px 10px; margin: 5px 5px 0 0; font-size: .8rem; font-weight: 600;}}
.ck-chip.v {{background: #E6F4EC; color: {VERT};}}
.ck-chip.r {{background: #FDECEC; color: {ROUGE};}}
.ck-h2 {{font-weight: 800; font-size: 1.25rem; margin: 18px 0 8px; color: inherit;}}
.ck-tickets {{display: grid; grid-template-columns: repeat(auto-fill, minmax(155px, 1fr)); gap: 10px;}}
.ck-ticket {{border-radius: 14px; padding: 10px 12px; color: #fff; box-shadow: 0 2px 6px rgba(0,0,0,.12);}}
.ck-ticket .n {{font-weight: 800; font-size: 1.1rem;}}
.ck-ticket .e {{font-size: .72rem; opacity: .92;}}
.ck-num {{display: inline-flex; width: 30px; height: 30px; border-radius: 50%; background: #fff;
  color: #111; font-weight: 800; align-items: center; justify-content: center;
  margin: 7px 4px 0 0; font-size: .9rem;}}
.ck-horse {{display: flex; gap: 12px; align-items: flex-start;}}
.ck-hnum {{min-width: 44px; height: 44px; border-radius: 12px; color: #fff; font-weight: 800;
  display: flex; align-items: center; justify-content: center; font-size: 1.2rem;}}
.ck-hbody {{flex: 1; min-width: 0;}}
.ck-sub {{font-size: .82rem; color: #555;}}
.ck-bar {{background: #EDF0F5; border-radius: 999px; height: 8px; margin: 7px 0 4px; overflow: hidden;}}
.ck-bar span {{display: block; height: 100%; border-radius: 999px;
  background: linear-gradient(90deg, {VERT}, {BLEU});}}
.ck-why {{font-size: .78rem; color: {BLEU_FONCE};}}
.ck-score {{font-weight: 800; font-size: 1.3rem; color: {ROUGE}; min-width: 44px; text-align: right;}}
.ck-score small {{display: block; font-size: .65rem; color: #888; font-weight: 600;}}
.ck-foot {{text-align: center; opacity: .75; font-size: .85rem; margin-top: 6px;}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def esc(x) -> str:
    return html.escape(str(x if x is not None else ""))


def couleur_num(num) -> str:
    try:
        return COULEURS_NUMEROS[(int(num) - 1) % len(COULEURS_NUMEROS)]
    except (TypeError, ValueError):
        return "#37474F"


# ---------------------------------------------------------------- cache
# Les données sont gardées quelques minutes pour ne pas interroger le PMU à chaque clic.

@st.cache_data(ttl=600, show_spinner="Chargement du programme du jour…")
def charger_courses(jour: dt.date):
    return pmu.lister_courses(pmu.get_programme(jour))


@st.cache_data(ttl=300, show_spinner="Chargement des partants…")
def charger_partants(jour: dt.date, reunion: int, course: int):
    return pmu.get_partants(jour, reunion, course)


def libelle(c: dict) -> str:
    etoile = "⭐ QUINTÉ+ · " if c["quinte"] else ""
    fini = " ✓" if c["terminee"] else ""
    return (f"{etoile}{c['heure']} · {c['drapeau']} R{c['reunion']}C{c['course']} · "
            f"{c['hippodrome']} · {c['nom']}{fini}")


# ---------------------------------------------------------------- réglages

aujourdhui = dt.datetime.now(ZoneInfo("Europe/Paris")).date()

with st.sidebar:
    st.header("⚙️ Réglages")
    jour = st.date_input("Date", value=aujourdhui, format="DD/MM/YYYY")
    mode_demo = st.toggle("Mode démo (course fictive)", value=False)
    st.subheader("Importance des critères")
    poids = {
        "forme": st.slider("Forme récente", 0, 100, POIDS_PAR_DEFAUT["forme"]),
        "reussite": st.slider("Régularité (carrière)", 0, 100, POIDS_PAR_DEFAUT["reussite"]),
        "gains": st.slider("Gains moyens", 0, 100, POIDS_PAR_DEFAUT["gains"]),
        "cote": st.slider("Cote (avis des parieurs)", 0, 100, POIDS_PAR_DEFAUT["cote"]),
    }
    if st.button("🔄 Actualiser les données"):
        st.cache_data.clear()
        st.rerun()

st.markdown(
    '<div class="ck-hero"><div class="t">🏇 Simulateur Quinté</div>'
    '<div class="s">par <b>Coach Kamusona</b> · les chevaux prometteurs du jour</div></div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- choix de la course

if mode_demo:
    course = COURSE_DEMO
    partants = partants_demo()
    st.info("Mode démo : course et chevaux inventés, pour tester l'appli.")
else:
    try:
        courses = charger_courses(jour)
    except pmu.PMUError as err:
        st.error(f"{err}\n\nRéessaie plus tard, ou active le **mode démo** dans les réglages (≡ en haut à gauche).")
        st.stop()
    if not courses:
        st.warning("Aucune course trouvée pour cette date.")
        st.stop()

    nb_fr = sum(c["france"] for c in courses)
    nb_etr = len(courses) - nb_fr
    filtres = {
        "⭐ Quinté+": [c for c in courses if c["quinte"]],
        f"🇫🇷 France ({nb_fr})": [c for c in courses if c["france"]],
        f"🌍 Étranger ({nb_etr})": [c for c in courses if not c["france"]],
        f"📋 Toutes ({len(courses)})": courses,
    }
    choix_filtre = st.radio("Courses", list(filtres), horizontal=True, label_visibility="collapsed")
    liste = filtres[choix_filtre] or courses
    if not filtres[choix_filtre]:
        st.caption("Aucune course dans cette catégorie : toutes les courses sont affichées.")
    course = st.selectbox("Course", liste, format_func=libelle)

    with st.expander(f"📅 Programme du jour — {len(courses)} courses"):
        prog = pd.DataFrame([{
            "Heure": c["heure"],
            "Course": f"R{c['reunion']}C{c['course']}",
            "Pays": c["drapeau"],
            "Hippodrome": c["hippodrome"],
            "Nom": c["nom"],
            "Type": c["discipline"],
            "Dist.": c["distance"],
            "Part.": c["partants"],
            "Quinté+": "⭐" if c["quinte"] else "",
        } for c in courses])
        st.dataframe(prog, hide_index=True, use_container_width=True)

    try:
        partants = charger_partants(jour, course["reunion"], course["course"])
    except pmu.PMUError as err:
        st.error(f"Partants indisponibles : {err}")
        st.stop()

# ---------------------------------------------------------------- fiche de la course

chips = []
if course.get("discipline"):
    chips.append(f'<span class="ck-chip v">{esc(course["discipline"])}</span>')
if course.get("distance"):
    chips.append(f'<span class="ck-chip">{esc(course["distance"])} m</span>')
if course.get("partants"):
    chips.append(f'<span class="ck-chip">{esc(course["partants"])} partants</span>')
if course.get("prix"):
    chips.append(f'<span class="ck-chip r">{int(course["prix"]):,} €</span>'.replace(",", " "))
if course.get("terrain"):
    chips.append(f'<span class="ck-chip">Terrain : {esc(course["terrain"])}</span>')
if course.get("corde"):
    chips.append(f'<span class="ck-chip">{esc(course["corde"])}</span>')
if course.get("quinte"):
    chips.append('<span class="ck-chip r">⭐ Quinté+</span>')

st.markdown(
    f'<div class="ck-card ck-course">'
    f'<div class="ck-badge">R{esc(course["reunion"])}<br>C{esc(course["course"])}'
    f'<small>{esc(course["heure"])}</small></div>'
    f'<div><div class="ck-cname">{esc(course["nom"])}</div>'
    f'<div class="ck-sub">{esc(course.get("drapeau", ""))} {esc(course["hippodrome"])}'
    f'{" · " + esc(course["pays_nom"]) if course.get("pays_nom") and not course.get("france") else ""}</div>'
    f'{"".join(chips)}</div></div>',
    unsafe_allow_html=True,
)

if not course.get("france", True):
    st.caption("🌍 Course étrangère : les chevaux ont souvent moins d'historique, le score est moins fiable.")

# ---------------------------------------------------------------- simulation

if sum(poids.values()) == 0:
    st.warning("Mets au moins un critère au-dessus de 0 dans les réglages.")
    st.stop()

resultat = calculer(partants, poids)
if resultat.empty:
    st.warning("Pas de partants exploitables pour cette course.")
    st.stop()

classement = [int(n) for n in resultat["num"] if pd.notna(n)]

# ---------------------------------------------------------------- tickets

paris_dispo = set(course.get("paris") or [])
tickets = [t for t in TICKETS if not paris_dispo or t[0] in paris_dispo]
tickets = [t for t in tickets if len(classement) >= t[2]]

st.markdown('<div class="ck-h2">🎟️ Tickets suggérés</div>', unsafe_allow_html=True)
cartes = []
for _cle, nom, nb, _ordre, coul, expl in tickets:
    nums = "".join(f'<span class="ck-num">{n}</span>' for n in classement[:nb])
    cartes.append(f'<div class="ck-ticket" style="background:{coul}">'
                  f'<div class="n">{nom}</div><div class="e">{expl}</div>{nums}</div>')
st.markdown(f'<div class="ck-tickets">{"".join(cartes)}</div>', unsafe_allow_html=True)
st.caption("Les numéros sont rangés du plus prometteur au moins prometteur.")

# ---------------------------------------------------------------- chevaux prometteurs

st.markdown('<div class="ck-h2">🎯 Chevaux prometteurs</div>', unsafe_allow_html=True)

for _, ch in resultat.head(5).iterrows():
    score = float(ch["score"])
    st.markdown(
        f'<div class="ck-card ck-horse">'
        f'<div class="ck-hnum" style="background:{couleur_num(ch["num"])}">{esc(ch["num"])}</div>'
        f'<div class="ck-hbody"><b>{esc(ch["rang"])}. {esc(ch["nom"])}</b>'
        f'<div class="ck-sub">{esc(ch["jockey"])} · entr. {esc(ch["entraineur"])}</div>'
        f'<div class="ck-sub">Musique : {esc(ch["musique"] or "—")} · Cote : {esc(ch["cote"] or "—")}</div>'
        f'<div class="ck-bar"><span style="width:{max(0, min(score, 100)):.0f}%"></span></div>'
        f'<div class="ck-why">{esc(ch["pourquoi"])}</div></div>'
        f'<div class="ck-score">{score:.0f}<small>/100</small></div></div>',
        unsafe_allow_html=True,
    )

with st.expander("📋 Tous les partants"):
    st.dataframe(
        resultat[["rang", "num", "nom", "score", "n_forme", "n_reussite",
                  "n_gains", "n_cote", "cote", "musique", "jockey", "entraineur"]],
        hide_index=True,
        use_container_width=True,
        column_config={
            "rang": "#", "num": "N°", "nom": "Cheval",
            "score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.0f"),
            "n_forme": "Forme", "n_reussite": "Régularité",
            "n_gains": "Gains", "n_cote": "Cote (note)", "cote": "Cote",
            "musique": "Musique", "jockey": "Jockey/Driver", "entraineur": "Entraîneur",
        },
    )

with st.expander("ℹ️ Comment le score est calculé"):
    st.markdown(
        "- **Forme** : les 5 dernières places (la *musique*), la plus récente compte le plus.\n"
        "- **Régularité** : % de victoires et de places sur la carrière (lissé pour les jeunes chevaux).\n"
        "- **Gains** : gains moyens par course, comparés aux autres partants.\n"
        "- **Cote** : plus la cote est basse, plus les parieurs y croient.\n\n"
        "Les chevaux sans information reçoivent une note neutre (40). "
        "Règle l'importance de chaque critère dans les réglages."
    )

st.divider()
st.caption("Prototype personnel, sans garantie : aucun calcul ne prédit une course. "
           "Jouer comporte des risques — Joueurs Info Service : 09 74 75 13 13.")
st.markdown('<div class="ck-foot">© 2026 <b>Coach Kamusona</b> — Tous droits réservés</div>',
            unsafe_allow_html=True)
