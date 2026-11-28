"""
© 2026 Coach Kamusona — Tous droits réservés.
Simulateur Quinté — prototype personnel.
Lancer en local :  streamlit run app.py
"""

import datetime as dt
from zoneinfo import ZoneInfo

import streamlit as st

import pmu_client as pmu
from demo import COURSE_DEMO, partants_demo
from scoring import POIDS_PAR_DEFAUT, calculer

st.set_page_config(page_title="Simulateur Quinté — Coach Kamusona", page_icon="🏇", layout="centered")


# ---------------------------------------------------------------- cache
# Les données sont gardées 10 min pour ne pas interroger le PMU à chaque clic.

@st.cache_data(ttl=600, show_spinner="Chargement du programme du jour…")
def charger_courses(jour: dt.date):
    return pmu.lister_courses(pmu.get_programme(jour))


@st.cache_data(ttl=300, show_spinner="Chargement des partants…")
def charger_partants(jour: dt.date, reunion: int, course: int):
    return pmu.get_partants(jour, reunion, course)


def libelle(c: dict) -> str:
    etoile = "⭐ QUINTÉ+ · " if c["quinte"] else ""
    fini = " (terminée)" if c["terminee"] else ""
    return f"{etoile}{c['heure']} · R{c['reunion']}C{c['course']} · {c['hippodrome']} · {c['nom']}{fini}"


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

st.title("🏇 Simulateur Quinté")
st.caption("par **Coach Kamusona**")

# ---------------------------------------------------------------- course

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

    quintes = [c for c in courses if c["quinte"]]
    seulement_quinte = st.toggle("Afficher uniquement le Quinté+", value=bool(quintes))
    choix = quintes if (seulement_quinte and quintes) else courses
    course = st.selectbox("Course", choix, format_func=libelle)

    try:
        partants = charger_partants(jour, course["reunion"], course["course"])
    except pmu.PMUError as err:
        st.error(f"Partants indisponibles : {err}")
        st.stop()

infos = [course["discipline"], f"{course['distance']} m" if course["distance"] else None,
         f"{course['partants']} partants" if course["partants"] else None]
st.caption(f"**{course['nom']}** — {course['hippodrome']} — " + " · ".join(i for i in infos if i))

# ---------------------------------------------------------------- simulation

if sum(poids.values()) == 0:
    st.warning("Mets au moins un critère au-dessus de 0 dans les réglages.")
    st.stop()

resultat = calculer(partants, poids)
if resultat.empty:
    st.warning("Pas de partants exploitables pour cette course.")
    st.stop()

top5 = resultat.head(5)
st.subheader("🎯 Chevaux prometteurs")
st.markdown("### " + " – ".join(str(n) for n in top5["num"]))

for _, ch in top5.iterrows():
    with st.container(border=True):
        col1, col2 = st.columns([3, 1])
        col1.markdown(f"**{ch['rang']}. N°{ch['num']} — {ch['nom']}**  \n"
                      f"{ch['jockey']} · entr. {ch['entraineur']}  \n"
                      f"Musique : `{ch['musique'] or '—'}` · Cote : {ch['cote'] or '—'}")
        col2.metric("Score", f"{ch['score']:.0f}/100")
        st.caption(ch["pourquoi"])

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
st.markdown("<div style='text-align:center;opacity:0.7'>© 2026 <b>Coach Kamusona</b> — Tous droits réservés</div>", unsafe_allow_html=True)
