"""
© 2026 Coach Kamusona — Tous droits réservés.
Simulateur Quinté — prototype personnel (version 3 : tickets, couleurs, "Ma course").
Lancer en local :  streamlit run app.py
"""

import datetime as dt
import html
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import pmu_client as pmu
from demo import COURSE_DEMO, partants_demo
from scoring import POIDS_PAR_DEFAUT, calculer

st.set_page_config(page_title="Simulateur Quinté — Coach Kamusona", page_icon="🏇", layout="centered")

# ---------------------------------------------------------------- couleurs
BLEU, ROUGE, VERT = "#1565C0", "#D62828", "#0E8A4F"
BLEU_FONCE = "#0B3D91"

# Couleur de la pastille de chaque numéro (tourne en boucle)
COULEURS_NUMEROS = [ROUGE, BLEU, VERT, "#F4A100", "#6A1B9A", "#00838F", "#C2185B", "#37474F"]

# Les tickets : (clé PMU, nom, nb de chevaux affichés, couleur, règle du pari)
TICKETS = [
    ("QUINTE", "Quinté+", 5, ROUGE, "Les 5 premiers · ordre ou désordre"),
    ("QUARTE", "Quarté+", 4, "#2F6DB5", "Les 4 premiers · ordre, désordre ou bonus"),
    ("TIERCE", "Tiercé", 3, "#3E8E4F", "Les 3 premiers · ordre ou désordre"),
    ("TRIO", "Trio", 3, "#D98E1F", "Les 3 premiers · peu importe l'ordre"),
    ("SUPER_QUATRE", "Super 4", 4, "#1F4D2B", "Les 4 premiers dans l'ordre exact"),
    ("DEUX_SUR_QUATRE", "2 sur 4", 2, "#5B2C83", "2 chevaux parmi les 4 premiers"),
    ("MULTI", "Multi en 5", 5, "#D12E7D", "Les 4 premiers parmi tes 5 chevaux"),
    ("COUPLE", "Couplé", 2, "#E06A1F", "Les 2 premiers (gagnant) ou 2 des 3 (placé)"),
    ("SIMPLE", "Simple", 1, "#1B3350", "1 cheval · gagnant ou placé"),
]

DEFAUT_COURSE = {
    "reunion": "?", "course": "?", "hippodrome": "", "pays": "", "pays_nom": "",
    "drapeau": "🌍", "france": True, "nom": "", "discipline": "", "distance": None,
    "partants": None, "prix": None, "terrain": "", "corde": "", "heure": "?",
    "paris": [], "quinte": False, "terminee": False,
}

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
.ck-h2 {{font-weight: 800; font-size: 1.25rem; margin: 18px 0 8px;}}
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
/* Téléphones et petits écrans */
@media (max-width: 640px) {{
  .ck-hero {{padding: 14px 16px;}}
  .ck-hero .t {{font-size: 1.4rem;}}
  .ck-tickets {{grid-template-columns: repeat(2, 1fr); gap: 8px;}}
  .ck-ticket {{padding: 9px 10px;}}
  .ck-num {{width: 26px; height: 26px; font-size: .8rem; margin-right: 3px;}}
  .ck-badge {{min-width: 52px; font-size: 1rem;}}
  .ck-hnum {{min-width: 38px; height: 38px; font-size: 1.05rem;}}
}}
/* Grands écrans (PC) */
@media (min-width: 1100px) {{
  .ck-tickets {{grid-template-columns: repeat(3, 1fr);}}
}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def esc(x) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return ""
    return html.escape(str(x))


def couleur_num(num) -> str:
    try:
        return COULEURS_NUMEROS[(int(num) - 1) % len(COULEURS_NUMEROS)]
    except (TypeError, ValueError):
        return "#37474F"


def norm_course(c: dict) -> dict:
    """Complète une course avec des valeurs par défaut (évite les erreurs KeyError)."""
    return {**DEFAUT_COURSE, **(c or {})}


# ---------------------------------------------------------------- cache
# Les données sont gardées quelques minutes pour ne pas interroger le PMU à chaque clic.

@st.cache_data(ttl=600, show_spinner="Chargement du programme du jour…")
def charger_courses_v3(jour: dt.date):
    return [norm_course(c) for c in pmu.lister_courses(pmu.get_programme(jour))]


@st.cache_data(ttl=300, show_spinner="Chargement des partants…")
def charger_partants(jour: dt.date, reunion: int, course: int):
    return pmu.get_partants(jour, reunion, course)


PARIS_TZ = ZoneInfo("Europe/Paris")

ALERTE_HTML = """
<style>body{margin:0}
.w{font-family:system-ui,sans-serif;background:linear-gradient(135deg,__COUL1__,__COUL2__);color:#fff;
 border-radius:14px;padding:10px 14px;display:flex;align-items:center;gap:10px;box-sizing:border-box}
.w .i{flex:1;min-width:0}
.w .t{font-weight:800;font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.w .s{font-size:12px;opacity:.9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#cd{font-size:22px;font-weight:800;margin-top:2px;white-space:nowrap}
#b{background:#fff;color:__COUL1__;border:0;border-radius:999px;padding:9px 12px;font-weight:800;
 font-size:13px;cursor:pointer;white-space:nowrap}
@media (max-width:420px){#cd{font-size:19px}#b{padding:8px 10px;font-size:12px}}
</style>
<div class="w">
  <div class="i">
    <div class="t">__TITRE__</div>
    <div class="s">__SOUS__</div>
    <div id="cd">--</div>
  </div>
  <button id="b">🔔 Alerte</button>
</div>
<script>
const T = Date.parse("__ISO__"), AVANT = __AVANT__ * 60000;
const b = document.getElementById("b"), cd = document.getElementById("cd");
let ctx = null, arme = false, f1 = false, f2 = false;
function bip(n) {
  try {
    if (ctx) {
      const t = ctx.currentTime;
      for (let i = 0; i < n; i++) {
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.type = "sine"; o.frequency.value = i % 2 ? 660 : 880;
        o.connect(g); g.connect(ctx.destination);
        const d = t + i * 0.35;
        g.gain.setValueAtTime(0.0001, d);
        g.gain.exponentialRampToValueAtTime(0.5, d + 0.02);
        g.gain.exponentialRampToValueAtTime(0.0001, d + 0.3);
        o.start(d); o.stop(d + 0.32);
      }
    }
  } catch (e) {}
  try { if (navigator.vibrate) navigator.vibrate([300, 150, 300, 150, 300]); } catch (e) {}
}
b.onclick = () => {
  try { ctx = ctx || new (window.AudioContext || window.webkitAudioContext)(); ctx.resume(); } catch (e) {}
  arme = !arme;
  b.textContent = arme ? "✅ Activée" : "🔔 Alerte";
  if (arme) bip(2);
};
function tick() {
  const r = T - Date.now();
  if (r <= 0) {
    cd.textContent = r > -600000 ? "🏁 C'est parti !" : "Course passée";
    if (arme && !f2 && r > -60000) { f2 = true; bip(6); }
    return;
  }
  const h = Math.floor(r / 3600000), m = Math.floor(r % 3600000 / 60000), s = Math.floor(r % 60000 / 1000);
  cd.textContent = "⏱ " + (h ? h + "h " : "") + String(m).padStart(2, "0") + "min " + String(s).padStart(2, "0") + "s";
  if (arme && !f1 && AVANT > 0 && r <= AVANT) { f1 = true; bip(4); }
}
tick(); setInterval(tick, 1000);
</script>
"""


def alerte_course(course: dict, jour: dt.date, minutes_avant: int, quinte: bool = False):
    """Compte à rebours + alerte sonore (bip + vibration) avant le départ."""
    try:
        h, m = (int(x) for x in str(course["heure"]).split(":"))
    except (ValueError, TypeError):
        return
    depart = dt.datetime.combine(jour, dt.time(h, m), tzinfo=PARIS_TZ)
    if depart < dt.datetime.now(PARIS_TZ) - dt.timedelta(minutes=10):
        return  # course déjà passée : pas d'alerte
    titre = ("⭐ Quinté+ du jour" if quinte else "🏇 Course choisie") + f" · {course['heure']}"
    sous = f"R{course['reunion']}C{course['course']} · {course['hippodrome']} · {course['nom']}"
    coul1, coul2 = (ROUGE, "#8E1B1B") if quinte else (BLEU, VERT)
    code = (ALERTE_HTML.replace("__COUL1__", coul1).replace("__COUL2__", coul2)
            .replace("__TITRE__", esc(titre)).replace("__SOUS__", esc(sous))
            .replace("__ISO__", depart.isoformat()).replace("__AVANT__", str(int(minutes_avant))))
    components.html(code, height=100)


def libelle(c: dict) -> str:
    etoile = "⭐ QUINTÉ+ · " if c["quinte"] else ""
    fini = " ✓" if c["terminee"] else ""
    return (f"{etoile}{c['heure']} · {c['drapeau']} R{c['reunion']}C{c['course']} · "
            f"{c['hippodrome']} · {c['nom']}{fini}")


# ---------------------------------------------------------------- affichage commun

def fiche_course(course: dict):
    chips = []
    if course.get("discipline"):
        chips.append(f'<span class="ck-chip v">{esc(course["discipline"])}</span>')
    if course.get("distance"):
        chips.append(f'<span class="ck-chip">{esc(course["distance"])} m</span>')
    if course.get("partants"):
        chips.append(f'<span class="ck-chip">{esc(course["partants"])} partants</span>')
    try:
        if course.get("prix"):
            chips.append(f'<span class="ck-chip r">{int(course["prix"]):,} €</span>'.replace(",", " "))
    except (TypeError, ValueError):
        pass
    if course.get("terrain"):
        chips.append(f'<span class="ck-chip">Terrain : {esc(course["terrain"])}</span>')
    if course.get("corde"):
        chips.append(f'<span class="ck-chip">{esc(course["corde"])}</span>')
    if course.get("quinte"):
        chips.append('<span class="ck-chip r">⭐ Quinté+</span>')
    pays = (" · " + esc(course["pays_nom"])) if course.get("pays_nom") and not course.get("france") else ""
    st.markdown(
        f'<div class="ck-card ck-course">'
        f'<div class="ck-badge">R{esc(course["reunion"])}<br>C{esc(course["course"])}'
        f'<small>{esc(course["heure"])}</small></div>'
        f'<div><div class="ck-cname">{esc(course["nom"]) or "Course"}</div>'
        f'<div class="ck-sub">{esc(course.get("drapeau", ""))} {esc(course["hippodrome"])}{pays}</div>'
        f'{"".join(chips)}</div></div>',
        unsafe_allow_html=True,
    )


def afficher_analyse(course: dict, partants: list[dict], poids: dict):
    """Calcule les scores et affiche tickets + chevaux prometteurs."""
    if sum(poids.values()) == 0:
        st.warning("Mets au moins un critère au-dessus de 0 dans les réglages.")
        return
    resultat = calculer(partants, poids, discipline=course.get("discipline"))
    if resultat.empty:
        st.warning("Pas de partants exploitables pour cette course.")
        return

    classement = [int(n) for n in pd.to_numeric(resultat["num"], errors="coerce").dropna()]

    # ----- tickets
    paris_dispo = set(course.get("paris") or [])
    tickets = [t for t in TICKETS if not paris_dispo or t[0] in paris_dispo]
    tickets = [t for t in tickets if len(classement) >= t[2]]
    if tickets:
        st.markdown('<div class="ck-h2">🎟️ Tickets suggérés</div>', unsafe_allow_html=True)
        cartes = []
        for _cle, nom, nb, coul, regle in tickets:
            nums = "".join(f'<span class="ck-num">{n}</span>' for n in classement[:nb])
            cartes.append(f'<div class="ck-ticket" style="background:{coul}">'
                          f'<div class="n">{nom}</div><div class="e">{regle}</div>{nums}</div>')
        st.markdown(f'<div class="ck-tickets">{"".join(cartes)}</div>', unsafe_allow_html=True)
        st.caption("Les numéros sont rangés du plus prometteur au moins prometteur.")

    # ----- chevaux prometteurs
    st.markdown('<div class="ck-h2">🎯 Chevaux prometteurs</div>', unsafe_allow_html=True)
    for _, ch in resultat.head(5).iterrows():
        score = float(ch["score"])
        st.markdown(
            f'<div class="ck-card ck-horse">'
            f'<div class="ck-hnum" style="background:{couleur_num(ch["num"])}">{esc(ch["num"])}</div>'
            f'<div class="ck-hbody"><b>{esc(ch["rang"])}. {esc(ch["nom"])}</b>'
            f'<div class="ck-sub">{esc(ch["jockey"]) or "—"} · entr. {esc(ch["entraineur"]) or "—"}</div>'
            f'<div class="ck-sub">Musique : {esc(ch["musique"]) or "—"} · Cote : {esc(ch["cote"]) or "—"}</div>'
            f'<div class="ck-bar"><span style="width:{max(0, min(score, 100)):.0f}%"></span></div>'
            f'<div class="ck-why">{esc(ch["pourquoi"])}</div></div>'
            f'<div class="ck-score">{score:.0f}<small>/100</small></div></div>',
            unsafe_allow_html=True,
        )

    with st.expander("📋 Tous les partants"):
        st.dataframe(
            resultat[["rang", "num", "nom", "score", "n_forme", "n_reussite", "n_aptitude",
                      "n_gains", "n_cote", "cote", "musique", "jockey", "entraineur"]],
            hide_index=True,
            use_container_width=True,
            column_config={
                "rang": "#", "num": "N°", "nom": "Cheval",
                "score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.0f"),
                "n_forme": "Forme", "n_reussite": "Régularité", "n_aptitude": "Aptitude",
                "n_gains": "Gains", "n_cote": "Cote (note)", "cote": "Cote",
                "musique": "Musique", "jockey": "Jockey/Driver", "entraineur": "Entraîneur",
            },
        )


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
        "aptitude": st.slider("Aptitude à la discipline", 0, 100, POIDS_PAR_DEFAUT["aptitude"]),
        "gains": st.slider("Gains moyens", 0, 100, POIDS_PAR_DEFAUT["gains"]),
        "cote": st.slider("Cote (avis des parieurs)", 0, 100, POIDS_PAR_DEFAUT["cote"]),
    }
    st.subheader("🔔 Alerte sonore")
    minutes_avant = st.select_slider("Prévenir avant le départ", options=[0, 5, 10, 15, 30],
                                     value=10, format_func=lambda m: f"{m} min" if m else "au départ")
    st.caption("Touche le bouton « 🔔 Alerte » du compte à rebours. "
               "L'appli doit rester ouverte à l'écran.")
    if st.button("🔄 Actualiser les données"):
        st.cache_data.clear()
        st.rerun()

st.markdown(
    '<div class="ck-hero"><div class="t">🏇 Simulateur Quinté</div>'
    '<div class="s">par <b>Coach Kamusona</b> · les chevaux prometteurs du jour</div></div>',
    unsafe_allow_html=True,
)

onglet_jour, onglet_perso = st.tabs(["🏇 Courses du jour", "✍️ Ma course"])

# ================================================================ onglet 1 : courses du jour

def onglet_courses_du_jour():
    if mode_demo:
        st.info("Mode démo : course et chevaux inventés, pour tester l'appli.")
        course = norm_course(COURSE_DEMO)
        fiche_course(course)
        afficher_analyse(course, partants_demo(), poids)
        return

    try:
        courses = charger_courses_v3(jour)
    except pmu.PMUError as err:
        st.error(f"{err}\n\nRéessaie plus tard, active le **mode démo** dans les réglages, "
                 "ou utilise l'onglet **✍️ Ma course**.")
        return
    if not courses:
        st.warning("Aucune course trouvée pour cette date.")
        return

    nb_fr = sum(1 for c in courses if c["france"])
    nb_etr = len(courses) - nb_fr
    filtres = {
        "⭐ Quinté+": [c for c in courses if c["quinte"]],
        f"🇫🇷 France ({nb_fr})": [c for c in courses if c["france"]],
        f"🌍 Étranger ({nb_etr})": [c for c in courses if not c["france"]],
        f"📋 Toutes ({len(courses)})": courses,
    }
    quinte_du_jour = next((c for c in courses if c["quinte"]), None)
    if quinte_du_jour and jour == aujourdhui:
        alerte_course(quinte_du_jour, jour, minutes_avant, quinte=True)

    choix = st.radio("Courses", list(filtres), horizontal=True, label_visibility="collapsed")
    liste = filtres[choix]
    if not liste:
        st.caption("Aucune course dans cette catégorie : toutes les courses sont affichées.")
        liste = courses
    course = st.selectbox("Course", liste, format_func=libelle)

    with st.expander(f"📅 Programme du jour — {len(courses)} courses"):
        prog = pd.DataFrame([{
            "Heure": c["heure"], "Course": f"R{c['reunion']}C{c['course']}", "Pays": c["drapeau"],
            "Hippodrome": c["hippodrome"], "Nom": c["nom"], "Type": c["discipline"],
            "Dist.": c["distance"], "Part.": c["partants"], "Quinté+": "⭐" if c["quinte"] else "",
        } for c in courses])
        st.dataframe(prog, hide_index=True, use_container_width=True)

    fiche_course(course)
    meme_que_quinte = bool(quinte_du_jour) and (
        (course["reunion"], course["course"]) == (quinte_du_jour["reunion"], quinte_du_jour["course"]))
    if jour == aujourdhui and not meme_que_quinte:
        alerte_course(course, jour, minutes_avant)
    if not course["france"]:
        st.caption("🌍 Course étrangère : les chevaux ont souvent moins d'historique, le score est moins fiable.")

    try:
        partants = charger_partants(jour, course["reunion"], course["course"])
    except pmu.PMUError as err:
        st.error(f"Partants indisponibles : {err}")
        return
    afficher_analyse(course, partants, poids)


with onglet_jour:
    onglet_courses_du_jour()

# ================================================================ onglet 2 : ma course

COLS_SAISIE = {
    "N°": "num", "Cheval": "nom", "Jockey": "jockey", "Entraîneur": "entraineur",
    "Musique": "musique", "Courses": "courses", "Victoires": "victoires",
    "Places": "places", "Gains (€)": "gains_carriere", "Cote": "cote", "Mon avis (0-10)": "avis",
}


def tableau_vide(nb: int = 8) -> pd.DataFrame:
    return pd.DataFrame({
        "N°": list(range(1, nb + 1)), "Cheval": [""] * nb, "Jockey": [""] * nb,
        "Entraîneur": [""] * nb, "Musique": [""] * nb,
        "Courses": [None] * nb, "Victoires": [None] * nb, "Places": [None] * nb,
        "Gains (€)": [None] * nb, "Cote": [None] * nb, "Mon avis (0-10)": [None] * nb,
    })


def onglet_ma_course():
    st.markdown("Saisis une course qui n'est pas dans la liste, ou tes propres infos. "
                "Seules les lignes avec un **nom de cheval** sont prises en compte.")
    c1, c2 = st.columns(2)
    nom = c1.text_input("Nom de la course", value="Ma course")
    hippo = c2.text_input("Hippodrome", value="")
    c3, c4, c5 = st.columns(3)
    discipline = c3.selectbox("Discipline", ["Attelé", "Monté", "Plat", "Haies", "Steeple", "Cross"])
    distance = c4.number_input("Distance (m)", min_value=0, max_value=8000, value=0, step=100)
    terrain = c5.selectbox("Terrain", ["", "Bon", "Bon souple", "Souple", "Collant",
                                       "Lourd", "Très lourd", "Sec", "Cendrée", "PSF"])

    if "saisie_perso" not in st.session_state:
        st.session_state["saisie_perso"] = tableau_vide()
    if st.button("🧹 Vider le tableau"):
        st.session_state["saisie_perso"] = tableau_vide()

    saisie = st.data_editor(
        st.session_state["saisie_perso"],
        num_rows="dynamic",
        hide_index=True,
        use_container_width=True,
        key="editeur_perso",
        column_config={
            "N°": st.column_config.NumberColumn(min_value=1, max_value=30, step=1),
            "Musique": st.column_config.TextColumn(help="Ex. 1a3a0aDa2a : places récentes + lettre de discipline"),
            "Courses": st.column_config.NumberColumn(min_value=0, step=1),
            "Victoires": st.column_config.NumberColumn(min_value=0, step=1),
            "Places": st.column_config.NumberColumn(min_value=0, step=1, help="Nombre de fois dans les 3 premiers"),
            "Gains (€)": st.column_config.NumberColumn(min_value=0, step=100),
            "Cote": st.column_config.NumberColumn(min_value=1.0, step=0.1, format="%.1f"),
            "Mon avis (0-10)": st.column_config.NumberColumn(
                min_value=0, max_value=10, step=1,
                help="Ton avis perso (entraîneur, terrain, rumeur…). 5 = neutre, 10 = +10 points"),
        },
    )
    with st.expander("ℹ️ Comment remplir"):
        st.markdown(
            "- **Musique** : les dernières places, la plus récente à gauche. Le chiffre = la place "
            "(0 = au-delà de 10e), la lettre = la discipline (**a** attelé, **m** monté, **p** plat, "
            "**h** haies, **s** steeple, **c** cross). D = disqualifié, A = arrêté, T = tombé.\n"
            "- **Courses / Victoires / Places / Gains** : la carrière du cheval (sur Geny, Equidia, PMU…).\n"
            "- **Cote** : la cote actuelle si tu l'as.\n"
            "- **Mon avis** : pour tenir compte de ce que le calcul ne voit pas encore "
            "(entraîneur en forme, terrain, ferrure…). Laisse vide si tu n'as pas d'avis.\n"
            "- Les cases vides ne pénalisent pas : le cheval reçoit une note neutre."
        )

    lignes = saisie.rename(columns=COLS_SAISIE)
    lignes = lignes[lignes["nom"].fillna("").astype(str).str.strip() != ""].copy()
    if lignes.empty:
        st.info("Remplis au moins un cheval (colonne **Cheval**) pour lancer la simulation.")
        return
    lignes["num"] = pd.to_numeric(lignes["num"], errors="coerce")
    manquants = lignes["num"].isna()
    lignes.loc[manquants, "num"] = range(1, int(manquants.sum()) + 1)
    lignes["non_partant"] = False
    partants = lignes.to_dict("records")

    course = norm_course({
        "reunion": "P", "course": "1", "heure": "—", "nom": nom, "hippodrome": hippo,
        "drapeau": "✍️", "discipline": discipline, "distance": distance or None,
        "partants": len(partants), "terrain": terrain,
    })
    st.divider()
    fiche_course(course)
    afficher_analyse(course, partants, poids)


with onglet_perso:
    onglet_ma_course()

# ---------------------------------------------------------------- pied de page

st.divider()
with st.expander("ℹ️ Comment le score est calculé"):
    st.markdown(
        "- **Forme** : les 5 dernières places (la *musique*), la plus récente compte le plus.\n"
        "- **Régularité** : % de victoires et de places sur la carrière (lissé pour les jeunes chevaux).\n"
        "- **Aptitude** : ses résultats récents dans la même discipline que la course (attelé, plat…).\n"
        "- **Gains** : gains moyens par course, comparés aux autres partants.\n"
        "- **Cote** : plus la cote est basse, plus les parieurs y croient.\n"
        "- **Mon avis** (onglet Ma course) : jusqu'à ±10 points selon ton avis perso.\n\n"
        "Les chevaux sans information reçoivent une note neutre (40). "
        "Règle l'importance de chaque critère dans les réglages."
    )
st.caption("Prototype personnel, sans garantie : aucun calcul ne prédit une course. "
           "Jouer comporte des risques — Joueurs Info Service : 09 74 75 13 13.")
st.markdown('<div class="ck-foot">© 2026 <b>Coach Kamusona</b> — Tous droits réservés</div>',
            unsafe_allow_html=True)
