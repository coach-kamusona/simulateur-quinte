"""
© 2026 Coach Kamusona — Tous droits réservés.
Simulateur Quinté — prototype personnel (version 28 : recherche, simulation, consensus, arrivées, bilan, méthode du frère).
Lancer en local :  streamlit run app.py
"""

import datetime as dt
import html
import re
import unicodedata
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import pmu_client as pmu
from consensus import (COMPO_GABY, calculer_consensus, croiser, lire_pronos, lire_ref_gaby, methode_gaby,
                       radar_outsiders, tickets_caches)
from ia_coach import rediger
from combinaisons import PARIS, nb_combinaisons, nb_multi
from demo import COURSE_DEMO, partants_demo
from selections import choisir, controle, statut_cheval, verifier_selection
from methode_frere import PARIS_FRERE, REGLES, composer, filtre_parite, lire_profil, profil_cote, selection_musique, synthese, tester_course
from scoring import POIDS_PAR_DEFAUT, calculer
from simulation import N_SIMULATIONS, probabilites, signaux, signaux_arriere, simuler

NOM_APP = "Kamusona Turf"       # nom de l'appli : à changer ici seulement (ex. "K-Turf")
SOUS_TITRE = "Pronostics PMU et Quinté+ du jour : la synthèse des experts et la méthode de la famille Kamusona"
st.set_page_config(page_title=f"{NOM_APP} — Simulateur PMU et Quinté+", page_icon="🏇", layout="centered")

# ---------------------------------------------------------------- couleurs
BLEU, ROUGE, VERT = "#1565C0", "#D62828", "#0E8A4F"
BLEU_FONCE = "#0B3D91"

# Couleur de la pastille de chaque numéro (tourne en boucle)
COULEURS_NUMEROS = [ROUGE, BLEU, VERT, "#F4A100", "#6A1B9A", "#00838F", "#C2185B", "#37474F"]

# Les tickets : (clé PMU, nom, nb de chevaux, couleur, règle du pari, probabilité utilisée pour classer)
TICKETS = [
    ("QUINTE", "Quinté+", 5, ROUGE, "Les 5 premiers · ordre ou désordre", "p_top5"),
    ("QUARTE", "Quarté+", 4, "#2F6DB5", "Les 4 premiers · ordre, désordre ou bonus", "p_top4"),
    ("TIERCE", "Tiercé", 3, "#3E8E4F", "Les 3 premiers · ordre ou désordre", "p_top3"),
    ("TRIO", "Trio", 3, "#D98E1F", "Les 3 premiers · peu importe l'ordre", "p_top3"),
    ("SUPER_QUATRE", "Super 4", 4, "#1F4D2B", "Les 4 premiers dans l'ordre exact", "p_gagne"),
    ("DEUX_SUR_QUATRE", "2 sur 4", 2, "#5B2C83", "2 chevaux parmi les 4 premiers", "p_top4"),
    ("MULTI", "Multi en 4", 4, "#D12E7D", "Les 4 premiers, dans n'importe quel ordre", "p_top4"),
    ("COUPLE", "Couplé", 2, "#E06A1F", "Les 2 premiers (gagnant) ou 2 des 3 (placé)", "p_top2"),
    ("SIMPLE", "Simple", 1, "#1B3350", "1 cheval · gagnant ou placé", "p_gagne"),
]

DEFAUT_COURSE = {
    "reunion": "?", "course": "?", "hippodrome": "", "pays": "", "pays_nom": "",
    "drapeau": "🌍", "france": True, "nom": "", "discipline": "", "distance": None,
    "partants": None, "prix": None, "terrain": "", "corde": "", "heure": "?",
    "paris": [], "quinte": False, "terminee": False,
}

CSS = f"""
<style>
button[kind="primary"], [data-testid="stBaseButton-primary"] {{
  background: linear-gradient(135deg, {ROUGE} 0%, #8E1B1B 100%) !important; border: none !important;
  color: #fff !important; font-weight: 800 !important; font-size: .95rem !important;
  padding: .45rem 1.1rem !important; border-radius: 12px !important; box-shadow: 0 3px 10px rgba(214,40,40,.35);}}
.ck-hero {{background: linear-gradient(135deg, {BLEU_FONCE} 0%, {BLEU} 50%, {VERT} 100%);
  border-radius: 18px; padding: 18px 20px; color: #fff; margin-bottom: 14px;
  border-bottom: 6px solid {ROUGE}; box-shadow: 0 4px 14px rgba(11,61,145,.25);}}
.ck-hero .t {{font-size: 1.75rem; font-weight: 800; line-height: 1.1;}}
.ck-hero .s {{opacity: .9; margin-top: 4px; font-size: .95rem;}}
.ck-jour {{background: #2E3A4B; color: #fff; text-align: center; font-weight: 800; letter-spacing: .5px;
          font-size: 1.05rem; padding: 10px 12px; border-radius: 12px; margin: 4px 0 10px 0;}}
.ck-jour-tag {{background: {VERT}; color: #fff; font-size: .7rem; padding: 2px 8px; border-radius: 999px;
              margin-left: 8px; vertical-align: middle;}}
.ck-jour-tag.passe {{background: {ROUGE};}}
.ck-jour-tag.futur {{background: {BLEU};}}
.ck-ia {{display:inline-block; margin-top:6px; background:#fff; color:{ROUGE}; font-weight:800; font-size:.85rem;
  padding:2px 10px; border-radius:12px;}}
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
.ck-rub {{border-radius: 16px; padding: 14px 16px; color: #fff; display: flex; gap: 14px; align-items: center;
          flex-wrap: wrap; box-shadow: 0 6px 18px rgba(16,24,40,.15);}}
.ck-rub-b {{background: #fff; border-radius: 12px; padding: 8px 12px; text-align: center; font-weight: 900; line-height: 1.1;}}
.ck-rub-b .r {{font-size: 1.2rem;}} .ck-rub-b .h {{font-size: .85rem; color: #1A1A1A; margin-top: 3px;}}
.ck-rub-i {{flex: 1; min-width: 200px;}}
.ck-rub-i .t1 {{font-weight: 900; font-size: 1.15rem; line-height: 1.25;}}
.ck-rub-i .t2 {{font-size: .92rem; opacity: .92; margin-top: 2px;}}
.ck-rub-i .chips {{margin-top: 8px; display: flex; flex-wrap: wrap; gap: 6px;}}
.ck-rub-i .chips span {{background: rgba(255,255,255,.2); border-radius: 10px; padding: 2px 9px; font-size: .85rem; font-weight: 700;}}
.ck-rub-st {{font-weight: 900; font-size: 1rem; text-align: right;}}
.mx-u {{margin-top:6px;}} .mx-u b {{display:inline-block; min-width:72px; margin-right:8px;}} .mx-u small {{color:#5a6b85; margin-right:6px;}}
.ck-mix {{border: 2px solid #1E4FA0; border-radius: 16px; padding: 14px 16px; margin: 14px 0;
          background: linear-gradient(135deg, #F2F7FF, #FFFFFF);}}
.ck-mix .mx-t {{font-weight: 900; font-size: 1.2rem; color: #1E4FA0;}}
.ck-mix .mx-t small {{font-size: .75rem; background: #1E4FA0; color: #fff; border-radius: 999px; padding: 2px 8px;
          margin-left: 6px; vertical-align: middle; white-space: nowrap; display: inline-block;}}
.ck-mix .mx-s {{font-size: .85rem; opacity: .8; margin: 4px 0 10px;}}
.ck-mix .mx-k {{font-weight: 900; font-size: .75rem; letter-spacing: 1px; color: #1E4FA0; margin: 8px 8px 4px 0;
          display: inline-block;}}
.ck-mix .mx-b {{display: flex; align-items: center; gap: 6px; flex-wrap: wrap;}}
.ck-mix .ck-num {{background: #1E4FA0; color: #fff; display: inline-flex; width: 34px; height: 34px; border-radius: 50%;
          align-items: center; justify-content: center; font-weight: 800; margin-right: 4px;}}
.ck-mix .mx-c {{display: flex; flex-wrap: wrap; gap: 8px 14px;}}
.ck-mix .mx-l {{display: flex; align-items: center; gap: 4px; font-size: .9rem;}}
.ck-mix .mx-p {{margin-top: 10px; font-size: .9rem;}} .ck-mix .mx-p span:not(.ck-num) {{opacity: .6; font-size: .8rem;}}
.ck-mix .mx-leg {{margin-top: 8px; font-size: .75rem; opacity: .65;}}
.ck-touch {{background: linear-gradient(135deg, {BLEU}, #0D3C82); color: #fff; border-radius: 14px;
            padding: 12px 14px; margin: 10px 0 12px; font-size: 1.08rem; font-weight: 900; line-height: 1.3;}}
.ck-touch small {{display: block; font-weight: 600; font-size: .8rem; opacity: .85; margin-top: 3px;}}
.ck-jtitre {{font-weight: 900; font-size: 1.7rem; margin: 14px 0 2px; letter-spacing: -.3px;}}
.ck-lc {{display: flex; align-items: center; gap: 12px; background: #fff; border: 1px solid #E3E8EF;
        border-radius: 16px; padding: 10px 12px; margin: 0 0 2px; box-shadow: 0 2px 8px rgba(16,24,40,.05);}}
.ck-lc.next {{background: linear-gradient(135deg, #1E4FA0, #163A75); border-color: #1E4FA0; color: #fff;}}
.ck-lc.quinte {{border: 2px solid {ROUGE};}}
.ck-lc-rc {{flex: 0 0 58px; height: 58px; border-radius: 12px; background: linear-gradient(135deg, {BLEU}, #0D3C82); color: #fff;
           display: flex; flex-direction: column; justify-content: center; align-items: center;
           font-weight: 900; font-size: 1.05rem; line-height: 1.05; font-style: italic;}}
.ck-lc.next .ck-lc-rc {{background: #fff; color: #1E4FA0;}}
.ck-lc-b {{flex: 1; min-width: 0;}}
.ck-lc-b .h {{font-weight: 800; font-size: 1rem;}}
.ck-lc-b .n {{font-weight: 800; font-size: 1rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}}
.ck-lc-b .s {{font-size: .85rem; opacity: .75;}}
.ck-pc {{display: inline-block; background: #E3F4EA; color: #0E8A4F; border-radius: 8px; padding: 0 6px; font-weight: 800; font-size: .75rem; white-space: nowrap;}}
.ck-lc.next .ck-pc {{background: rgba(255,255,255,.2); color: #fff;}}
.ck-lc-t {{flex: 0 0 auto; text-align: right; font-weight: 800; font-size: .95rem;}}
.ck-lc-t .cd {{background: #E7F0FD; color: {BLEU}; border-radius: 10px; padding: 3px 8px; display: inline-block;}}
.ck-lc.next .ck-lc-t .cd {{background: rgba(255,255,255,.18); color: #fff;}}
.ck-lc-t .live {{color: {ROUGE};}}
.ck-lc-t .q {{display: block; font-size: .72rem; color: {ROUGE}; margin-top: 3px;}}
.ck-lc.next .ck-lc-t .q {{color: #FFD166;}}
div[class*="st-key-carte_"] {{position: relative; gap: 0 !important; margin-bottom: 10px;}}
div[class*="st-key-carte_"] button {{background: #E7F0FD !important; color: {BLEU} !important; border: 0 !important;
        border-radius: 0 0 14px 14px !important; font-weight: 800 !important; min-height: 34px; margin-top: -4px;}}
div[class*="st-key-carte_"] div[data-testid="stElementContainer"]:has(button),
div[class*="st-key-carte_"] div.element-container:has(button) {{
        position: absolute !important; inset: 0 !important; z-index: 5; opacity: 0; width: 100% !important;}}
div[class*="st-key-carte_"] div[data-testid="stElementContainer"]:has(button) *,
div[class*="st-key-carte_"] div.element-container:has(button) * {{width: 100% !important; height: 100% !important;}}
div.st-key-btn_quinte button {{background: linear-gradient(135deg, {ROUGE}, #8E1B1B) !important; color: #fff !important;
        border: 0 !important; border-radius: 16px !important; padding: 14px 10px !important;
        font-size: 1.25rem !important; font-weight: 900 !important; box-shadow: 0 6px 18px rgba(214,40,40,.3);}}
div.st-key-btn_strat button {{border: 2px solid {BLEU} !important; color: {BLEU} !important; border-radius: 14px !important;
        font-weight: 800 !important; background: #F2F7FF !important;}}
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
.ck-pill {{display: inline-block; background: #EEF1F6; color: #333; border-radius: 999px;
  padding: 2px 9px; margin: 6px 5px 0 0; font-size: .74rem; font-weight: 700;}}
.ck-pill.v {{background: #E3F4EA; color: {VERT};}}
.ck-pill.b {{background: #E5EEFB; color: {BLEU};}}
.ck-pill.r {{background: #FDE8E8; color: {ROUGE};}}
.ck-probs {{display: flex; gap: 12px; font-size: .82rem; color: #333; margin-top: 4px; flex-wrap: wrap;}}
.ck-probs b {{color: {BLEU_FONCE}; font-size: .95rem;}}
.ck-np {{background: #FDECEC; color: {ROUGE}; border: 1px solid #F5B5B5; border-radius: 12px;
  padding: 10px 14px; margin: 8px 0; font-size: .9rem;}}
.ck-np small {{color: #7a2a2a;}}
.ck-par {{display: inline-block; font-size: .78rem; font-weight: 700; color: #fff;
  background: linear-gradient(90deg, {BLEU}, {VERT}); border-radius: 999px; padding: 2px 10px;
  margin-left: 6px; vertical-align: middle;}}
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


def num_txt(num) -> str:
    try:
        return str(int(float(num)))
    except (TypeError, ValueError):
        return esc(num)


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
    pays = f" ({c['pays_nom']})" if not c.get("france") and c.get("pays_nom") else ""
    return (f"{etoile}{c['heure']} · {c['drapeau']} R{c['reunion']}C{c['course']} · "
            f"{c['hippodrome']}{pays} · {c['nom']}{fini}")


# ---------------------------------------------------------------- prochains départs

def depart_de(c: dict, jour: dt.date) -> dt.datetime | None:
    try:
        h, m = (int(x) for x in str(c["heure"]).split(":"))
    except (ValueError, TypeError):
        return None
    return dt.datetime.combine(jour, dt.time(h, m), tzinfo=PARIS_TZ)


def id_course(c: dict) -> str:
    return f"R{c['reunion']}C{c['course']}"


def prochaines(liste: list[dict], jour: dt.date, nb: int = 4) -> list[dict]:
    """Courses pas encore terminées, de la plus proche à la plus lointaine (départ il y a moins de 5 min inclus)."""
    maintenant = dt.datetime.now(PARIS_TZ)
    res = [c for c in liste if not c["terminee"] and depart_de(c, jour)
           and depart_de(c, jour) >= maintenant - dt.timedelta(minutes=5)]
    return sorted(res, key=lambda c: depart_de(c, jour))[:nb]


PROCHAINS_HTML = """
<style>
 body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif}
 .g{display:flex;gap:8px;overflow-x:auto;padding-bottom:4px}
 .c{flex:1 0 150px;border-radius:12px;padding:8px 10px;background:#fff;border:1px solid #E3E8EF;min-height:86px}
 .p{display:inline-block;margin-top:3px;font-size:12px;font-weight:700;padding:1px 7px;border-radius:10px;
    background:#EAF2FB;color:#1565C0}
 .p.petit{background:#E3F4EA;color:#0E8A4F}.c.imm .p{background:rgba(255,255,255,.25);color:#fff}
 .c.imm{background:linear-gradient(135deg,#D62828,#8E1B1B);color:#fff;border:none}
 .rc{font-weight:800;font-size:15px;color:#1565C0}.c.imm .rc{color:#fff}
 .h{font-size:13px;opacity:.85;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
 .t{font-weight:800;font-size:16px;margin-top:4px;color:#D62828}.c.imm .t{color:#fff}
</style>
<div class="g">__CARTES__</div>
<script>
 function maj(){
  const now=Date.now();
  document.querySelectorAll('.c').forEach(c=>{
   const d=(new Date(c.dataset.iso).getTime()-now)/1000, t=c.querySelector('.t');
   if(d<=60){c.classList.add('imm');t.textContent=d>-300?'🔴 IMMINENT':'🏁 en cours';}
   else if(d<3600){const m=Math.floor(d/60),s=Math.floor(d%60);t.textContent='⏱ '+m+' min '+String(s).padStart(2,'0');}
   else{t.textContent=c.dataset.heure;}
  });
 }
 maj();setInterval(maj,1000);
 const bq=document.getElementById('bq'), AVANT=__AVANT__*60000;
 let ctx=null, arme=false, f1=false, f2=false;
 function bip(n){
  try{ if(ctx){const t=ctx.currentTime;for(let i=0;i<n;i++){const o=ctx.createOscillator(),g=ctx.createGain();
   o.type='sine';o.frequency.value=i%2?660:880;o.connect(g);g.connect(ctx.destination);const d=t+i*0.35;
   g.gain.setValueAtTime(0.0001,d);g.gain.exponentialRampToValueAtTime(0.5,d+0.02);
   g.gain.exponentialRampToValueAtTime(0.0001,d+0.3);o.start(d);o.stop(d+0.32);}}}catch(e){}
  try{ if(navigator.vibrate) navigator.vibrate([300,150,300,150,300]); }catch(e){}
 }
 if(bq){
  bq.onclick=()=>{try{ctx=ctx||new (window.AudioContext||window.webkitAudioContext)();ctx.resume();}catch(e){}
   arme=!arme; bq.textContent=arme?'✅ Activée':'🔔 Alerte'; if(arme) bip(2);};
  setInterval(()=>{ if(!arme||!q.dataset.iso) return; const r=new Date(q.dataset.iso).getTime()-Date.now();
   if(!f1&&AVANT>0&&r<=AVANT&&r>0){f1=true;bip(4);} if(!f2&&r<=0&&r>-60000){f2=true;bip(6);} },1000);
 }
</script>
"""


PETITE_COURSE = 8   # jusqu'à 8 partants : « petite course »


def est_petite(n) -> bool:
    """🟢 Petite course : 3 à 8 partants."""
    try:
        return 3 <= int(n) <= PETITE_COURSE
    except (TypeError, ValueError):
        return False


def badge_partants(c: dict) -> str:
    n = c.get("partants")
    if not n:
        return ""
    petit = int(n) <= PETITE_COURSE
    return f'<span class="p{" petit" if petit else ""}">{"🟢" if petit else "🐎"} {int(n)} partants</span>'


QUINTE_HTML = """
<style>
 body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif}
 .q{border-radius:14px;padding:12px 16px;color:#fff;background:linear-gradient(135deg,__COUL1__,__COUL2__);
    display:flex;gap:14px;align-items:center}
 .b{background:#fff;color:__COUL1__;border-radius:10px;padding:6px 10px;text-align:center;font-weight:800;line-height:1.1}
 .b .r{font-size:18px}.b .h{font-size:12px;color:#8E1B1B}
 .i{flex:1;min-width:0}
 .t1{font-weight:800;font-size:17px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
 .t2{font-size:13px;opacity:.92;margin-top:2px}
 .chips{margin-top:6px;display:flex;flex-wrap:wrap;gap:6px}
 .chips span{background:rgba(255,255,255,.2);border-radius:10px;padding:1px 8px;font-size:12px;font-weight:700}
 .st{font-weight:800;font-size:16px;text-align:right;white-space:nowrap}
 @media(max-width:520px){.dr{width:100%;flex-direction:row;justify-content:space-between;align-items:center}}
 .dr{display:flex;flex-direction:column;align-items:flex-end;gap:6px}
 #bq{background:#fff;color:__COUL1__;border:0;border-radius:999px;padding:7px 12px;font-weight:800;font-size:13px;cursor:pointer}
 @media(max-width:520px){.q{flex-wrap:wrap}.st{width:100%;text-align:left}}
</style>
<div class="q" data-iso="__ISO__" data-fini="__FINI__">
 <div class="b"><div class="r">R__R__<br>C__C__</div><div class="h">__HEURE__</div></div>
 <div class="i"><div class="t1">__TITRE__</div>
  <div class="t2">__LIEU__</div><div class="chips">__CHIPS__</div></div>
 <div class="dr"><div class="st" id="st">__STATUT__</div>__BOUTON__</div>
</div>
<script>
 const q=document.querySelector('.q'), st=document.getElementById('st');
 function maj(){
  if(q.dataset.fini==='1'||!q.dataset.iso) return;
  const d=(new Date(q.dataset.iso).getTime()-Date.now())/1000;
  if(d<=60) st.textContent=d>-300?'🔴 IMMINENT':'🏁 en cours';
  else if(d<3600){const m=Math.floor(d/60),s=Math.floor(d%60);st.textContent='⏱ '+m+' min '+String(s).padStart(2,'0');}
  else{const h=Math.floor(d/3600),m=Math.floor((d%3600)/60);st.textContent='⏱ dans '+h+' h '+String(m).padStart(2,'0');}
 }
 maj();setInterval(maj,1000);
</script>
"""


MINI_HTML = """
<style>
 body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif}
 .m{display:flex;align-items:center;justify-content:space-between;gap:10px;border-radius:12px;padding:8px 12px;
    background:#fff;border:2px solid __COUL1__;color:__COUL1__}
 .m .t{font-weight:900;font-size:18px;white-space:nowrap}
 #bq{background:__COUL1__;color:#fff;border:0;border-radius:999px;padding:8px 14px;font-weight:800;font-size:14px;cursor:pointer}
</style>
<div class="m"><div class="t" id="st">⏱</div><button id="bq">🔔 Alerte</button></div>
<script>
 const ISO="__ISO__", AVANT=__AVANT__*60000, st=document.getElementById('st'), bq=document.getElementById('bq');
 function maj(){
  const d=(new Date(ISO).getTime()-Date.now())/1000;
  if(d<=60) st.textContent=d>-300?'🔴 IMMINENT':'🏁 en cours';
  else if(d<3600){const m=Math.floor(d/60),s=Math.floor(d%60);st.textContent='⏱ '+m+' min '+String(s).padStart(2,'0');}
  else{const h=Math.floor(d/3600),m=Math.floor((d%3600)/60);st.textContent='⏱ dans '+h+' h '+String(m).padStart(2,'0');}
 }
 maj();setInterval(maj,1000);
 let ctx=null, arme=false, f1=false, f2=false;
 function bip(n){
  try{ if(ctx){const t=ctx.currentTime;for(let i=0;i<n;i++){const o=ctx.createOscillator(),g=ctx.createGain();
   o.type='sine';o.frequency.value=i%2?660:880;o.connect(g);g.connect(ctx.destination);const d=t+i*0.35;
   g.gain.setValueAtTime(0.0001,d);g.gain.exponentialRampToValueAtTime(0.5,d+0.02);
   g.gain.exponentialRampToValueAtTime(0.0001,d+0.3);o.start(d);o.stop(d+0.32);}}}catch(e){}
  try{ if(navigator.vibrate) navigator.vibrate([300,150,300,150,300]); }catch(e){}
 }
 bq.onclick=()=>{try{ctx=ctx||new (window.AudioContext||window.webkitAudioContext)();ctx.resume();}catch(e){}
  arme=!arme; bq.textContent=arme?'✅ Activée':'🔔 Alerte'; if(arme) bip(2);};
 setInterval(()=>{ if(!arme) return; const r=new Date(ISO).getTime()-Date.now();
  if(!f1&&AVANT>0&&r<=AVANT&&r>0){f1=true;bip(4);} if(!f2&&r<=0&&r>-60000){f2=true;bip(6);} },1000);
</script>
"""


def carte_quinte(c: dict, jour: dt.date, minutes_avant: int = 10):
    """Le ruban de la course (rouge pour le Quinté+, bleu sinon), comme ZEturf.
    Le ruban est du HTML simple (hauteur automatique, pas de trou) ; le compte à rebours + 🔔 sont juste dessous."""
    chips = [x for x in (c.get("discipline"), f"{c['distance']} m" if c.get("distance") else None,
                         (f"🐎 {c['partants']} partants" + (f" · {c['np']} NP" if c.get("np") else ""))
                         if c.get("partants") else None,
                         f"{int(c['prix']):,} €".replace(",", " ") if c.get("prix") else None,
                         f"Terrain : {c['terrain']}" if c.get("terrain") else None,
                         c.get("corde"), "🟢 Petite course" if est_petite(c.get("partants")) else None) if x]
    titre = f"⭐ QUINTÉ+ · {esc(c['nom'])}" if c.get("quinte") else esc(c["nom"])
    coul1, coul2 = ("#D62828", "#8E1B1B") if c.get("quinte") else ("#1E4FA0", "#0D3C82")
    fini = bool(c["terminee"] or c.get("arrivee"))
    depart = depart_de(c, jour)
    if fini:
        arr = " - ".join(map(str, (c.get("arrivee") or [])[:5]))
        statut = f"✓ Arrivée<br>{arr}" if arr else "✓ Terminée"
    else:
        statut = ""
    st.markdown(
        f'<div class="ck-rub" style="background:linear-gradient(135deg,{coul1},{coul2})">'
        f'<div class="ck-rub-b" style="color:{coul1}"><div class="r">R{c["reunion"]}<br>C{c["course"]}</div>'
        f'<div class="h">{esc(c["heure"])}</div></div>'
        f'<div class="ck-rub-i"><div class="t1">{titre}</div><div class="t2">{c["drapeau"]} {esc(c["hippodrome"])}</div>'
        f'<div class="chips">{"".join(f"<span>{esc(x)}</span>" for x in chips)}</div></div>'
        + (f'<div class="ck-rub-st">{statut}</div>' if statut else "") + '</div>',
        unsafe_allow_html=True)
    if not fini and depart and jour == aujourdhui:
        components.html(MINI_HTML.replace("__ISO__", depart.isoformat()).replace("__COUL1__", coul1)
                        .replace("__AVANT__", str(int(minutes_avant))), height=62)


def prochains_departs(liste: list[dict], jour: dt.date, cle_select: str):
    """Cartes « Prochains départs » avec compte à rebours en direct + bouton pour analyser."""
    proch = prochaines(liste, jour)
    if not proch:
        return
    st.markdown('<div class="ck-h2">⏱️ Prochains départs</div>', unsafe_allow_html=True)
    cartes = "".join(
        f'<div class="c" data-iso="{depart_de(c, jour).isoformat()}" data-heure="{esc(c["heure"])}">'
        f'<div class="rc">{"⭐ " if c["quinte"] else ""}{id_course(c)} {c["drapeau"]}</div>'
        f'<div class="h">{esc(c["hippodrome"])} · {esc(c.get("discipline") or "")}</div>'
        f'{badge_partants(c)}<div class="t"></div></div>'
        for c in proch)
    components.html(PROCHAINS_HTML.replace("__CARTES__", cartes), height=125)

    st.caption(f"🟢 = petite course ({PETITE_COURSE} partants ou moins). Sur téléphone, fais glisser les cartes vers la gauche.")

    def choisir_course(cid: str):
        st.session_state[cle_select] = cid

    cols = st.columns(len(proch))
    for col, c in zip(cols, proch):
        col.button(f"🎯 {id_course(c)} · {c['heure']}" + (f" · {c['partants']} p." if c.get("partants") else ""), key=f"go_{cle_select}_{id_course(c)}",
                   on_click=choisir_course, args=(id_course(c),), use_container_width=True)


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


def analyser(course: dict, partants: list[dict], poids: dict, poids_marche: float) -> pd.DataFrame:
    """Score technique + 10 000 simulations. Renvoie le tableau trié par chance de top 5."""
    poids = {**poids, "cote": 0}          # la cote n'entre qu'une fois : dans la simulation (poids_marche)
    if sum(poids.values()) <= 0:
        return pd.DataFrame()
    resultat = calculer(partants, poids, discipline=course.get("discipline"))
    if resultat.empty:
        return resultat
    sim = simuler(resultat, poids_marche=poids_marche)
    sim = sim.sort_values(["p_top5", "p_gagne"], ascending=False).reset_index(drop=True)
    sim["rang"] = range(1, len(sim) + 1)
    return sim


def pct(x) -> str:
    try:
        return f"{100 * float(x):.0f} %"
    except (TypeError, ValueError):
        return "—"


def ordre_par(sim: pd.DataFrame, colonne: str) -> list[int]:
    if colonne not in sim.columns:      # sécurité : ancienne simulation.py sans top 2 / top 4
        colonne = {"p_top2": "p_top3", "p_top4": "p_top5"}.get(colonne, "p_top5")
    tri = sim.sort_values([colonne, "p_gagne"], ascending=False)
    return [int(n) for n in pd.to_numeric(tri["num"], errors="coerce").dropna()]


def afficher_frere(partants: list[dict]):
    """Méthode du grand frère, repliée : un clic pour l'ouvrir."""
    if len(selection_musique(partants)) < 8:
        return
    with st.expander("👪 Méthode du grand frère — clique pour voir les 8 musiques et les tickets"):
        _frere_contenu(partants)


def _frere_contenu(partants: list[dict]):
    """Méthode du grand frère : 8 meilleures musiques, pairs / impairs, puis tickets composés (strict et mixte)."""
    sel8 = selection_musique(partants)
    if len(sel8) < 4:
        return
    petite = len(sel8) < 8
    infos = {int(float(p["num"])): p for p in partants if p.get("num") is not None}
    cotes = {n: p.get("cote") for n, p in infos.items()}
    pastilles = lambda nums: "".join(f'<span class="ck-num">{n}</span>' for n in nums)
    pairs, impairs = [n for n in sel8 if n % 2 == 0], [n for n in sel8 if n % 2 == 1]
    groupe = filtre_parite(sel8, "majoritaire")
    nom_groupe = "pairs" if groupe and groupe[0] % 2 == 0 else "impairs"
    nom_autre = "impairs" if nom_groupe == "pairs" else "pairs"

    # ----- les 8 chevaux, avec leur profil de cote
    etiquette = {"F": "⭐ Favori", "O": "🔷 Outsider", "T": "💣 Tocard", "?": "— sans cote"}
    if petite:
        st.caption(f"🟢 Petite course : méthode adaptée sur les {len(sel8)} chevaux qui ont une musique.")
    with st.expander(f"📋 Les {len(sel8)} meilleures musiques — clique pour voir la liste"):
      st.dataframe(pd.DataFrame([{
        "Musique": f"{i}e", "N°": n, "Cheval": infos.get(n, {}).get("nom"),
        "Parité": "pair" if n % 2 == 0 else "impair", "Cote": infos.get(n, {}).get("cote"),
        "Profil": etiquette[profil_cote(cotes.get(n))], "Musique (détail)": infos.get(n, {}).get("musique"),
    } for i, n in enumerate(sel8, start=1)]), hide_index=True, use_container_width=True,
        column_config={"N°": st.column_config.NumberColumn(format="%d"),
                       "Cote": st.column_config.NumberColumn(format="%.1f")})

    cartes = [
        f'<div class="ck-ticket" style="background:{BLEU}"><div class="n">Pairs ({len(pairs)})</div>'
        f'<div class="e">par ordre de musique</div>{pastilles(pairs)}</div>',
        f'<div class="ck-ticket" style="background:{VERT}"><div class="n">Impairs ({len(impairs)})</div>'
        f'<div class="e">par ordre de musique</div>{pastilles(impairs)}</div>',
    ]
    st.markdown(f'<div class="ck-tickets">{"".join(cartes)}</div>', unsafe_allow_html=True)
    st.caption(f"Groupe retenu : les **{nom_groupe}** (plus nombreux parmi les {len(sel8)}, ou celui de la meilleure musique en cas d'égalité).")

    # ----- les tickets composés : une carte compacte (Quinté+ et Tiercé), le reste replié
    jeux = composer(sel8, "majoritaire")
    besoin = dict(PARIS_FRERE)
    ok = lambda pari, nums: len(nums) >= besoin.get(pari, 1) and len(sel8) > besoin.get(pari, 1)
    lignes = []
    for cle, lettre, nom in (("strict", "🅰️", f"Strict · {nom_groupe}"),
                             ("mixte", "🅱️", f"Mixte · {nom_groupe} + meilleur {nom_autre[:-1]}")):
        jeu = dict(jeux[cle])
        morceaux = [f'<div class="mx-u"><b>{pari}</b>{pastilles(jeu[pari])}</div>'
                    for pari in ("Quinté+", "Tiercé") if jeu.get(pari) and ok(pari, jeu[pari])]
        if morceaux:
            lignes.append(f'<div class="mx-k">{lettre} {nom.upper()}</div>{"".join(morceaux)}')
    if lignes:
        st.markdown(f'<div class="ck-mix">{"".join(lignes)}</div>', unsafe_allow_html=True)
    couleurs = [VERT, "#E07A1F", "#5B2C83", BLEU, "#D12E7D", ROUGE]
    with st.expander("👪 Tous les tickets du frère (Simple, Couplé, 2 sur 4, Multi…) — clique pour voir"):
        for cle, titre, explication in (
            ("strict", f"🅰️ Version frère strict · les {nom_groupe}",
             f"Uniquement les {nom_groupe} (complété par les {nom_autre} s'il manque des chevaux). Moins de chevaux, plus risqué."),
            ("mixte", f"🅱️ Version mixte · {nom_groupe} + meilleur {nom_autre[:-1]}",
             f"Le groupe des {nom_groupe} + la meilleure musique des {nom_autre}. Plus prudent si l'autre groupe gagne."),
        ):
            st.markdown(f"**{titre}**")
            cartes = [f'<div class="ck-ticket" style="background:{coul}"><div class="n">{pari}</div>'
                      f'<div class="e">{lire_profil(nums, cotes) or "&nbsp;"}</div>{pastilles(nums)}</div>'
                      for (pari, nums), coul in zip(jeux[cle], couleurs) if ok(pari, nums)]
            st.markdown(f'<div class="ck-tickets">{"".join(cartes)}</div>', unsafe_allow_html=True)
            st.caption(explication)
        st.caption("⭐ favori = cote sous 6 · 🔷 outsider = cote de 6 à 20 · 💣 tocard = cote au-dessus de 20. "
                   "Un ticket avec au moins un outsider rapporte davantage ; un ticket de favoris rapporte peu.")


def calculateur_champ(course: dict, sim: pd.DataFrame):
    """🧮 Champ réduit : bases + chevaux associés → nombre de combinaisons et coût."""
    nums = [int(n) for n in pd.to_numeric(sim["num"], errors="coerce").dropna()]
    ordre = ordre_par(sim, "p_top5")
    cle = f"cr_{course.get('reunion')}_{course.get('course')}_{course.get('nom')}"
    with st.expander("🧮 Calculateur de champ réduit (combinaisons et coût)"):
        c1, c2 = st.columns(2)
        pari = c1.selectbox("Pari", list(PARIS), key=f"{cle}_pari")
        mise = c2.number_input("Mise de base (€)", min_value=0.5, max_value=100.0, step=0.5,
                               value=PARIS[pari][1], key=f"{cle}_mise_{pari}")
        if pari == "Multi":
            chevaux = st.multiselect("Tes chevaux (4 à 7)", nums, default=ordre[:5], key=f"{cle}_multi")
            n = nb_multi(len(chevaux))
            txt = f"Multi en {len(chevaux)}" if 4 <= len(chevaux) <= 7 else "Choisis de 4 à 7 chevaux"
        else:
            k = PARIS[pari][0]
            bases = st.multiselect("Base(s) : les chevaux sûrs, présents dans toutes les combinaisons", nums,
                                   default=ordre[:1], key=f"{cle}_bases_{pari}")
            reste = [x for x in nums if x not in bases]
            champ = st.multiselect("Champ : les chevaux associés", reste,
                                   default=[x for x in ordre if x in reste][:max(k - len(bases) + 2, 1)],
                                   key=f"{cle}_champ_{pari}")
            n = nb_combinaisons(pari, len(bases), len(champ))
            txt = f"{len(bases)} base(s) + {len(champ)} associé(s)"
        cout = n * mise
        m1, m2 = st.columns(2)
        m1.metric("Combinaisons", f"{n}")
        m2.metric("Coût total", f"{cout:,.2f} €".replace(",", " ").replace(".", ","))
        st.caption(f"{txt} · en désordre · mise de base {mise:.2f} € (vérifie le minimum sur ton site de jeu). "
                   "Par défaut : la base et le champ proposés par l'IA Kamusona.")


def comparateurs(course: dict, partants: list[dict]) -> pd.DataFrame:
    """Chance de gagner selon plusieurs modèles simples, pour comparer (pas une recommandation)."""
    poids_tech = {**poids, "cote": 0}
    if sum(poids_tech.values()) <= 0:
        return pd.DataFrame()
    base = calculer(partants, poids_tech, discipline=course.get("discipline"))
    if base.empty:
        return pd.DataFrame()
    out = base[["num", "nom"]].copy()
    out["Technique"] = probabilites(base, poids_marche=0.0)
    for nom, col in (("Forme", "n_forme"), ("Régularité", "n_reussite"), ("Discipline", "n_aptitude")):
        notes = pd.to_numeric(base[col], errors="coerce")
        if notes.notna().all():                      # une donnée absente : modèle indisponible
            out[nom] = probabilites(pd.DataFrame({"score": notes}), poids_marche=0.0)
        else:
            out[nom] = np.nan
    cotes = pd.to_numeric(base["cote"], errors="coerce")
    if (cotes > 1).all():                             # marché seul : seulement avec toutes les cotes
        inv = 1 / cotes
        out["Marché"] = (inv / inv.sum()).to_numpy()
    else:
        out["Marché"] = np.nan
    modeles = ["Technique", "Forme", "Régularité", "Discipline", "Marché"]
    dispo = [m for m in modeles if out[m].notna().all()]
    out["Écart"] = (out[dispo].max(axis=1) - out[dispo].min(axis=1)) if len(dispo) > 1 else np.nan
    for m in modeles + ["Écart"]:
        out[m] = (100 * out[m]).round(0)
    return out.sort_values("Technique", ascending=False).reset_index(drop=True)


def afficher_comparateurs(course: dict, partants: list[dict]):
    with st.expander("🔬 Comparer les modèles (chance de gagner) — clique pour voir"):
        tab = comparateurs(course, partants)
        if tab.empty:
            st.caption("Comparaison indisponible pour cette course.")
            return
        pc = lambda t: st.column_config.NumberColumn(t, format="%d %%")
        st.dataframe(tab, hide_index=True, use_container_width=True, column_config={
            "num": st.column_config.NumberColumn("N°", format="%d"), "nom": "Cheval",
            "Technique": pc("Technique"), "Forme": pc("Forme seule"), "Régularité": pc("Régularité seule"),
            "Discipline": pc("Discipline seule"), "Marché": pc("Marché seul"),
            "Écart": st.column_config.NumberColumn("Écart (pts)", format="%d")})
        st.caption("Chaque colonne = un modèle différent. Une case vide = donnée manquante, modèle indisponible. "
                   "Un gros **écart** = les modèles ne sont pas d'accord sur ce cheval. "
                   "C'est une comparaison, pas une preuve ni un conseil de mise.")


def consensus_course(course: dict | None, partants: list[dict], sim: pd.DataFrame):
    """🗳️ Classement consensus + IA à partir des pronos collés pour CETTE course (ou None)."""
    if not course:
        return None, 0
    texte = st.session_state.get(f"cons_texte_{jour:%Y%m%d}_R{course.get('reunion')}C{course.get('course')}") or ""
    pronos = lire_pronos(texte)
    if not pronos:
        return None, 0
    actifs = set(pd.to_numeric(sim["num"], errors="coerce").dropna().astype(int))
    np_nums = {int(float(p["num"])) for p in partants if p.get("non_partant") and p.get("num") is not None}
    tous = actifs | np_nums
    if not {n for _, ns in pronos for n in ns} <= tous:          # pronos d'une autre course : on ignore
        return None, 0
    pronos = [(src, [n for n in ns if n in actifs]) for src, ns in pronos]
    try:
        poids_m = st.session_state.get("cons_poids", 100) / 100
        final = croiser(calculer_consensus(pronos), sim, len(pronos), poids_m)
    except Exception:  # noqa: BLE001 — le Mix doit toujours s'afficher
        return None, 0
    ordre = [int(n) for n in final["num"] if pd.notna(n) and int(n) in actifs]
    return ordre, len(pronos)


def calcul_mix(partants: list[dict], sim: pd.DataFrame, course: dict | None = None):
    """🧩 Renvoie (bases, complément, votes, avec_experts).
    Bases = 2 premiers de l'IA, ou du classement IA + experts si au moins 3 pronos sont collés."""
    if len(sim) < 6:
        return [], [], {}, False
    ordre_cons, nb_src = consensus_course(course, partants, sim)
    avec_experts = bool(ordre_cons) and nb_src >= 3
    bases = ordre_cons[:2] if avec_experts else ordre_par(sim, "p_top2")[:2]
    top5 = ordre_par(sim, "p_top5")
    votes: dict[int, list[str]] = {}

    def voter(num, source):
        if num in bases:
            return
        votes.setdefault(int(num), [])
        if source not in votes[int(num)]:
            votes[int(num)].append(source)

    for n in top5[2:7]:                                   # l'IA : les suivants pour le top 5
        voter(n, "🤖")
    for _, r in sim.iterrows():                           # outsiders prometteurs et « value »
        if r.get("profil") == "Outsider prometteur":
            voter(r["num"], "💎")
        elif pd.notna(r.get("value")) and r["value"] > 0.20:
            voter(r["num"], "💰")
    sel = selection_musique(partants)                     # méthode du grand frère
    if len(sel) >= 4:
        for n in filtre_parite(sel)[:5]:
            voter(n, "👪")
    arr = signaux_arriere(sim)                            # v36 : chevaux de l'arrière négligés
    for _, r in arr.iterrows():
        if r["chasseur_places"]:
            voter(r["num"], "🎯")
        if r["cote_en_baisse"]:
            voter(r["num"], "💸")
        if r["en_progression"]:
            voter(r["num"], "📈")
    if ordre_cons:                                        # les experts (pronos collés)
        for n in ordre_cons[:7]:
            voter(n, "🗳️")
    p5 = dict(zip(sim["num"].astype(int), sim["p_top5"]))
    actifs = set(p5)
    classes = sorted((n for n in votes if n in actifs), key=lambda n: (-len(votes[n]), -p5.get(n, 0)))
    return bases, classes[:5], votes, avec_experts



def conseil_petite_course(course: dict, sim: pd.DataFrame):
    """💡 Petite course (8 partants ou moins) : Couplé, Trio, et Super 4 seulement si les 2 premiers sont nettement devant."""
    n = len(sim)
    if not est_petite(n):
        return
    paris_dispo = set(course.get("paris") or [])
    dispo = lambda cle: not paris_dispo or cle in paris_dispo
    top2, top3 = ordre_par(sim, "p_top2"), ordre_par(sim, "p_top3")
    p2 = dict(zip(pd.to_numeric(sim["num"], errors="coerce").astype(int), sim["p_top2"]))
    pg = dict(zip(pd.to_numeric(sim["num"], errors="coerce").astype(int), sim["p_gagne"]))
    ecart = p2.get(top2[1], 0) - p2.get(top2[2], 0) if len(top2) >= 3 else 0
    deux_devant = len(top2) >= 3 and ecart >= 0.12 and pg.get(top2[0], 0) + pg.get(top2[1], 0) >= 0.50
    pastille = lambda nums: "".join(f'<span class="ck-num">{x}</span>' for x in nums)
    lignes = []
    if dispo("COUPLE") and len(top2) >= 2:
        lignes.append(f'<div class="mx-u"><b>✅ Couplé</b><small>1,50 €</small>{pastille(top2[:2])}</div>')
    if dispo("TRIO") and len(top3) >= 3:
        lignes.append(f'<div class="mx-u"><b>✅ Trio</b><small>1 €</small>{pastille(top3[:3])}</div>')
    if dispo("SUPER_QUATRE") and n >= 5:
        s4 = ordre_par(sim, "p_gagne")[:4]
        if deux_devant:
            lignes.append(f'<div class="mx-u"><b>⭐ Super 4</b><small>conseillé</small>{pastille(s4)}</div>')
        else:
            lignes.append('<div class="mx-u"><b>⚠️ Super 4</b><small>risqué aujourd\'hui : '
                          'les 2 premiers ne sont pas nettement devant</small></div>')
    if not lignes:
        return
    st.markdown(f'<div class="ck-mix"><div class="mx-t">💡 Conseil petite course <small>{n} partants</small></div>'
                f'{"".join(lignes)}</div>', unsafe_allow_html=True)
    with st.expander("ℹ️ Pourquoi ces paris sur une petite course — clique pour lire"):
        st.markdown("- Avec peu de partants, **les favoris gagnent plus souvent** : plus facile à trouver, "
                    "mais **le gain est souvent petit**.\n"
                    "- Les paris les plus adaptés : **Couplé** (les 2 premiers) et **Trio** (les 3 premiers, "
                    "peu importe l'ordre).\n"
                    "- Le **Super 4** (ordre exact) n'est conseillé que si les **2 premiers de l'IA sont nettement "
                    "devant** les autres. C'est sur ce genre de course que l'ordre exact devient jouable.\n"
                    "- Note tes mises dans le **📒 Journal** pour voir si ces courses te rapportent plus que les Quintés.")


STYLES = ["👍 Logique", "⚖️ Équilibré", "😲 Surprises", "🎲 Hasard pondéré", "👪 Pair / Impair", "👴 Gaby"]
PARIS_STYLE = [("QUINTE", "Quinté+", "p_top5"), ("QUARTE", "Quarté+", "p_top4"),
               ("TIERCE", "Tiercé", "p_top3"), ("TRIO", "Trio", "p_top3")]


def tirage_pondere(sim: pd.DataFrame, nb: int, graine: int) -> list[int]:
    """🎲 Tirage au sort pondéré : les chevaux probables sortent plus souvent, un outsider peut apparaître."""
    nums = pd.to_numeric(sim["num"], errors="coerce").astype(int).to_numpy()
    poids = np.clip(pd.to_numeric(sim["p_top5"], errors="coerce").fillna(0).to_numpy(), 1e-3, None)
    rng = np.random.default_rng(graine)
    cles = np.log(poids) + rng.gumbel(size=len(poids))
    return [int(nums[i]) for i in np.argsort(-cles)[:nb]]



def chevaux_gaby(course: dict, partants: list[dict], sim: pd.DataFrame):
    """👴 Les chevaux de la méthode Gaby + l'ordre de tête. Sans presse ni Equidia collés : (ordre IA, [])."""
    actifs = set(pd.to_numeric(sim["num"], errors="coerce").dropna().astype(int))
    texte = st.session_state.get(f"cons_texte_{jour:%Y%m%d}_R{course.get('reunion')}C{course.get('course')}") or ""
    pronos = lire_pronos(texte)
    ref = lire_ref_gaby(texte)
    np_nums = {int(float(p["num"])) for p in partants if p.get("non_partant") and p.get("num") is not None}
    cites = {n for _, ns in pronos for n in ns} | set(ref[1] if ref else [])
    if not (pronos or ref) or not cites <= actifs | np_nums:       # rien de collé, ou une autre course
        return ordre_par(sim, "p_top5"), [], False
    pronos = [(src, [n for n in ns if n in actifs]) for src, ns in pronos]
    cons = calculer_consensus(pronos) if pronos else None
    gdf, _origine = methode_gaby(ref, cons, partants)
    gaby = [int(n) for n in gdf["num"]]
    ordre, _nb = consensus_course(course, partants, sim)
    return (ordre or ordre_par(sim, "p_top5")), gaby, True

def tickets_par_style(course: dict, partants: list[dict], sim: pd.DataFrame, style: str, graine: int = 0):
    """Les tickets Quinté+ / Quarté+ / Tiercé (ou Trio) pour un style donné."""
    paris_dispo = set(course.get("paris") or [])
    paris = [(c, nom, crit) for c, nom, crit in PARIS_STYLE if (not paris_dispo or c in paris_dispo)]
    if any(c == "TIERCE" for c, _n, _c in paris):
        paris = [x for x in paris if x[0] != "TRIO"]          # Tiercé et Trio : on garde le Tiercé
    out = {}
    if style == STYLES[1]:
        bases, complement, _v, _e = calcul_mix(partants, sim, course)
        tete = bases + complement
    elif style == STYLES[2]:
        ordre, caches, _s, _g = chevaux_caches(course, partants, sim)
        caches_t = tickets_caches(ordre, caches)
    elif style == STYLES[4]:
        sel = selection_musique(partants)
        frere = dict(composer(sel)["strict"]) if len(sel) >= 4 else {}
        q5 = frere.get("Quinté+") or []
        frere_t = {"Quinté+": q5, "Quarté+": q5[:4], "Tiercé": frere.get("Tiercé") or [],
                   "Trio": frere.get("Tiercé") or []}
    elif style == STYLES[5]:
        ordre_g, gaby, _presse = chevaux_gaby(course, partants, sim)
        gaby_t = tickets_caches(ordre_g, gaby, COMPO_GABY)
        if gaby:
            gaby_t.setdefault("Trio", (ordre_g[:2] + gaby[:1])[:3])
    for _c, nom, crit in paris:
        nb = PARIS[nom][0]
        if len(sim) <= nb:
            continue
        if style == STYLES[0]:
            nums = ordre_par(sim, crit)[:nb]
        elif style == STYLES[1]:
            nums = tete[:nb] if len(tete) >= nb else []
        elif style == STYLES[2]:
            nums = caches_t.get(nom) or tickets_caches(ordre, caches[:1]).get(nom, [])
            if nom == "Trio" and not nums:
                nums = (ordre[:2] + caches[:1])[:3] if caches else []
        elif style == STYLES[3]:
            nums = tirage_pondere(sim, nb, graine)
        elif style == STYLES[4]:
            nums = frere_t.get(nom, [])
        else:
            nums = gaby_t.get(nom, [])
        if len(nums) == nb:
            out[nom] = nums
    return out


def ticket_styles(course: dict, partants: list[dict], sim: pd.DataFrame):
    """🎟️ Mon ticket : un seul ticket, 6 styles au choix."""
    cle = f"R{course.get('reunion')}C{course.get('course')}"
    st.markdown('<div class="ck-h2">🎟️ Mon ticket <span class="ck-par">choisis ton style</span></div>',
                unsafe_allow_html=True)
    style = st.radio("Style", STYLES, horizontal=True, key=f"style_{cle}", label_visibility="collapsed")
    graine = st.session_state.setdefault(f"graine_{cle}", 1)
    try:
        tickets = tickets_par_style(course, partants, sim, style, graine)
        logique = tickets_par_style(course, partants, sim, STYLES[0])
    except Exception:  # noqa: BLE001
        tickets, logique = {}, {}
    if not tickets:
        st.caption("👴 Méthode Gaby : colle le pronostic d'Equidia (ligne « Gaby: 3 2 14 … ») ou la presse "
                   "dans 🗳️ Consensus, et actualise les cotes : elle a besoin de savoir qui est oublié." if style == STYLES[5]
                   else "Pas de ticket possible avec ce style pour cette course.")
        return
    lignes = []
    for nom, nums in tickets.items():
        base = set(logique.get(nom, []))
        pastilles = "".join(
            f'<span class="ck-num" style="{"box-shadow:0 0 0 3px #FFD166;" if n not in base else ""}">{n}</span>'
            for n in nums)
        prix = f"{PARIS[nom][1]:.2f}".replace(".00", "").replace(".", ",")
        lignes.append(f'<div class="mx-u"><b>{nom}</b><small>{prix} €</small>{pastilles}</div>')
    explications = {
        STYLES[0]: "Les chevaux les plus probables pour chaque pari (10 000 courses simulées).",
        STYLES[1]: "Les 2 bases + les chevaux qui ont le plus de signes (le 🧩 Mix).",
        STYLES[2]: "Les chevaux sûrs en tête + les chevaux cachés à l'arrière (🎯 📈 💎 💸).",
        STYLES[3]: "Un tirage au sort pondéré : les probables sortent plus souvent, mais un outsider peut "
                   "apparaître. Pas meilleur en moyenne : sert à varier tes pièges.",
        STYLES[4]: "La méthode du grand frère : les 8 meilleures musiques, puis le groupe pair ou impair "
                   "le plus nombreux (version stricte).",
        STYLES[5]: "La méthode Gaby : les chevaux sûrs en tête, puis les 3 chevaux que la liste Equidia (ou la presse) ne cite "
                   "pas et qui ont les plus petites cotes (l'argent arrive dessus).",
    }
    st.markdown(f'<div class="ck-mix"><div class="mx-s">{explications[style]}</div>{"".join(lignes)}'
                '<div class="mx-leg">Entourés en jaune : les chevaux qui ne sont pas dans le ticket 👍 Logique.</div>'
                '</div>', unsafe_allow_html=True)
    if style == STYLES[4]:                       # 🔄 le 6e cheval du groupe pair/impair
        try:
            sel = selection_musique(partants)
            groupe = filtre_parite(sel)
        except Exception:  # noqa: BLE001
            groupe = []
        q5 = tickets.get("Quinté+") or []
        if len(groupe) >= 6 and len(q5) == 5:
            parite = "pair" if groupe[0] % 2 == 0 else "impair"
            st.markdown(f'<div class="ck-mix"><div class="mx-s">🔄 <b>Remplaçant : '
                        f'<span class="ck-num" style="box-shadow:0 0 0 3px #FFD166;">{groupe[5]}</span></b> '
                        f'— le 6e cheval du groupe {parite}. Tu peux l\'échanger contre le '
                        f'<b>{q5[4]}</b> (5e du Quinté) si ton instinct te le dit.</div></div>',
                        unsafe_allow_html=True)
    if style == STYLES[3]:
        def nouveau():
            st.session_state[f"graine_{cle}"] = st.session_state.get(f"graine_{cle}", 1) + 1
        st.button("🎲 Nouveau tirage", key=f"tirage_{cle}", on_click=nouveau)

def ticket_kamusona_mix(course: dict, partants: list[dict], sim: pd.DataFrame):
    """🧩 2 bases de l'IA (sa force : les deux premiers) + un complément choisi par plusieurs méthodes d'accord."""
    bases, complement, votes, avec_experts = calcul_mix(partants, sim, course)
    if len(complement) < 3:
        return

    pastille = lambda n, gold=False: (f'<span class="ck-num" style="{"box-shadow:0 0 0 3px #FFD166;" if gold else ""}">{n}</span>')
    lignes = "".join(f'<div class="mx-l">{pastille(n)}<span>{" ".join(votes[n])}</span></div>' for n in complement)
    paris_dispo = set(course.get("paris") or [])
    unitaires = []                                        # tickets unitaires : bases + meilleurs AVEC
    for cle, pari in (("QUINTE", "Quinté+"), ("QUARTE", "Quarté+"), ("TIERCE", "Tiercé"), ("TRIO", "Trio")):
        if paris_dispo and cle not in paris_dispo:
            continue
        nb, prix = PARIS[pari]
        nums = (bases + complement)[:nb]
        if len(nums) == nb:
            prix_txt = (f"{prix:.0f}" if float(prix).is_integer() else f"{prix:.2f}").replace(".", ",")
            unitaires.append(f'<div class="mx-u"><b>{pari}</b> <small>{prix_txt} €</small>'
                             f'{"".join(pastille(n) for n in nums)}</div>')
    st.markdown(
        '<div class="ck-mix"><div class="mx-t">🧩 Ticket Kamusona mix <small>champ réduit</small></div>'
        + ('<div class="mx-s"><b>Bases : IA + experts d\'accord</b> (pronos collés dans le consensus) '
           '+ les chevaux choisis par plusieurs méthodes pour l\'arrière.</div>' if avec_experts else
           '<div class="mx-s">Les 2 bases de l\'IA (sa force : les deux premiers) + les chevaux choisis par '
           'plusieurs méthodes pour l\'arrière. <b>Colle les pronos dans 🗳️ Consensus</b> pour ajouter '
           'l\'avis des experts.</div>')
        + f'<div class="mx-b"><span class="mx-k">BASES</span>{"".join(pastille(n, True) for n in bases)}</div>'
        f'<div class="mx-k">AVEC</div><div class="mx-c">{lignes}</div>'
        + (f'<div class="mx-p">🎟️ <b>Tickets unitaires conseillés</b> (mise de base) :{"".join(unitaires)}</div>'
           if unitaires else "")
        + '<div class="mx-leg">🤖 IA · 🗳️ experts · 💎 outsider prometteur · 💰 cote intéressante · 🎯 chasseur de places (3e-5e) · 📈 en progression · 💸 cote en forte baisse · 👪 méthode du grand frère — '
          'plus il y a de signes, plus les méthodes sont d\'accord.</div></div>',
        unsafe_allow_html=True)


def bouton_ia(course: dict, sim: pd.DataFrame):
    """🤖 Pronostic IA Kamusona : une fiche rédigée en un clic."""
    cle = f"ia_{course.get('reunion')}_{course.get('course')}_{course.get('nom')}"

    def basculer():
        st.session_state[cle] = not st.session_state.get(cle, False)

    ouvert = st.session_state.get(cle, False)
    st.button("✖ Fermer le pronostic IA" if ouvert else "🤖 Pronostic IA Kamusona  ▾",
              key=f"btn_{cle}", type="primary", on_click=basculer)
    if not ouvert:
        return
    consensus = None
    pronos = lire_pronos(st.session_state.get(f"cons_texte_{jour:%Y%m%d}_R{course.get('reunion')}C{course.get('course')}") or "")
    nums_course = set(pd.to_numeric(sim["num"], errors="coerce").dropna().astype(int))
    if pronos:
        cites = {n for _, ns in pronos for n in ns}
        if cites and cites <= nums_course:                       # les pronostics collés concernent bien cette course
            consensus = calculer_consensus(pronos)
    fiche, resume = rediger(course, sim, consensus)
    with st.container(border=True):
        st.markdown(fiche)
        with st.expander("📋 Copier le résumé (pour l'envoyer ou le garder)"):
            st.code(resume, language=None)
        st.button("✖ Fermer le pronostic IA", key=f"btn_bas_{cle}", on_click=basculer)



def plie(titre: str, cle: str) -> bool:
    """v48 : section repliée (doublon de 🎟️ Mon ticket) — on l'ouvre d'un clic."""
    return st.toggle(f"{titre} — clique pour voir", value=False, key=f"plie_{cle}")

def afficher_analyse(course: dict, partants: list[dict], poids: dict, poids_marche: float):
    """Calcule les scores, simule la course et affiche tickets + chevaux prometteurs."""
    if sum(poids.values()) == 0:
        st.warning("Mets au moins un critère au-dessus de 0 dans les réglages.")
        return
    non_partants = [p for p in partants if p.get("non_partant")]
    if non_partants:
        noms = " · ".join(f"N°{num_txt(p.get('num'))} {esc(p.get('nom'))}" for p in non_partants)
        st.markdown(f'<div class="ck-np">🚫 <b>Non-partant{"s" if len(non_partants) > 1 else ""} :</b> '
                    f'{noms}<br><small>Retiré{"s" if len(non_partants) > 1 else ""} du calcul et des tickets.'
                    f'</small></div>', unsafe_allow_html=True)
    sim = analyser(course, partants, poids, poids_marche)
    if sim.empty:
        st.warning("Pas de partants exploitables pour cette course.")
        return
    nb_partants = len(sim)

    # ----- 🤖 bouton Pronostic IA, en haut pour qu'on le voie tout de suite
    bouton_ia(course, sim)

    # ----- liste des partants (par numéro, comme au PMU)
    with st.expander(f"🐎 Les partants ({len(partants)}) — clique pour voir la liste"):
        base = pd.DataFrame(partants)
        for col in ["num", "nom", "jockey", "entraineur", "musique", "cote", "non_partant"]:
            if col not in base.columns:
                base[col] = None
        base["num"] = pd.to_numeric(base["num"], errors="coerce")
        notes = sim[["num", "score", "p_top5"]].copy()
        notes["num"] = pd.to_numeric(notes["num"], errors="coerce")
        liste = base.merge(notes, on="num", how="left").sort_values("num")
        liste["Statut"] = liste["non_partant"].map(lambda x: "🚫 NP" if x else "")
        liste["p_top5"] = (100 * liste["p_top5"]).round(0)
        st.dataframe(
            liste[["num", "nom", "Statut", "jockey", "entraineur", "musique", "cote", "score", "p_top5"]],
            hide_index=True, use_container_width=True,
            column_config={
                "num": st.column_config.NumberColumn("N°", format="%d"), "nom": "Cheval",
                "jockey": "Jockey/Driver", "entraineur": "Entraîneur", "musique": "Musique",
                "cote": st.column_config.NumberColumn("Cote", format="%.1f"),
                "score": st.column_config.NumberColumn("Note /100", format="%.0f"),
                "p_top5": st.column_config.NumberColumn("Top 5", format="%d %%"),
            },
        )

    # ----- la course choisie est mémorisée (Arrivées s'ouvre sur elle)
    st.session_state["course_jeu"] = {"course": course, "partants": partants, "sim": sim}
    archiver_pronostics(course, partants, sim)

    # ----- 🎟️ tickets de l'IA
    paris_dispo = set(course.get("paris") or [])
    tickets = [t for t in TICKETS if (not paris_dispo or t[0] in paris_dispo) and len(sim) >= t[2]]
    if tickets:
        st.markdown(f'<div class="ck-h2">🎟️ Ticket R{course.get("reunion")} C{course.get("course")} · '
                    f'{esc(course.get("nom") or "")}</div>', unsafe_allow_html=True)
        def cartes_html(liste):
            cartes = []
            for _cle, nom, nb, coul, regle, critere in liste:
                nums = "".join(f'<span class="ck-num">{n}</span>' for n in ordre_par(sim, critere)[:nb])
                cartes.append(f'<div class="ck-ticket" style="background:{coul}">'
                              f'<div class="n">{nom}</div><div class="e">{regle}</div>{nums}</div>')
            return f'<div class="ck-tickets">{"".join(cartes)}</div>'
        # v48 : 3 paris ouverts (Quinté/Quarté/Tiercé, ou Couplé/Trio/Super 4 en petite course), le reste replié
        voulus = ({"COUPLE", "TRIO", "SUPER_QUATRE"} if est_petite(nb_partants) else {"QUINTE", "QUARTE", "TIERCE"})
        ouverts = [t for t in tickets if t[0] in voulus] or tickets[:3]
        autres = [t for t in tickets if t not in ouverts]
        st.markdown(cartes_html(ouverts), unsafe_allow_html=True)
        st.caption(f"Résultat de {N_SIMULATIONS:,} courses simulées".replace(",", " ")
                   + " · numéros rangés du plus probable au moins probable.")
        if autres:
            with st.expander(f"➕ Autres paris IA ({', '.join(t[1] for t in autres)}) — clique pour voir"):
                st.markdown(cartes_html(autres), unsafe_allow_html=True)
    ticket_styles(course, partants, sim)          # v45 : un ticket, 6 styles
    conseil_petite_course(course, sim)

    # ----- v48 : les doublons de 🎟️ Mon ticket sont repliés
    cle = f"R{course.get('reunion')}C{course.get('course')}"
    if plie("🧩 Ticket Kamusona mix (= ⚖️ Équilibré)", f"mix_{cle}"):
        ticket_kamusona_mix(course, partants, sim)
    if plie("🔎 Tickets chevaux cachés (= 😲 Surprises)", f"caches_{cle}"):
        afficher_tickets_caches(course, partants, sim)
    if plie("👪 Méthode du grand frère en détail (= 👪 Pair / Impair)", f"frere_{cle}"):
        st.markdown('<div class="ck-h2">👪 Méthode du grand frère <span class="ck-par">pairs et impairs</span></div>',
                    unsafe_allow_html=True)
        if len(selection_musique(partants)) < 4:
            st.caption("Il faut au moins 4 chevaux avec une musique pour cette méthode.")
        else:
            _frere_contenu(partants)

    # ----- 🗳️ consensus + pronostics gardés
    bloc_consensus(course, partants)
    afficher_archives()

    # ----- outils (pliés)
    st.markdown('<div class="ck-h2">🧰 Pour aller plus loin</div>', unsafe_allow_html=True)
    calculateur_champ(course, sim)
    afficher_comparateurs(course, partants)

    # ----- chevaux prometteurs
    st.markdown('<div class="ck-h2">🎯 Chevaux prometteurs <span class="ck-par">selon l\'IA Kamusona</span></div>',
                    unsafe_allow_html=True)
    st.caption("Clique sur un cheval pour voir sa fiche complète. ⭐ base solide · 💎 outsider prometteur")
    for _, ch in sim.head(6).iterrows():
        score = float(ch["score"])
        badges = []
        if ch["profil"]:
            classe = {"Base solide": "v", "Outsider prometteur": "b", "Risque de faute": "r"}.get(ch["profil"], "")
            badges.append(f'<span class="ck-pill {classe}">{esc(ch["profil"])}</span>')
        if pd.notna(ch["value"]) and ch["value"] > 0.20:
            badges.append(f'<span class="ck-pill v">Value +{ch["value"]:.2f}</span>')
        for s in signaux(ch, course.get("discipline")):
            badges.append(f'<span class="ck-pill">{esc(s)}</span>')
        etoile = " ⭐" if ch["profil"] == "Base solide" else (" 💎" if ch["profil"] == "Outsider prometteur" else "")
        titre = (f"{esc(ch['rang'])}. N°{num_txt(ch['num'])} {ch['nom']}{etoile}  ·  {score:.0f}/100"
                 f"  ·  {pct(ch['p_top3'])} top 3")
        with st.expander(titre):
          st.markdown(
            f'<div class="ck-card ck-horse">'
            f'<div class="ck-hnum" style="background:{couleur_num(ch["num"])}">{num_txt(ch["num"])}</div>'
            f'<div class="ck-hbody"><b>{esc(ch["rang"])}. {esc(ch["nom"])}</b>'
            f'<div class="ck-sub">{esc(ch["jockey"]) or "—"} · entr. {esc(ch["entraineur"]) or "—"}</div>'
            f'<div class="ck-sub">Musique : {esc(ch["musique"]) or "—"} · Cote : {esc(ch["cote"]) or "—"}</div>'
            f'<div class="ck-probs"><span><b>{pct(ch["p_gagne"])}</b> gagne</span>'
            f'<span><b>{pct(ch["p_top3"])}</b> top 3</span><span><b>{pct(ch["p_top5"])}</b> top 5</span></div>'
            f'<div class="ck-bar"><span style="width:{max(0, min(100 * ch["p_top5"], 100)):.0f}%"></span></div>'
            f'<div>{"".join(badges)}</div>'
            f'<div class="ck-why">{esc(ch["pourquoi"])}</div></div>'
            f'<div class="ck-score">{score:.0f}<small>note /100</small></div></div>',
            unsafe_allow_html=True,
        )

    with st.expander("📊 Détail des calculs"):
        tab = sim[["rang", "num", "nom", "p_gagne", "p_top3", "p_top5", "score", "risque_faute",
                   "value", "cote", "musique", "jockey", "entraineur"]].copy()
        for c in ["p_gagne", "p_top3", "p_top5", "risque_faute"]:
            tab[c] = (100 * tab[c]).round(0)
        st.dataframe(
            tab, hide_index=True, use_container_width=True,
            column_config={
                "rang": "#", "num": "N°", "nom": "Cheval",
                "p_gagne": st.column_config.NumberColumn("Gagne", format="%d %%"),
                "p_top3": st.column_config.NumberColumn("Top 3", format="%d %%"),
                "p_top5": st.column_config.ProgressColumn("Top 5", min_value=0, max_value=100, format="%d %%"),
                "score": st.column_config.NumberColumn("Note", format="%.0f"),
                "risque_faute": st.column_config.NumberColumn("Faute", format="%d %%"),
                "value": st.column_config.NumberColumn("Value", format="%.2f"),
                "cote": "Cote", "musique": "Musique", "jockey": "Jockey/Driver", "entraineur": "Entraîneur",
            },
        )
        st.caption("Value = chance de gagner × cote − 1. Au-dessus de 0,20, le cheval paraît sous-coté "
                   "(indicatif : la cote bouge jusqu'au départ).")


# ---------------------------------------------------------------- réglages

aujourdhui = dt.datetime.now(ZoneInfo("Europe/Paris")).date()

with st.sidebar:
    st.header("⚙️ Réglages")
    jour = st.date_input("Date", value=aujourdhui, format="DD/MM/YYYY")
    if st.button("🔄 Actualiser les données", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    with st.expander("⚙️ Réglages — clique pour voir"):
        st.caption("Déjà bien réglé par défaut : n'y touche que si tu sais ce que tu fais.")
        st.markdown("**⚖️ Importance des critères**")
        poids = {
            "forme": st.slider("Forme récente", 0, 100, POIDS_PAR_DEFAUT["forme"]),
            "reussite": st.slider("Régularité (carrière)", 0, 100, POIDS_PAR_DEFAUT["reussite"]),
            "aptitude": st.slider("Aptitude à la discipline", 0, 100, POIDS_PAR_DEFAUT["aptitude"]),
            "gains": st.slider("Gains moyens", 0, 100, POIDS_PAR_DEFAUT["gains"]),
            "cote": 0,   # la cote est prise en compte une seule fois, dans « Simulation » ci-dessous
        }
        st.markdown("**🎲 Simulation**")
        poids_marche = st.slider("Poids de l'avis des parieurs (cote)", 0, 100, 50, step=5,
                                 help="0 = seulement le calcul technique · 100 = seulement la cote") / 100
        st.markdown("**🔔 Alerte sonore**")
        minutes_avant = st.select_slider("Prévenir avant le départ", options=[0, 5, 10, 15, 30],
                                         value=10, format_func=lambda m: f"{m} min" if m else "au départ")
        st.caption("Touche le bouton « 🔔 Alerte » du compte à rebours. L'appli doit rester ouverte à l'écran.")
        st.markdown("**🧪 Essai**")
        mode_demo = st.toggle("Mode démo (course fictive)", value=False)

st.markdown(
    f'<div class="ck-hero"><div class="t">🏇 {NOM_APP}</div>'
    f'<div class="s">{SOUS_TITRE}</div>'
    '<div class="s"><span class="ck-ia">🤖 IA incluse</span></div></div>',
    unsafe_allow_html=True,
)

JOURS_FR = ["LUNDI", "MARDI", "MERCREDI", "JEUDI", "VENDREDI", "SAMEDI", "DIMANCHE"]
MOIS_FR = ["JANVIER", "FÉVRIER", "MARS", "AVRIL", "MAI", "JUIN", "JUILLET", "AOÛT",
           "SEPTEMBRE", "OCTOBRE", "NOVEMBRE", "DÉCEMBRE"]


def date_fr(d: dt.date) -> str:
    return f"{JOURS_FR[d.weekday()]} {d.day}{'ER' if d.day == 1 else ''} {MOIS_FR[d.month - 1]} {d.year}"


# ----- bandeau date : toujours visible, au-dessus des onglets, suit la date choisie dans les réglages
if jour == aujourdhui:
    etat_jour = '<span class="ck-jour-tag">AUJOURD\'HUI</span>'
elif jour < aujourdhui:
    etat_jour = '<span class="ck-jour-tag passe">JOUR PASSÉ</span>'
else:
    etat_jour = '<span class="ck-jour-tag futur">À VENIR</span>'
st.markdown(f'<div class="ck-jour">📅 {date_fr(jour)} {etat_jour}</div>', unsafe_allow_html=True)

onglet_jour, onglet_arrivees, onglet_perso, onglet_bilan, onglet_strategie = st.tabs(
    ["🏇 Courses du jour", "🏁 Arrivées", "📋 Course hors PMU", "📊 Bilan", "📖 Stratégie"])

# ================================================================ onglet 1 : courses du jour


SYNONYMES = {"chile": "chili", "usa": "etats unis", "uk": "grande bretagne", "angleterre": "grande bretagne",
             "australia": "australie", "germany": "allemagne", "sweden": "suede"}


def sans_accents(t) -> str:
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def chercher_courses(courses: list[dict], texte: str) -> list[dict]:
    """Trouve une course par « R5C12 », « R5 C12 », hippodrome, pays ou nom du prix."""
    t = sans_accents(texte)
    m = re.search(r"r\s*(\d+)\s*c\s*(\d+)", t)
    if m:
        r, c = int(m.group(1)), int(m.group(2))
        return [x for x in courses if str(x["reunion"]) == str(r) and str(x["course"]) == str(c)]
    mots = [SYNONYMES.get(m_, m_) for m_ in t.split() if m_]
    trouvees = []
    for x in courses:
        botte = sans_accents(f"{x['hippodrome']} {x['nom']} {x['pays_nom']} {x['pays']} {x['discipline']}")
        if all(mot in botte for mot in mots):
            trouvees.append(x)
    return trouvees


def ouvrir_vue(vue):
    st.session_state["vue_course"] = vue
    st.session_state["remonter"] = True


def remonter_en_haut():
    """Après un clic, on remonte en haut de la page (sinon on reste au milieu de la liste)."""
    if st.session_state.pop("remonter", False):
        components.html("""<script>
        try{const d=window.parent.document;
            (d.querySelector('[data-testid="stMain"]')||d.querySelector('section.main')||d.documentElement).scrollTo(0,0);
            window.parent.scrollTo(0,0);}catch(e){}
        </script>""", height=0)


def carte_liste(c: dict, jour: dt.date, id_suivante: str | None) -> str:
    """Une course dans la liste, façon PMU : R/C, hippodrome, prix, discipline · distance · partants, heure."""
    cid = id_course(c)
    maintenant = dt.datetime.now(PARIS_TZ)
    depart = depart_de(c, jour)
    if c["terminee"] or c.get("arrivee"):
        arr = "-".join(map(str, (c.get("arrivee") or [])[:3]))
        statut = f"✓ {arr}" if arr else "✓ Terminée"
    elif depart and jour == aujourdhui and depart <= maintenant:
        statut = '<span class="live">🔴 En cours</span>'
    elif depart and jour == aujourdhui and depart - maintenant <= dt.timedelta(hours=1):
        mins = int((depart - maintenant).total_seconds() // 60)
        statut = f'<span class="cd">⏱ {mins} min</span>'
    else:
        statut = esc(c["heure"])
    if c["quinte"]:
        statut += '<span class="q">⭐ QUINTÉ+</span>'
    details = " - ".join(x for x in (c.get("discipline"), f"{c['distance']}m" if c.get("distance") else "",
                                      f"{c['partants']} partants" if c.get("partants") else "") if x)
    classes = "ck-lc" + (" next" if cid == id_suivante else "") + (" quinte" if c["quinte"] else "")
    return (f'<div class="{classes}"><div class="ck-lc-rc"><span>R{c["reunion"]}</span><span>C{c["course"]}</span></div>'
            f'<div class="ck-lc-b"><div class="h">{c["drapeau"]} {esc(c["hippodrome"])}</div>'
            f'<div class="n">{esc(c["nom"])}</div><div class="s">{esc(details)}'
            + (' <span class="ck-pc">🟢 Petite course</span>' if est_petite(c.get("partants")) else "")
            + f'</div></div><div class="ck-lc-t">{statut}</div></div>')


def bloc_carte_cliquable(c: dict, jour: dt.date, id_suivante: str | None):
    """Toute la carte est cliquable (un bouton invisible la recouvre)."""
    cid = id_course(c)
    try:
        boite = st.container(key=f"carte_{cid}")
    except TypeError:                       # très vieux Streamlit : bouton visible sous la carte
        boite = st.container()
    with boite:
        st.markdown(carte_liste(c, jour, id_suivante), unsafe_allow_html=True)
        st.button(f"👇 Ouvrir R{c['reunion']} C{c['course']} · {c['nom']}", key=f"ouvrir_{cid}",
                  on_click=ouvrir_vue, args=(cid,), use_container_width=True)


def page_de_course(course: dict):
    """La page d'une course : ruban, tickets, méthode du frère, consensus, outils."""
    st.button("← Retour aux courses", key="retour_liste", on_click=ouvrir_vue, args=(None,))
    try:
        partants = charger_partants(jour, course["reunion"], course["course"])
    except pmu.PMUError as err:
        st.error(f"Partants indisponibles : {err}")
        return
    nb_np = sum(1 for p in partants if p.get("non_partant"))
    carte = dict(course)
    if partants:
        carte["partants"], carte["np"] = len(partants) - nb_np, nb_np
    carte_quinte(carte, jour, minutes_avant)
    st.caption(f"📅 {date_fr(jour).capitalize()}")
    if not course["france"]:
        st.caption("🌍 Course étrangère : les chevaux ont souvent moins d'historique, le score est moins fiable.")
    afficher_analyse(course, partants, poids, poids_marche)
    st.button("← Retour aux courses", key="retour_liste_bas", on_click=ouvrir_vue, args=(None,))


def onglet_courses_du_jour():
    remonter_en_haut()
    if mode_demo:
        st.info("Mode démo : course et chevaux inventés, pour tester l'appli.")
        course = norm_course(COURSE_DEMO)
        carte_quinte(course, jour, minutes_avant)
        afficher_analyse(course, partants_demo(), poids, poids_marche)
        return

    vue = st.session_state.get("vue_course")
    if vue == "STRATEGIE":
        st.button("← Retour aux courses", key="retour_strat", on_click=ouvrir_vue, args=(None,))
        page_strategie()
        return

    try:
        courses = charger_courses_v3(jour)
    except pmu.PMUError as err:
        st.error(f"{err}\n\nRéessaie plus tard, active le **mode démo** dans les réglages, "
                 "ou utilise l'onglet **📋 Course hors PMU**.")
        return
    if not courses:
        st.warning("Aucune course trouvée pour cette date.")
        return
    par_id_tout = {id_course(c): c for c in courses}

    # ----- une course ouverte : sa page complète
    if vue and vue in par_id_tout:
        page_de_course(par_id_tout[vue])
        return

    # ----- écran d'accueil : gros bouton Quinté+, titre, stratégie, liste des courses
    quinte_du_jour = next((c for c in courses if c["quinte"]), None)
    if quinte_du_jour:
        st.button(f"⭐ Quinté+ du jour · {quinte_du_jour['heure']} · {quinte_du_jour['hippodrome']}",
                  key="btn_quinte", type="primary", use_container_width=True,
                  on_click=ouvrir_vue, args=(id_course(quinte_du_jour),))
    st.markdown('<div class="ck-jtitre">Courses du jour</div>', unsafe_allow_html=True)

    nb_fr = sum(1 for c in courses if c["france"])
    nb_etr = len(courses) - nb_fr
    filtres = {
        f"🇫🇷 France ({nb_fr})": [c for c in courses if c["france"]],
        f"🌍 Étranger ({nb_etr})": [c for c in courses if not c["france"]],
        f"📋 Toutes ({len(courses)})": courses,
    }
    f1, f2 = st.columns([5, 2])
    choix = f1.radio("Courses", list(filtres), horizontal=True, label_visibility="collapsed",
                     key="filtre_liste")
    recherche = f2.text_input("Recherche", key="recherche", label_visibility="collapsed",
                              placeholder="🔎 R4C9, Vincennes…")
    liste = chercher_courses(courses, recherche) if recherche.strip() else filtres[choix]
    if recherche.strip() and not liste:
        st.warning(f"« {recherche} » n'est pas au programme du PMU aujourd'hui. Essaie le nom de l'hippodrome, "
                   "ou colle les partants dans 📋 Course hors PMU.")
        return

    # courses à venir d'abord (dans l'ordre de départ), puis les courses terminées
    a_venir = [c for c in liste if not (c["terminee"] or c.get("arrivee"))]
    finies = [c for c in liste if c["terminee"] or c.get("arrivee")]
    cle_tri = lambda c: depart_de(c, jour) or dt.datetime.max.replace(tzinfo=PARIS_TZ)
    a_venir.sort(key=cle_tri)
    finies.sort(key=cle_tri, reverse=True)
    suivante = prochaines(a_venir, jour, 1) if jour == aujourdhui else []
    id_suivante = id_course(suivante[0]) if suivante else None
    st.markdown(f'<div class="ck-touch">👇 Touche une course pour voir les tickets suggérés par l\'IA Kamusona'
                f'<small>{len(a_venir)} à venir · {len(finies)} terminée(s)</small></div>', unsafe_allow_html=True)
    for c in a_venir:
        bloc_carte_cliquable(c, jour, id_suivante)
    if finies:
        with st.expander(f"✓ Courses terminées ({len(finies)}) — clique pour voir"):
            for c in finies:
                bloc_carte_cliquable(c, jour, None)


# ================================================================ onglet : arrivées + favoris / outsiders / tocards

def _liste(nums: list[int], gagnants: list[int] | None = None) -> str:
    gagnants = set(gagnants or [])
    return " · ".join(f"✅{n}" if n in gagnants else str(n) for n in nums) or "—"


def page_arrivees():
    with st.expander("ℹ️ À quoi sert cet onglet — clique pour lire"):
        st.markdown("Toutes les courses du jour : **l'arrivée** quand la course est finie, et pour chaque course "
                    "les **favoris**, **outsiders** et **tocards** choisis par **l'IA Kamusona**. "
                    "✅ = le cheval a fini dans les 3 premiers.\n\n"
                    "Favoris = les cotes les plus basses · Outsiders = cote de 8 à 30, les mieux notés par le moteur · "
                    "Tocards = cote de 30 et plus, les mieux notés par le moteur.")
    if mode_demo:
        st.info("Désactive le mode démo pour voir les vraies courses.")
        return
    try:
        courses = charger_courses_v3(jour)
    except pmu.PMUError as e:
        st.error(f"Programme indisponible : {e}")
        return

    c1, c2 = st.columns(2)
    zone = c1.radio("Courses", ["🇫🇷 France", "🌍 Étranger", "📋 Toutes"], horizontal=True, key="arr_zone")
    nb = c2.select_slider("Chevaux par groupe", [2, 3], value=3, key="arr_nb")
    if zone.startswith("🇫🇷"):
        courses = [c for c in courses if c["france"]]
    elif zone.startswith("🌍"):
        courses = [c for c in courses if not c["france"]]
    if not courses:
        st.info("Aucune course pour ce choix.")
        return

    finies = [c for c in courses if c["arrivee"]]
    st.markdown(f"**{len(courses)} courses** · {len(finies)} terminée(s) · {len(courses) - len(finies)} à venir")

    cle = ("arr", jour.isoformat(), zone, nb, tuple(sorted(poids.items())), poids_marche)
    if st.button("📥 Calculer favoris, outsiders et tocards", key="arr_go"):
        lignes, barre = [], st.progress(0.0, text="Analyse des courses…")
        for i, c in enumerate(courses, start=1):
            choix = {"favoris": [], "outsiders": [], "tocards": [], "sans_cote": True}
            try:
                partants = charger_partants(jour, c["reunion"], c["course"])
                if partants and sum(poids.values()) > 0:
                    choix = choisir(analyser(c, partants, poids, poids_marche), nb, nb, nb)
            except pmu.PMUError:
                pass
            lignes.append({"course": c, "choix": choix})
            barre.progress(i / len(courses), text=f"Analyse des courses… {i}/{len(courses)}")
        barre.empty()
        st.session_state["arr_resultats"] = (cle, lignes)

    memo = st.session_state.get("arr_resultats")
    lignes = memo[1] if memo and memo[0] == cle else [{"course": c, "choix": None} for c in courses]

    tableau, stats = [], {"favoris": 0, "outsiders": 0, "tocards": 0, "n": 0}
    for l in lignes:
        c, choix = l["course"], l["choix"]
        arr = [int(n) for n in (c["arrivee"] or [])]
        ok = controle(choix, arr) if (choix and arr) else {}
        if choix and arr:
            stats["n"] += 1
            for g in ("favoris", "outsiders", "tocards"):
                stats[g] += bool(ok[g])
        ligne = {
            "Heure": c["heure"], "Course": f"{c['drapeau']} R{c['reunion']}C{c['course']} · {c['hippodrome']}",
            "Type": ("⭐ " if c["quinte"] else "") + (c.get("discipline") or ""),
            "Arrivée": " - ".join(map(str, arr[:5])) if arr else "à venir",
        }
        if choix:
            ligne["Favoris"] = _liste(choix["favoris"], ok.get("favoris"))
            ligne["Outsiders"] = _liste(choix["outsiders"], ok.get("outsiders"))
            ligne["Tocards"] = _liste(choix["tocards"], ok.get("tocards"))
            if choix.get("sans_cote"):
                ligne["Type"] += " · sans cote"
        tableau.append(ligne)

    if stats["n"]:
        st.markdown('<div class="ck-h2">📈 Bilan du jour <span class="ck-par">par l\'IA Kamusona</span></div>',
                    unsafe_allow_html=True)
        m1, m2, m3 = st.columns(3)
        m1.metric("Un favori dans les 3", f"{100 * stats['favoris'] / stats['n']:.0f} %")
        m2.metric("Un outsider dans les 3", f"{100 * stats['outsiders'] / stats['n']:.0f} %")
        m3.metric("Un tocard dans les 3", f"{100 * stats['tocards'] / stats['n']:.0f} %")
        st.caption(f"Sur {stats['n']} course(s) terminée(s).")
    elif not memo or memo[0] != cle:
        st.caption("Clique sur 📥 pour ajouter les favoris, outsiders et tocards de chaque course.")

    with st.expander(f"📋 Les {len(courses)} courses : arrivées, favoris, outsiders, tocards — clique pour voir"):
        st.dataframe(pd.DataFrame(tableau), hide_index=True, use_container_width=True)
    detail_course(courses)
    afficher_journal(courses)



def selections_ia(course: dict, partants: list[dict]) -> list[tuple[str, list[int], int | None]]:
    """Deux avis du moteur : 1 = avec la cote (réglages du menu), 2 = technique seul (sans la cote).
    Renvoie (nom, chevaux, remplaçant) pour Quinté, Tiercé et Couplé."""
    if not partants or sum(poids.values()) == 0:
        return []
    sim1 = analyser(course, partants, poids, poids_marche)
    poids2 = {**poids, "cote": 0}
    sim2 = analyser(course, partants, poids2 if sum(poids2.values()) else poids, 0.0)
    if sim1.empty:
        return []
    res = []
    for i, sim in ((1, sim1), (2, sim2)):
        q, t, d = ordre_par(sim, "p_top5"), ordre_par(sim, "p_top3"), ordre_par(sim, "p_top2")
        res += [(f"Groupe {i} (Quinté)", q[:5], q[5] if len(q) > 5 else None),
                (f"Tiercé {i}", t[:3], t[3] if len(t) > 3 else None),
                (f"Couplé {i}", d[:2], d[2] if len(d) > 2 else None)]
    ordre = {"Groupe 1 (Quinté)": 0, "Groupe 2 (Quinté)": 1, "Tiercé 1": 2, "Tiercé 2": 3, "Couplé 1": 4, "Couplé 2": 5}
    return sorted(res, key=lambda r: ordre[r[0]])


EXEMPLE_SELECTIONS = "Groupe 1 : 9 3 4 12 5\nGroupe 2 : 4 9 12 3 13\nTiercé 1 : 9 3 4\nTiercé 2 : 4 9 12\nMon ticket : 4 9 6 14 12 3 5"


def detail_course(courses: list[dict]):
    """Arrivée officielle d'une course, contrôle de tes sélections et cumul de ton test."""
    st.markdown('<div class="ck-h2">🔍 Une course en détail <span class="ck-par">contrôle de tes sélections</span></div>',
                unsafe_allow_html=True)
    choix = [libelle(c) for c in courses]
    # par défaut : la course choisie dans 🏇 Courses du jour (sinon le Quinté+), et on la suit quand elle change
    jeu = st.session_state.get("course_jeu")
    choisie = libelle(jeu["course"]) if jeu else None
    if choisie in choix and st.session_state.get("det_suivi") != choisie:
        st.session_state["det_course"] = choisie
        st.session_state["det_suivi"] = choisie
    if st.session_state.get("det_course") not in choix:
        st.session_state["det_course"] = choix[next((i for i, c in enumerate(courses) if c["quinte"]), 0)]
    sel = st.selectbox("Course", choix, key="det_course",
                       help="Par défaut, la course choisie dans 🏇 Courses du jour. Tu peux en choisir une autre ici.")
    c = courses[choix.index(sel)]
    try:
        partants = charger_partants(jour, c["reunion"], c["course"])
    except pmu.PMUError:
        partants = []
        st.warning("Partants indisponibles pour cette course.")
    par_num = {int(float(p["num"])): p for p in partants if p.get("num") is not None}

    manuel = st.text_input("Arrivée à la main (si le PMU ne répond pas)", key="det_manuel",
                           placeholder="ex. 9 4 12 3 5")
    arrivee = [int(n) for n in re.findall(r"\d+", manuel)] if manuel.strip() else [int(n) for n in (c["arrivee"] or [])]

    if arrivee:
        st.markdown('<div class="ck-tickets"><div class="ck-ticket" style="background:#1E7B3A">'
                    '<div class="n">🏁 Arrivée</div><div class="e">dans l\'ordre</div>'
                    + "".join(f'<span class="ck-num">{n}</span>' for n in arrivee[:5]) + '</div></div>',
                    unsafe_allow_html=True)
    else:
        st.info("Course pas encore courue : l'arrivée s'affichera ici après la course.")

    if par_num:
        lignes = []
        for n, p in par_num.items():
            statut = statut_cheval(n, arrivee, p) if arrivee else ("Non-partant" if p.get("non_partant") else "—")
            rang = arrivee.index(n) + 1 if n in arrivee else 99
            lignes.append({"Place": statut, "N°": n, "Cheval": p.get("nom"), "Jockey/Driver": p.get("jockey"),
                           "Cote": p.get("cote"), "_tri": rang if rang < 99 else 50 + n})
        with st.expander(f"🐎 Les partants et leur place ({len(lignes)}) — clique pour voir"):
            st.dataframe(pd.DataFrame(lignes).sort_values("_tri").drop(columns="_tri"),
                         hide_index=True, use_container_width=True,
                         column_config={"N°": st.column_config.NumberColumn(format="%d")})

    # ----- sélections proposées automatiquement par l'IA
    ia = selections_ia(c, partants)
    if ia:
        st.markdown('<div class="ck-h2">🤖 Sélections proposées <span class="ck-par">par l\'IA Kamusona</span></div>',
                    unsafe_allow_html=True)
        couleurs = [ROUGE, BLEU, VERT, "#5B2C83", "#E07A1F", BLEU_FONCE]
        cartes = []
        for (nom, nums, rempl), coul in zip(ia, couleurs):
            pastilles = "".join(f'<span class="ck-num">{n}</span>' for n in nums)
            rem = f"remplaçant : {rempl}" if rempl else "&nbsp;"
            cartes.append(f'<div class="ck-ticket" style="background:{coul}"><div class="n">{nom}</div>'
                          f'<div class="e">{rem}</div>{pastilles}</div>')
        st.markdown(f'<div class="ck-tickets">{"".join(cartes)}</div>', unsafe_allow_html=True)
        with st.expander("ℹ️ C'est quoi, les sélections proposées ? — clique pour lire"):
            st.markdown("Ce sont les choix de l'IA Kamusona pour **cette** course, gardés ici pour les comparer "
                        "avec l'arrivée et suivre ses résultats (💾).\n\n"
                        "- **Groupe 1, Tiercé 1, Couplé 1** : avec la cote.\n"
                        "- **Groupe 2, Tiercé 2, Couplé 2** : technique seul, sans la cote.\n"
                        "- **Remplaçant** : le cheval suivant, à prendre si un cheval ne court pas.")

    texte = st.text_area("Tes propres sélections à comparer (facultatif, une par ligne)", height=110, key="det_sel",
                         placeholder="ex. Mon ticket : 4 9 6 14 12 3 5",
                         help="Seulement si tu veux comparer aussi tes propres choix. Nom : numéros dans ton ordre.")
    archive = st.session_state.get("archives", {}).get(f"{jour:%d/%m/%Y} R{c['reunion']}C{c['course']}")
    if archive:
        st.info(f"📌 Pronostics gardés à **{archive['heure_capture']}** "
                + ("(avant le départ ✅)" if archive["avant_depart"] else "(⚠️ après le départ)")
                + " : ils sont comparés à l'arrivée sans recalcul (lignes 📌).")
    # sans 📌 : on recalcule aussi le Mix et la méthode du frère (marqués 🔁, données d'après course)
    extra = []
    if not archive and partants:
        try:
            sim_c = analyser(c, [p for p in partants if not p.get("non_partant")], poids, poids_marche)
            b_, comp_, _v, _e = calcul_mix(partants, sim_c, c) if not sim_c.empty else ([], [], {}, False)
            if len(comp_) >= 3:
                extra.append(("🔁 🧩 Mix (bases + avec)", b_ + comp_))
        except Exception:  # noqa: BLE001 — ne jamais bloquer l'onglet Arrivées
            pass
        sel_f = selection_musique(partants)
        if len(sel_f) > 5:
            for version in ("strict", "mixte"):
                q = dict(composer(sel_f)[version]).get("Quinté+")
                if q:
                    extra.append((f"🔁 👪 Frère {version} (Quinté+)", q))
    selections = ([(f"📌 {nom}", nums) for nom, nums in archive["tickets"].items()] if archive else []) \
        + [(f"🤖 {nom}", nums) for nom, nums, _ in ia] + extra \
        + [(f"👤 {n}", nums) for n, nums in lire_pronos(texte)]
    if not (selections and arrivee):
        return

    resultats = []
    for nom, nums in selections:
        v = verifier_selection(nums, arrivee, par_num)
        resultats.append({"Sélection": nom, "Chevaux": " ".join(map(str, nums)),
                          "Bons": f"{v['dans_les_k']} / {len(nums)}", "Dans les 5": v["dans_les_5"],
                          "Résultat": v["verdict"], "Place de chaque cheval": v["places"],
                          "_k": len(nums), "_bons": v["dans_les_k"]})
    complets = sum(r["Résultat"].startswith("✅") for r in resultats)
    meilleur = max(resultats, key=lambda r: r["Dans les 5"]) if resultats else None
    if meilleur:
        st.markdown(f'<div class="ck-touch">🎯 Meilleure stratégie : <b>{esc(meilleur["Sélection"])}</b> — '
                    f'{meilleur["Dans les 5"]} cheval(aux) dans les 5 premiers'
                    f'<small>Objectif : 3 à 4 chevaux dans l\'arrivée · {complets} ticket(s) complet(s) sur {len(resultats)}</small></div>',
                    unsafe_allow_html=True)
    with st.expander(f"📊 Toutes les stratégies comparées à l'arrivée ({len(resultats)}) — clique pour voir"):
        st.dataframe(pd.DataFrame(resultats).drop(columns=["_k", "_bons"]), hide_index=True, use_container_width=True)

    histo = st.session_state.setdefault("historique_test", [])
    if st.button("💾 Enregistrer ce résultat", key="det_save"):
        cle_course = f"{jour:%d/%m/%Y} R{c['reunion']}C{c['course']}"
        histo[:] = [h for h in histo if h["Course"] != cle_course]      # pas de doublon si on réenregistre
        for r in resultats:
            histo.append({"Course": cle_course, "Hippodrome": c["hippodrome"], "Sélection": r["Sélection"],
                          "Chevaux": r["Chevaux"], "Arrivée": " ".join(map(str, arrivee[:5])),
                          "Nb chevaux": r["_k"], "Bons": r["_bons"], "Dans les 5": r["Dans les 5"],
                          "Complet": r["Résultat"].startswith("✅")})
        st.success("Résultat enregistré.")
    afficher_cumul(histo)



JEUX_JOURNAL = ["Quinté+", "Quarté+", "Tiercé", "Trio", "Couplé", "2 sur 4", "Multi", "Super 4", "Simple", "Autre"]


def afficher_journal(courses: list[dict]):
    """📒 Journal de mes mises : ce que j'ai vraiment joué et gagné, et mon bilan en euros."""
    journal = st.session_state.setdefault("journal_mises", [])
    clos_j = [j for j in journal if j.get("Gain (€)") is not None]       # les paris en attente ne comptent pas
    misé = sum(float(j["Mise (€)"]) for j in clos_j)
    gagné = sum(float(j["Gain (€)"]) for j in clos_j)
    titre = (f"📒 Journal de mes mises · bilan {gagné - misé:+.2f} €".replace(".", ",") if clos_j
             else "📒 Journal de mes mises — clique pour voir")
    with st.expander(titre):
        st.caption("Note ici ce que tu as **vraiment** joué. L'appli ne parie jamais à ta place.")
        jeu_c = st.session_state.get("course_jeu")
        choix = [f"{jour:%d/%m} R{c['reunion']}C{c['course']} · {c['hippodrome']}" for c in courses] or ["Autre course"]
        defaut = 0
        if jeu_c:
            cible = f"{jour:%d/%m} R{jeu_c['course'].get('reunion')}C{jeu_c['course'].get('course')}"
            defaut = next((i for i, x in enumerate(choix) if x.startswith(cible)), 0)
        with st.form("form_journal", clear_on_submit=True):
            course_j = st.selectbox("Course", choix, index=defaut)
            c1, c2 = st.columns(2)
            jeu_j = c1.selectbox("Pari", JEUX_JOURNAL)
            chevaux = c2.text_input("Chevaux joués", placeholder="ex. 12 7 15 14 5")
            c3, c4 = st.columns(2)
            mise = c3.number_input("Mise (€)", min_value=0.0, max_value=500.0, value=2.0, step=0.5)
            gain = c4.number_input("Gain (€) · 0 si perdu", min_value=0.0, value=0.0, step=0.5)
            attente = st.checkbox("Course pas encore courue (gain inconnu)")
            if st.form_submit_button("➕ Ajouter au journal"):
                if mise <= 0:
                    st.warning("Indique la mise jouée.")
                else:
                    journal.append({"Date": f"{jour:%d/%m/%Y}", "Course": course_j, "Pari": jeu_j,
                                    "Chevaux": " ".join(re.findall(r"\d+", chevaux)),
                                    "Mise (€)": round(mise, 2), "Gain (€)": None if attente else round(gain, 2)})
                    st.rerun()
        fichier = st.file_uploader("Recharger mon journal (.csv)", type="csv", key="journal_upload")
        if fichier is not None and st.session_state.get("journal_upload_fait") != (fichier.name, fichier.size):
            df_up = pd.read_csv(fichier)
            df_up["Gain (€)"] = pd.to_numeric(df_up.get("Gain (€)"), errors="coerce")
            journal[:] = [{k: (None if isinstance(v, float) and pd.isna(v) else v) for k, v in r.items()}
                          for r in df_up.to_dict("records")]
            st.session_state["journal_upload_fait"] = (fichier.name, fichier.size)
            st.rerun()
        if not journal:
            st.caption("Ton journal est vide. Ajoute ta première mise ci-dessus.")
            return
        df = pd.DataFrame(journal)
        clos = df[df["Gain (€)"].notna()]
        m1, m2, m3 = st.columns(3)
        m1.metric("Misé", f"{clos['Mise (€)'].sum():.2f} €".replace(".", ","))
        m2.metric("Gagné", f"{clos['Gain (€)'].sum():.2f} €".replace(".", ","))
        m3.metric("Bilan", f"{clos['Gain (€)'].sum() - clos['Mise (€)'].sum():+.2f} €".replace(".", ","))
        if len(clos) < len(df):
            st.caption(f"{len(df) - len(clos)} pari(s) en attente de résultat, pas compté(s) dans le bilan.")
        st.dataframe(df, hide_index=True, use_container_width=True)
        a, b = st.columns(2)
        if a.button("↩️ Retirer la dernière ligne", key="journal_retirer"):
            journal.pop()
            st.rerun()
        b.download_button("⬇️ Télécharger mon journal (.csv)", df.to_csv(index=False).encode("utf-8"),
                          file_name="journal-mises-coach-kamusona.csv", mime="text/csv", key="journal_dl")
        st.caption("⚠️ Effacé si l'appli redémarre : télécharge-le de temps en temps. "
                   "Fixe-toi un budget et respecte-le — Joueurs Info Service : 09 74 75 13 13.")

def afficher_cumul(histo: list[dict]):
    with st.expander(f"📚 Cumul de ton test ({len({h['Course'] for h in histo})} course(s))", expanded=False):
        fichier = st.file_uploader("Recharger un historique (.csv)", type="csv", key="det_upload")
        if fichier is not None and st.session_state.get("det_upload_fait") != (fichier.name, fichier.size):
            histo[:] = pd.read_csv(fichier).to_dict("records")
            st.session_state["det_upload_fait"] = (fichier.name, fichier.size)   # chaque nouveau fichier est relu
        if not histo:
            st.caption("Enregistre tes résultats course après course avec 💾 : le cumul apparaîtra ici.")
            return
        df = pd.DataFrame(histo)
        cumul = df.groupby("Sélection").agg(
            Courses=("Course", "nunique"), Moyenne_bons=("Bons", "mean"), Chevaux=("Nb chevaux", "mean"),
            Complet=("Complet", "mean"), Dans_les_5=("Dans les 5", "mean")).reset_index()
        cumul["Complet"] = (100 * cumul["Complet"]).round(0)
        st.dataframe(cumul, hide_index=True, use_container_width=True, column_config={
            "Moyenne_bons": st.column_config.NumberColumn("Bons en moyenne", format="%.1f"),
            "Chevaux": st.column_config.NumberColumn("Chevaux joués", format="%.0f"),
            "Complet": st.column_config.NumberColumn("Ticket complet", format="%d %%"),
            "Dans_les_5": st.column_config.NumberColumn("Dans les 5 (moy.)", format="%.1f"),
        })
        if df["Course"].nunique() < 20:
            st.caption("Vise 20 à 30 courses avant de tirer une conclusion.")
        st.download_button("⬇️ Télécharger l'historique (.csv)", df.to_csv(index=False).encode("utf-8"),
                           file_name="historique-test-coach-kamusona.csv", mime="text/csv", key="det_dl")
        st.caption("⚠️ L'historique est effacé si l'appli redémarre : télécharge-le de temps en temps, "
                   "puis recharge-le avec le bouton ci-dessus.")




# ================================================================ onglet 2 : ma course

COLS_SAISIE = {
    "N°": "num", "Cheval": "nom", "Jockey": "jockey", "Entraîneur": "entraineur",
    "Musique": "musique", "Courses": "courses", "Victoires": "victoires",
    "Places": "places", "Gains (€)": "gains_carriere", "Cote": "cote", "Mon avis (0-10)": "avis",
    "Non-partant": "non_partant",
}


def tableau_vide(nb: int = 8) -> pd.DataFrame:
    return pd.DataFrame({
        "N°": list(range(1, nb + 1)), "Cheval": [""] * nb, "Jockey": [""] * nb,
        "Entraîneur": [""] * nb, "Musique": [""] * nb,
        "Courses": [None] * nb, "Victoires": [None] * nb, "Places": [None] * nb,
        "Gains (€)": [None] * nb, "Cote": [None] * nb, "Mon avis (0-10)": [None] * nb,
        "Non-partant": [False] * nb,
    })



DISCIPLINES_SAISIE = ["Attelé", "Monté", "Plat", "Haies", "Steeple", "Cross"]
LETTRE_VERS_DISC = {"a": "Attelé", "m": "Monté", "p": "Plat", "h": "Haies", "s": "Steeple", "c": "Cross"}


def lire_liste(texte: str):
    """Lit une liste collée, une ligne par cheval : « 1 GONELLI 3p 1p 1p 6p 7p 7.2 ».

    N° en premier, cote (avec virgule ou point) en dernier, la musique au milieu.
    Renvoie (tableau, discipline devinée).
    """
    lignes, lettres = [], []
    for brut in (texte or "").splitlines():
        toks = brut.replace("\t", " ").split()
        if not toks or not re.fullmatch(r"\d{1,2}", toks[0]):
            continue
        num, reste = int(toks[0]), toks[1:]
        cote = None
        if reste and re.fullmatch(r"\d+[.,]\d+", reste[-1]):
            cote = float(reste.pop().replace(",", "."))
        musique, nom = [], []
        for t in reste:
            if re.fullmatch(r"(?:(?:\d{1,2}|[DTARN])[a-z])+", t):
                for place, disc in re.findall(r"(\d{1,2}|[DTARN])([a-z])", t):
                    if place.isdigit() and int(place) >= 10:
                        place = "0"  # au-delà de la 10e place
                    musique.append(place + disc)
                    lettres.append(disc)
            elif re.fullmatch(r"\(?\d{2,4}\)?|\d+(?:[.,]\d+)?kg|kg|[A-Za-z]/\d+", t):
                continue  # année, poids, sexe/âge
            else:
                nom.append(t)
        lignes.append({"N°": num, "Cheval": " ".join(nom).title() or f"Cheval {num}",
                       "Jockey": "", "Entraîneur": "", "Musique": "".join(musique),
                       "Courses": None, "Victoires": None, "Places": None,
                       "Gains (€)": None, "Cote": cote, "Mon avis (0-10)": None,
                       "Non-partant": False})
    disc = max(set(lettres), key=lettres.count) if lettres else None
    return (pd.DataFrame(lignes) if lignes else None), LETTRE_VERS_DISC.get(disc)


def onglet_ma_course():
    st.caption("Colle ici les partants d'une course **hors PMU**, puis clique sur ✨ Analyser.")
    with st.expander("ℹ️ À quoi sert cet onglet — clique pour lire"):
        st.markdown("Les courses du **PMU** sont déjà toutes dans **🏇 Courses du jour**, rien à saisir. "
                    "Cet onglet sert seulement pour une course **hors PMU** (ZEturf « EXCLU », course étrangère…) : "
                    "copie sa liste de partants sur le site et colle-la ici, une ligne par cheval "
                    "(N° Nom Musique Cote).")
    texte = st.text_area("Liste des partants", key="liste_collee", height=170, label_visibility="collapsed",
                         placeholder="Une ligne par cheval : N° Nom Musique Cote\n"
                                     "1 GONELLI 3p 1p 1p 6p 7p 7.2\n2 MACALLAN 7p 4p 3p 5p 1p 15.4")
    if st.button("✨ Analyser cette course", key="btn_coller", type="primary"):
        tableau, disc = lire_liste(texte)
        if tableau is None:
            st.warning("Je n'ai reconnu aucune ligne. Chaque ligne doit commencer par le numéro du cheval.")
            st.session_state.pop("course_collee", None)
        else:
            st.session_state["course_collee"] = (tableau, disc)
    if "course_collee" not in st.session_state:
        return

    tableau, disc = st.session_state["course_collee"]
    if disc:
        discipline = disc
        st.caption(f"Discipline détectée automatiquement : **{disc}**.")
    else:
        discipline = st.selectbox("Discipline (non détectée dans les musiques)", DISCIPLINES_SAISIE, key="disc_collee")

    lignes = tableau.rename(columns=COLS_SAISIE)
    lignes = lignes[lignes["nom"].fillna("").astype(str).str.strip() != ""].copy()
    if lignes.empty:
        st.info("Aucun cheval reconnu dans la liste collée.")
        return
    lignes["num"] = pd.to_numeric(lignes["num"], errors="coerce")
    manquants = lignes["num"].isna()
    lignes.loc[manquants, "num"] = range(1, int(manquants.sum()) + 1)
    if "non_partant" not in lignes.columns:
        lignes["non_partant"] = False
    lignes["non_partant"] = lignes["non_partant"].fillna(False).astype(bool)
    partants = lignes.to_dict("records")

    course = norm_course({
        "reunion": "P", "course": "1", "heure": "—", "nom": "Course collée", "hippodrome": "hors PMU",
        "drapeau": "📋", "discipline": discipline, "distance": None, "partants": len(partants),
    })
    st.divider()
    fiche_course(course)
    afficher_analyse(course, partants, poids, poids_marche)





# ================================================================ onglet 3 : consensus

EXEMPLE_PRONOS = "EXEMPLE (à effacer, colle tes pronos) :\nZEturf IA : 5 3 7 1 11 6 15\nZEturf prono : 7 6 1 5 11 3 15 14\nEquidia : 7 5 6 3 15 1 11 8\nJournal : 5 7 6 1 3 14 11 2"


def bloc_consensus(course, partants):
    """🗳️ Consensus des experts (comptage des journaux), avec le mode d'emploi pour tout le monde."""
    st.markdown('<div class="ck-h2">🗳️ Consensus des experts <span class="ck-par">croisé avec l\'IA Kamusona</span></div>',
                unsafe_allow_html=True)
    with st.expander("❓ Comment faire — clique pour lire le mode d'emploi (4 étapes)"):
      st.markdown(
        "**Comment faire, en 4 étapes :**\n"
        "1. Sur Google, tape **« pronostics presse quinté »** et la date du jour (ex. *pronostics presse quinté 17 décembre*).\n"
        "2. Ouvre un site qui regroupe les journaux : **Fréquence Turf**, **Turfoo** ou **Canalturf**.\n"
        "3. Recopie les numéros de chaque expert, **une ligne par expert** : `Nom : numéros dans l'ordre` "
        "(ex. `Equidia : 7 5 6 3 15 1 11 8`).\n"
        "4. Colle tout dans la case ci-dessous et clique sur **🗳️ Calculer le consensus**.\n\n"
        "Les numéros cités le plus souvent passent devant, puis l'appli les croise avec l'avis de l'**IA Kamusona**.")
    cle_cons = f"cons_texte_{jour:%Y%m%d}_R{course.get('reunion')}C{course.get('course')}"
    texte = st.text_area("Pronostics (une ligne par expert)", height=170, key=cle_cons,
                         placeholder=EXEMPLE_PRONOS,
                         help="Format : Nom de la source : numéros dans l'ordre. "
                              "Le 1er cité vaut 8 points, le 2e 7 points… le 8e 1 point.")
    poids_moteur = st.slider("Poids de l'avis de l'IA Kamusona", 0, 100, 100, step=10,
                             key="cons_poids", help="100 (par défaut) = seulement l'IA · baisse-le pour donner du poids aux pronostiqueurs · 0 = seulement la presse") / 100
    if not st.button("🗳️ Calculer le consensus", key="cons_go"):
        st.caption("Astuce : plus tu colles de sources différentes (au moins 4), plus le consensus est fiable.")
        return

    pronos = lire_pronos(texte)
    if not pronos:
        ref = lire_ref_gaby(texte)
        if ref:                                   # seulement la ligne « Gaby: » : on montre quand même la méthode
            gdf, origine = methode_gaby(ref, None, partants)
            afficher_gaby(gdf, origine)
            st.caption("Ajoute aussi les pronos de la presse pour avoir le consensus complet.")
            return
        st.warning("Aucun pronostic reconnu. Exemple de ligne :  ZEturf : 7 6 1 5 11")
        return
    np_nums = {int(float(p["num"])) for p in partants if p.get("non_partant") and p.get("num") is not None}
    retires = sorted({n for _, nums in pronos for n in nums} & np_nums)
    if np_nums:
        cites = f" (cités par les experts : {', '.join(f'N°{n}' for n in retires)})" if retires else ""
        st.markdown(f'<div class="ck-np">🚫 <b>Non-partants retirés :</b> '
                    f'{" · ".join(f"N°{n}" for n in sorted(np_nums))}{cites}</div>', unsafe_allow_html=True)
        pronos = [(s, [n for n in nums if n not in np_nums]) for s, nums in pronos]

    # ----- contrôle : les chevaux chargés correspondent-ils bien à la course choisie ?
    if partants:
        nums_course = {int(float(p["num"])) for p in partants if p.get("num") is not None}
        absents = sorted({n for _, nums in pronos for n in nums} - nums_course)
        noms = ", ".join(f"{num_txt(p.get('num'))} {p.get('nom')}" for p in partants[:3])
        st.caption(f"Chevaux chargés pour {course['hippodrome']} R{course['reunion']}C{course['course']} : "
                   f"{len(partants) - len(np_nums)} partants"
                   + (f" + {len(np_nums)} non-partant(s)" if np_nums else "") + f" ({noms}…)")
        # course["partants"] compte tantôt les déclarés, tantôt les seuls partants
        if absents or (course.get("partants")
                       and course["partants"] not in (len(partants), len(partants) - len(np_nums))):
            st.error("⚠️ Les chevaux chargés ne correspondent pas aux pronostics "
                     f"(numéros absents : {', '.join(map(str, absents)) or '—'}). "
                     "Vérifie la course choisie, clique sur 🔄 Actualiser les données, puis recalcule. "
                     "En attendant, l'avis du moteur n'est pas utilisé.")
            partants = []

    sim = None
    if partants and sum(poids.values()) > 0:
        sim = analyser(course, partants, poids, poids_marche)
        st.markdown(f"**Sources lues : {len(pronos)}** + l'avis de l'IA Kamusona.")
    else:
        st.markdown(f"**Sources lues : {len(pronos)}**.")
    cons_presse = calculer_consensus(pronos)          # presse seule (sert aussi au 🔎 radar)
    final = croiser(cons_presse, sim, len(pronos), poids_moteur if sim is not None else 0)
    ordre = [int(n) for n in final["num"]]

    # ----- tickets
    paris_dispo = set((course or {}).get("paris") or [])
    tickets = [t for t in TICKETS if (not paris_dispo or t[0] in paris_dispo) and len(ordre) >= t[2]]
    if tickets and st.toggle("🎟️ Tickets consensus (ce que la foule joue) — clique pour voir", value=False,
                             key=f"plie_cons_R{(course or {}).get('reunion')}C{(course or {}).get('course')}"):
        st.markdown('<div class="ck-h2">🎟️ Tickets consensus <span class="ck-par">par l\'IA Kamusona</span></div>',
                    unsafe_allow_html=True)
        cartes = []
        for _cle, nom, nb, coul, regle, _crit in tickets:
            nums = "".join(f'<span class="ck-num">{n}</span>' for n in ordre[:nb])
            cartes.append(f'<div class="ck-ticket" style="background:{coul}">'
                          f'<div class="n">{nom}</div><div class="e">{regle}</div>{nums}</div>')
        st.markdown(f'<div class="ck-tickets">{"".join(cartes)}</div>', unsafe_allow_html=True)

    # ----- classement
    with st.expander(f"🏆 Classement final consensus + IA ({len(final)} chevaux) — clique pour voir la liste"):
      tab = final.copy()
      tab["cites"] = tab["citations"].astype(int).astype(str) + f" / {len(pronos)}"
      if sim is not None:
          tab["p_top5"] = (100 * pd.to_numeric(tab["p_top5"], errors="coerce")).round(0)
      colonnes = ["rang", "num", "nom", "cites", "en_tete", "points", "rang_moteur", "p_top5", "note_finale", "etiquette"]
      if sim is None:
          colonnes = ["rang", "num", "cites", "en_tete", "points", "note_finale", "etiquette"]
      st.dataframe(
          tab[colonnes], hide_index=True, use_container_width=True,
          column_config={
              "rang": "#", "num": st.column_config.NumberColumn("N°", format="%d"), "nom": "Cheval",
              "cites": "Cité", "en_tete": st.column_config.NumberColumn("En tête", format="%d"),
              "points": st.column_config.NumberColumn("Points", format="%d"),
              "rang_moteur": st.column_config.NumberColumn("Rang moteur", format="%d"),
              "p_top5": st.column_config.NumberColumn("Moteur top 5", format="%d %%"),
              "note_finale": st.column_config.ProgressColumn("Note finale", min_value=0, max_value=100, format="%.0f"),
              "etiquette": "Avis",
          },
      )

    # ----- pour maximiser : les chevaux à surveiller
    oublies = final[final["etiquette"] == "🎯 Oublié par les experts"]
    mefiance = final[final["etiquette"] == "⚠️ Le moteur s'en méfie"]
    if len(oublies) or len(mefiance):
      with st.expander(f"💡 Pour maximiser : {len(oublies) + len(mefiance)} cheval(aux) à surveiller — clique pour lire"):
        for _, r in oublies.iterrows():
            st.markdown(f"🎯 **N°{int(r['num'])} {esc(r['nom'] or '')}** : le moteur le classe "
                        f"**{int(r['rang_moteur'])}e**, mais presque aucun expert ne le cite. "
                        "C'est le genre de cheval qui fait monter les rapports : à mettre en **complément**.")
        for _, r in mefiance.iterrows():
            st.markdown(f"⚠️ **N°{int(r['num'])} {esc(r['nom'] or '')}** : beaucoup d'experts le citent, "
                        f"mais le moteur ne le classe que **{int(r['rang_moteur'])}e**. "
                        "Prudence si tu en fais une base.")
    # ----- v38 : 🔎 radar outsiders (ne compte pas dans le consensus)
    radar = radar_outsiders(cons_presse, partants, sim)
    afficher_radar(radar)
    gdf, origine = methode_gaby(lire_ref_gaby(texte), cons_presse, partants)
    afficher_gaby(gdf, origine)
    st.caption("🔎 Les tickets chevaux cachés (plus haut, sous le Mix) utilisent maintenant ce radar.")

    st.caption("ℹ️ Le consensus repère les chevaux sûrs, mais les favoris rapportent peu. "
               "Les gros rapports viennent souvent d'un cheval oublié.")

    with st.expander("📰 Détail par source"):
        st.dataframe(final[["num", "sources"]], hide_index=True, use_container_width=True,
                     column_config={"num": "N°", "sources": "Cité par (place)"})



def chevaux_caches(course: dict, partants: list[dict], sim: pd.DataFrame):
    """🔎 Renvoie (ordre de tête, chevaux cachés, source, signes par cheval).
    Avec la presse collée (3 sources ou plus) : le radar outsiders.
    Sans presse : les signes de l'IA (🎯 souvent placé, 📈 en progression, 💸 cote en baisse, 💎 outsider prometteur), jamais un favori."""
    actifs = set(pd.to_numeric(sim["num"], errors="coerce").dropna().astype(int))
    # ----- avec la presse
    texte = st.session_state.get(f"cons_texte_{jour:%Y%m%d}_R{course.get('reunion')}C{course.get('course')}") or ""
    pronos = lire_pronos(texte)
    np_nums = {int(float(p["num"])) for p in partants if p.get("non_partant") and p.get("num") is not None}
    if len(pronos) >= 3 and {n for _, ns in pronos for n in ns} <= actifs | np_nums:
        pronos = [(src, [n for n in ns if n in actifs]) for src, ns in pronos]
        try:
            cons = calculer_consensus(pronos)
            radar = radar_outsiders(cons, partants, sim)
            ordre, _nb = consensus_course(course, partants, sim)
            if ordre and not radar.empty:
                signes = {int(r["num"]): " ".join(x.split(" ")[0] for x in r["signes"]) for _, r in radar.iterrows()}
                return ordre, [int(n) for n in radar["num"]], "radar presse", signes
            if ordre:
                return ordre, [], "radar presse", {}
        except Exception:  # noqa: BLE001 — on retombe sur l'IA
            pass
    # ----- sans la presse : les signes de l'IA
    arr = signaux_arriere(sim)
    ordre = ordre_par(sim, "p_top5")
    tete = set(ordre_par(sim, "p_top2")[:2])
    choix = []
    for _, r in arr.iterrows():
        n = int(r["num"])
        cote = pd.to_numeric(r.get("cote"), errors="coerce")
        if n in tete or (pd.notna(cote) and cote < 6):
            continue
        s_ = ([("🎯" if r["chasseur_places"] else None), ("📈" if r["en_progression"] else None),
               ("💸" if r["cote_en_baisse"] else None),
               ("💎" if r.get("profil") == "Outsider prometteur" else None)])
        s_ = [x for x in s_ if x]
        if s_:
            choix.append((n, s_, float(r["p_top5"])))
    choix.sort(key=lambda x: (-len(x[1]), -x[2]))
    choix = choix[:3]
    return ordre, [n for n, _s, _p in choix], "IA", {n: " ".join(s_) for n, s_, _p in choix}


def tickets_caches_course(course: dict, partants: list[dict], sim: pd.DataFrame) -> dict[str, list[int]]:
    """Les tickets 🔎 de la course (pour l'affichage et le 📌)."""
    ordre, caches, _src, _sig = chevaux_caches(course, partants, sim)
    cles = {"Quinté+": "QUINTE", "Quarté+": "QUARTE", "Tiercé": "TIERCE"}
    paris_dispo = set(course.get("paris") or [])
    return {p: n for p, n in tickets_caches(ordre, caches).items() if not paris_dispo or cles[p] in paris_dispo}


def afficher_tickets_caches(course: dict, partants: list[dict], sim: pd.DataFrame):
    """🔎 Tickets « chevaux cachés » : les chevaux sûrs en tête + les chevaux cachés à l'arrière."""
    try:
        ordre, caches, source, signes = chevaux_caches(course, partants, sim)
    except Exception:  # noqa: BLE001 — ne jamais bloquer la page
        return
    cles = {"Quinté+": "QUINTE", "Quarté+": "QUARTE", "Tiercé": "TIERCE"}
    paris_dispo = set(course.get("paris") or [])
    tickets = {p: n for p, n in tickets_caches(ordre, caches).items() if not paris_dispo or cles[p] in paris_dispo}
    st.markdown('<div class="ck-h2">🔎 Tickets chevaux cachés <span class="ck-par">par l\'IA Kamusona</span></div>',
                unsafe_allow_html=True)
    if not tickets:
        st.caption("Aucun cheval caché repéré pour cette course (pas d'outsider avec un signe fort).")
        return
    liste = " · ".join(f"<b>{n}</b> {signes.get(n, '')}" for n in caches)
    origine = ("🔎 radar : oubliés par la presse" if source == "radar presse"
               else "signes de l'IA · colle la presse dans 🗳️ Consensus pour le radar")
    st.markdown(f'<div class="ck-touch" style="font-size:.95rem">Chevaux cachés : {liste}'
                f'<small>{origine}</small></div>', unsafe_allow_html=True)
    couleurs = {"Quinté+": ROUGE, "Quarté+": "#2F6DB5", "Tiercé": "#3E8E4F"}
    cartes = []
    for pari, nums in tickets.items():
        pastilles = "".join(
            f'<span class="ck-num" style="{"box-shadow:0 0 0 3px #FFD166;" if n in caches else ""}">{n}</span>'
            for n in nums)
        prix = f"{PARIS[pari][1]:.2f}".replace(".00", "").replace(".", ",")
        cartes.append(f'<div class="ck-ticket" style="background:{couleurs[pari]}"><div class="n">{pari}</div>'
                      f'<div class="e">{sum(n in caches for n in nums)} caché(s) · {prix} €</div>{pastilles}</div>')
    st.markdown(f'<div class="ck-tickets">{"".join(cartes)}</div>', unsafe_allow_html=True)
    with st.expander("ℹ️ Comment ces tickets sont faits · lignes à coller dans 🏁 Arrivées — clique pour voir"):
        st.markdown("En tête : les chevaux sûrs. Entourés en jaune : les **chevaux cachés**, placés pour les "
                    "dernières places (3e à 5e). Plus risqué, mais c'est là que sont les gros rapports.\n\n"
                    "🎯 souvent placé 3e-5e · 📈 en progression · 💸 cote en forte baisse · 💎 outsider prometteur · "
                    "💶 le marché le voit · 🤖 le moteur l'aime · 🩹 dernière course avec excuse")
        st.code("\n".join(f"Caché {pari} : {' '.join(map(str, nums))}" for pari, nums in tickets.items()),
                language=None)


def afficher_radar(radar: pd.DataFrame):
    """🔎 Radar outsiders : chevaux hors du top 8 de la presse avec au moins un signe fort."""
    titre = f"🔎 Radar outsiders ({len(radar)}) — chevaux oubliés par la presse"
    with st.expander(titre):
        if radar is None or radar.empty:
            st.markdown("Aucun cheval hors du top 8 de la presse n'a de signe fort aujourd'hui. "
                        "(Les cotes manquent souvent le matin : recalcule 25 minutes avant le départ.)")
            return
        for _, r in radar.iterrows():
            presse = (f"{int(r['rang_presse'])}e de la presse, cité {int(r['citations'])} fois"
                      if pd.notna(r["rang_presse"]) else "cité par aucun expert")
            cote = f" · cote {r['cote']:.1f}".replace(".0", "") if pd.notna(r["cote"]) else ""
            st.markdown(f"🔎 **N°{int(r['num'])} {esc(r['nom'])}** ({presse}{cote}) : " + " · ".join(r["signes"]))
        nums = " ".join(str(int(n)) for n in radar["num"])
        st.markdown("À coller dans **🏁 Arrivées → Tes propres sélections** pour suivre le test :")
        st.code(f"Radar outsiders : {nums}", language=None)
        st.caption("Règles fixes : hors du top 8 de la presse, et au moins un signe parmi 💶 cote parmi les 6 plus "
                   "basses, 🤖 6 premiers du moteur, 🩹 dernière course ratée mais 2 fois dans les 5 avant, "
                   "🎯 au moins 3 fois 3e-5e sur ses 8 dernières courses, 📈 en progression course après course. "
                   "(La méthode 👴 Gaby est maintenant à part, juste en dessous.) "
                   "C'est un test pour les places (3e à 5e), pas une garantie : le radar ne change pas le consensus.")


def afficher_gaby(gaby: pd.DataFrame, origine: str):
    """👴 v45 : la méthode Gaby, à part du radar (règle de la feuille du grand frère)."""
    with st.expander(f"👴 Méthode Gaby ({len(gaby)}) — {origine or 'colle la liste Equidia'}"):
        if gaby is None or gaby.empty:
            st.markdown("Pas de cheval Gaby : colle le pronostic d'Equidia sur une ligne "
                        "`Gaby: 3 2 14 10 1 5 13 16` (ou au moins la presse), et vérifie que les cotes "
                        "sont chargées (🔄 Actualiser les données 25 minutes avant le départ).")
            return
        for _, r in gaby.iterrows():
            st.markdown(f"👴 **N°{int(r['num'])} {esc(r['nom'])}** · cote {r['cote']:g} "
                        f"({int(r['rang_cote'])}e plus petite cote des {origine})")
        st.markdown("À coller dans **🏁 Arrivées → Tes propres sélections** pour suivre le test :")
        st.code("Gaby : " + " ".join(str(int(n)) for n in gaby["num"]), language=None)
        st.caption("Règle fixe (feuille de Gaby Tshik) : la liste Equidia → les partants qu'elle ne cite pas → "
                   "les 3 plus petites cotes (30 au plus). Une ligne « Gaby: » sert seulement de référence, "
                   "elle ne compte pas dans le consensus. Une ligne « Equidia : » compte dans le consensus ET sert "
                   "de référence. Sans liste Equidia : les 3 plus petites cotes hors du top 8 de la presse.")


def cle_archive(course: dict) -> str:
    return f"{jour:%d/%m/%Y} R{course.get('reunion')}C{course.get('course')}"


def archiver_pronostics(course: dict, partants: list[dict], sim: pd.DataFrame):
    """📌 Garde une copie horodatée des pronostics. Jamais écrasée par l'appli (un 2e clic est refusé)."""
    archives = st.session_state.setdefault("archives", {})
    cle = cle_archive(course)
    maintenant = dt.datetime.now(PARIS_TZ)
    depart = depart_de(course, jour)
    if cle in archives:
        a = archives[cle]
        st.success(f"📌 Pronostics gardés à **{a['heure_capture']}** "
                   + ("(avant le départ ✅)" if a["avant_depart"] else "(⚠️ après le départ)")
                   + ". Ils seront comparés à l'arrivée dans 🏁 Arrivées.")
        return
    if not st.button("📌 Garder ces pronostics avant le départ", key=f"arch_{cle}",
                     help="Enregistre les tickets et sélections de l'IA à cette heure-ci, pour les comparer "
                          "honnêtement à l'arrivée (sans recalcul après la course)."):
        return
    tickets = {nom: ordre_par(sim, critere)[:nb] for _c, nom, nb, _co, _r, critere in TICKETS if len(sim) >= nb}
    for nom, nums, _rempl in selections_ia(course, partants):
        tickets[nom] = nums
    bases, complement, _v, _e = calcul_mix(partants, sim, course)
    if len(complement) >= 3:
        tickets["🧩 Mix (bases + avec)"] = bases + complement
    try:
        for pari, nums in tickets_caches_course(course, partants, sim).items():
            tickets[f"🔎 Caché {pari}"] = nums
    except Exception:  # noqa: BLE001
        pass
    try:
        g = st.session_state.get(f"graine_R{course.get('reunion')}C{course.get('course')}", 1)
        for pari, nums in tickets_par_style(course, partants, sim, STYLES[3], g).items():
            tickets[f"🎲 Hasard {pari}"] = nums
        for pari, nums in tickets_par_style(course, partants, sim, STYLES[5]).items():
            tickets[f"👴 Gaby {pari}"] = nums
        _o, gaby, _p = chevaux_gaby(course, partants, sim)
        if gaby:
            tickets["👴 Gaby (chevaux)"] = gaby
    except Exception:  # noqa: BLE001
        pass
    sel = selection_musique(partants)
    if len(sel) >= 4:
        jeux = composer(sel)
        for version in ("strict", "mixte"):
            quinte = dict(jeux[version]).get("Quinté+")
            if quinte and len(sel) > 5:
                tickets[f"👪 Frère {version} (Quinté+)"] = quinte
    archives[cle] = {
        "Course": cle, "hippodrome": course.get("hippodrome"), "heure_depart": course.get("heure"),
        "heure_capture": maintenant.strftime("%H:%M"), "horodatage": maintenant.isoformat(timespec="seconds"),
        "avant_depart": bool(depart and maintenant < depart),
        "tickets": tickets,
    }
    st.rerun()


def afficher_archives():
    """Téléchargement / rechargement des pronostics gardés (ils s'effacent si l'appli redémarre)."""
    archives = st.session_state.setdefault("archives", {})
    with st.expander(f"📌 Pronostics gardés avant le départ ({len(archives)} course(s)) — clique pour voir"):
        fichier = st.file_uploader("Recharger des pronostics gardés (.csv)", type="csv", key="arch_upload")
        if fichier is not None and st.session_state.get("arch_upload_fait") != (fichier.name, fichier.size):
            for r in pd.read_csv(fichier).to_dict("records"):
                a = archives.setdefault(r["Course"], {
                    "Course": r["Course"], "hippodrome": r.get("Hippodrome"), "heure_depart": r.get("Départ"),
                    "heure_capture": r.get("Gardé à"), "horodatage": r.get("Horodatage"),
                    "avant_depart": str(r.get("Avant le départ")).lower() in ("true", "1", "oui"), "tickets": {}})
                a["tickets"][r["Ticket"]] = [int(n) for n in re.findall(r"\d+", str(r["Chevaux"]))]
            st.session_state["arch_upload_fait"] = (fichier.name, fichier.size)
        if not archives:
            st.caption("Dans 🎟️ Tickets suggérés, clique sur 📌 avant le départ : les pronostics seront gardés ici.")
            return
        lignes = [{"Course": a["Course"], "Hippodrome": a["hippodrome"], "Départ": a["heure_depart"],
                   "Gardé à": a["heure_capture"], "Horodatage": a["horodatage"], "Avant le départ": a["avant_depart"],
                   "Ticket": t, "Chevaux": " ".join(map(str, nums))}
                  for a in archives.values() for t, nums in a["tickets"].items()]
        df = pd.DataFrame(lignes)
        st.dataframe(df[["Course", "Gardé à", "Avant le départ", "Ticket", "Chevaux"]], hide_index=True,
                     use_container_width=True)
        st.download_button("⬇️ Télécharger les pronostics gardés (.csv)", df.to_csv(index=False).encode("utf-8"),
                           file_name="pronostics-gardes-coach-kamusona.csv", mime="text/csv", key="arch_dl")
        st.caption("⚠️ Effacés si l'appli redémarre : télécharge-les, puis recharge-les avec le bouton ci-dessus.")


def page_strategie():
    """📖 Stratégie : comment l'IA Kamusona réfléchit, de la donnée au ticket."""
    st.markdown('<div class="ck-h2">📖 La stratégie <span class="ck-par">de l\'IA Kamusona</span></div>',
                unsafe_allow_html=True)
    st.caption("Comment le robot choisit ses chevaux, étape par étape. Clique sur une partie pour la lire.")
    p = POIDS_PAR_DEFAUT
    parties = [
        ("🧭 1. L'idée de départ",
         "**Kamusona Turf** rend hommage à **Kamusona**, le nom africain du père de Coach Kamusona. "
         "L'idée : réunir dans une seule appli ce qu'un bon turfiste fait à la main — lire la forme des chevaux, "
         "écouter les experts, appliquer la **méthode de la famille** — et laisser l'ordinateur faire les calculs "
         "longs, sans émotion, pour **toutes les courses du jour**."),
        ("🐎 2. Comment l'IA note un cheval (sur 100)",
         f"Chaque cheval reçoit une **note technique** à partir de 4 critères :\n\n"
         f"- **Forme** (importance {p['forme']:.0f}) : ses dernières places (la *musique*), la plus récente compte le plus.\n"
         f"- **Régularité** (importance {p['reussite']:.0f}) : % de victoires et de places sur sa carrière.\n"
         f"- **Gains** (importance {p['gains']:.0f}) : ce qu'il gagne en moyenne par course, comparé aux autres partants.\n"
         f"- **Aptitude** (importance {p['aptitude']:.0f}) : ses résultats dans la même discipline (attelé, monté, plat, obstacle).\n\n"
         "Une information manquante n'est **pas** une punition : on calcule la note avec ce qu'on connaît. "
         "La **cote** n'entre pas dans cette note (voir partie 3)."),
        ("🎲 3. Les 10 000 courses simulées",
         "La note devient une **chance de gagner**. Elle est mélangée **une seule fois** avec l'avis des parieurs "
         "(la cote), selon le réglage « Poids de l'avis des parieurs » (50 % par défaut).\n\n"
         "Puis l'IA **rejoue la course 10 000 fois** au hasard, en respectant ces chances. Un cheval peut être "
         "**éliminé** dans une simulation selon son **risque de faute** (D, A, T dans sa musique).\n\n"
         "À la fin, on compte pour chaque cheval sa chance de **gagner**, d'être dans les **2**, **3**, **4** et "
         "**5 premiers**. Chaque pari utilise la bonne : Couplé = top 2, Tiercé/Trio = top 3, "
         "Quarté+/Multi/2 sur 4 = top 4, Quinté+ = top 5."),
        ("💎 4. Comment on repère un cheval prometteur",
         "- **⭐ Base solide** : plus de 55 % de chances d'être dans les 3 premiers et peu de risque de faute.\n"
         "- **💎 Outsider prometteur** : plus de 35 % de chances d'être dans les 5 avec une cote de 15 ou plus — "
         "c'est lui qui fait les **gros rapports**.\n"
         "- **⚠️ Risque de faute** : 25 % ou plus de chances d'être éliminé (fautes récentes).\n"
         "- **Value** : chance de gagner × cote − 1. Au-dessus de 0,20, la cote paie **plus** que la vraie chance du cheval.\n\n"
         "Des **signaux** complètent : déferré des 4 (D4), œillères, changement de jockey, inédit, très joué, délaissé."),
        ("👪 5. La méthode du grand frère (pairs / impairs)",
         "1. On prend les **8 chevaux à la meilleure musique** (sur une petite course : tous ceux qui en ont une, dès 4).\n"
         "2. On les sépare en **pairs** et **impairs**.\n"
         "3. On garde le groupe **le plus nombreux** (à égalité : celui de la meilleure musique).\n\n"
         "- **🅰️ Version stricte** : seulement ce groupe — moins de chevaux, plus risqué, plus gros rapport.\n"
         "- **🅱️ Version mixte** : le groupe + la meilleure musique de l'autre — plus prudent.\n\n"
         "Le **📊 Bilan** teste cette méthode sur les courses passées contre un tirage **au hasard**, pour vérifier "
         "qu'elle apporte vraiment quelque chose."),
        ("🗳️ 6. Le consensus des experts",
         "Tu colles les pronostics des journaux (une ligne par expert). Pour chaque expert : "
         "1er cité = **8 points**, 2e = 7… 8e = 1 point. On additionne sur toutes les sources.\n\n"
         "Ce classement est ensuite **croisé avec l'IA Kamusona** selon le curseur « Poids de l'avis de l'IA ». "
         "Une même source collée deux fois n'est comptée qu'une fois, et les non-partants sont retirés.\n\n"
         "**🔎 Radar et 👴 méthode Gaby** : le radar cherche les chevaux **oubliés par la presse** (hors de son "
         "top 8) qui ont un signe fort. La **méthode Gaby**, celle du grand frère Gaby Tshik, part de la liste "
         "**Equidia**, garde les partants qu'elle **ne cite pas**, puis les **3 plus petites cotes** : "
         "Equidia les ignore, mais l'argent arrive dessus. "
         "Le 21/12/2026 à Deauville, elle a trouvé le 6 et le 8 (Couplé placé 6-8 : 2 € → 53 €)."),
        ("🎟️ 7. Comment les tickets sont composés",
         "Pour chaque pari proposé sur la course, l'IA prend les chevaux **du plus probable au moins probable** "
         "pour **ce pari-là** : les 2 meilleurs « top 2 » pour le Couplé, les 5 meilleurs « top 5 » pour le Quinté+, etc.\n\n"
         "Dans 🏁 Arrivées, deux familles de sélections : **Groupe 1** (avec la cote) et **Groupe 2** "
         "(technique seul, sans la cote), chacune avec un **remplaçant** si un cheval ne court pas."),
        ("📌 8. Comment on vérifie l'IA honnêtement",
         "- Avant le départ, touche **📌 Garder ces pronostics** : les tickets sont figés avec l'**heure**.\n"
         "- Après la course, 🏁 Arrivées les compare à l'arrivée **sans recalcul** (lignes 📌).\n"
         "- **💾 Enregistrer** ajoute le résultat au cumul ; télécharge le .csv pour ne rien perdre.\n"
         "- Le **📊 Bilan** donne les taux de réussite sur la durée.\n\n"
         "Règle d'or : on ne juge l'IA que sur ce qu'elle a proposé **avant** la course."),
        ("⚠️ 9. Les limites",
         "Aucun calcul ne prédit une course à coup sûr : un cheval peut tomber, être enfermé, ou une surprise peut "
         "gagner. L'IA augmente les chances, elle ne les garantit pas.\n\n"
         "Joue des sommes que tu peux perdre, fixe-toi un budget et respecte-le. Besoin d'aide : "
         "**Joueurs Info Service — 09 74 75 13 13** (appel non surtaxé)."),
    ]
    for titre, texte in parties:
        with st.expander(f"{titre} — clique pour lire"):
            st.markdown(texte)
    st.caption("Méthode et appli : © 2026 Coach Kamusona.")


def page_tickets():
    """🎟️ Tout pour jouer : tickets IA, méthode du grand frère, consensus — pour la course choisie."""
    jeu = st.session_state.get("course_jeu")
    if not jeu:
        st.info("Choisis d'abord une course dans l'onglet **🏇 Courses du jour** : ses tickets s'afficheront ici.")
        return
    course, partants, sim = jeu["course"], jeu["partants"], jeu["sim"]
    nb_np = sum(1 for p in partants if p.get("non_partant"))
    carte = dict(course)
    if partants:
        carte["partants"], carte["np"] = len(partants) - nb_np, nb_np
    carte_quinte(carte, jour, minutes_avant)
    st.caption(f"📅 {date_fr(jour).capitalize()} · Pour mettre à jour les tickets suggérés, "
               "choisis ta course dans l'onglet 🏇 Courses du jour.")
    archiver_pronostics(course, partants, sim)

    # ----- 1. tickets de l'IA
    paris_dispo = set(course.get("paris") or [])
    tickets = [t for t in TICKETS if (not paris_dispo or t[0] in paris_dispo) and len(sim) >= t[2]]
    if tickets:
        st.markdown(f'<div class="ck-h2">🎟️ Ticket R{course.get("reunion")} C{course.get("course")} · '
                    f'{esc(course.get("nom") or "")}</div>', unsafe_allow_html=True)
        cartes = []
        for _cle, nom, nb, coul, regle, critere in tickets:
            nums = "".join(f'<span class="ck-num">{n}</span>' for n in ordre_par(sim, critere)[:nb])
            cartes.append(f'<div class="ck-ticket" style="background:{coul}">'
                          f'<div class="n">{nom}</div><div class="e">{regle}</div>{nums}</div>')
        st.markdown(f'<div class="ck-tickets">{"".join(cartes)}</div>', unsafe_allow_html=True)
        st.caption(f"Résultat de {N_SIMULATIONS:,} courses simulées".replace(",", " ")
                   + " · numéros rangés du plus probable au moins probable.")

    # ----- 2. méthode du grand frère (pairs / impairs)
    st.markdown('<div class="ck-h2">👪 Méthode du grand frère <span class="ck-par">pairs et impairs</span></div>',
                unsafe_allow_html=True)
    if len(selection_musique(partants)) < 4:
        st.caption("Il faut au moins 4 chevaux avec une musique pour cette méthode.")
    else:
        _frere_contenu(partants)

    # ----- 3. consensus des experts
    bloc_consensus(course, partants)
    afficher_archives()



# ================================================================ onglet 4 : bilan

def bilan_course(c: dict, jour_b: dt.date, poids_b: dict, marche_b: float):
    partants = charger_partants(jour_b, c["reunion"], c["course"])
    sim = analyser(c, partants, poids_b, marche_b)
    if sim.empty or not c["arrivee"]:
        return None
    nos5 = ordre_par(sim, "p_top5")[:5]
    arrivee5 = c["arrivee"][:5]
    gagnant = c["arrivee"][0]
    cotes = pd.to_numeric(sim["cote"], errors="coerce")
    favori = int(sim.loc[cotes.idxmin(), "num"]) if cotes.notna().any() else None
    return {
        "Course": f"R{c['reunion']}C{c['course']} · {c['hippodrome']}",
        "Notre top 5": " - ".join(map(str, nos5)),
        "Arrivée": " - ".join(map(str, arrivee5)),
        "Bons": len(set(nos5) & set(arrivee5)),
        "N°1 gagne": nos5[0] == gagnant,
        "Gagnant dans top 3": gagnant in nos5[:3],
        "Favori gagne": favori == gagnant,
    }


def page_bilan():
    st.markdown("Vérifie le simulateur sur des **courses déjà courues** : son top 5 est comparé à l'arrivée réelle.")
    c1, c2 = st.columns(2)
    jour_b = c1.date_input("Jour à vérifier", value=aujourdhui - dt.timedelta(days=1),
                           max_value=aujourdhui, format="DD/MM/YYYY", key="bilan_jour")
    portee = c2.selectbox("Courses", ["Quinté+ seulement", "Courses en France", "Toutes les courses"],
                          key="bilan_portee")
    honnete = st.checkbox("Test honnête : ignorer la cote", value=True, key="bilan_honnete",
                          help="Après la course, le PMU affiche la cote finale, que personne ne connaissait "
                               "avant le départ. L'ignorer évite de tricher sans le vouloir.")
    if not st.button("📊 Lancer le bilan", key="bilan_go"):
        st.caption("Astuce : lance le bilan sur plusieurs jours pour juger le simulateur, un seul jour ne prouve rien.")
        return
    try:
        courses = charger_courses_v3(jour_b)
    except pmu.PMUError as err:
        st.error(f"Programme indisponible : {err}")
        return
    if portee.startswith("Quinté"):
        courses = [c for c in courses if c["quinte"]]
    elif portee.startswith("Courses en France"):
        courses = [c for c in courses if c["france"]]
    courses = [c for c in courses if c["arrivee"]][:40]
    if not courses:
        st.warning("Aucune course terminée avec arrivée connue pour ce choix.")
        return

    poids_b = {**poids, "cote": 0} if honnete else poids
    marche_b = 0.0 if honnete else poids_marche
    lignes, barre = [], st.progress(0.0, text="Analyse des courses…")
    for i, c in enumerate(courses, start=1):
        try:
            ligne = bilan_course(c, jour_b, poids_b, marche_b)
            if ligne:
                lignes.append(ligne)
        except pmu.PMUError:
            pass
        barre.progress(i / len(courses), text=f"Analyse des courses… {i}/{len(courses)}")
    barre.empty()
    if not lignes:
        st.warning("Pas assez de données pour faire le bilan.")
        return

    df = pd.DataFrame(lignes)
    n = len(df)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("N°1 gagnant", f"{100 * df['N°1 gagne'].mean():.0f} %")
    m2.metric("Gagnant dans top 3", f"{100 * df['Gagnant dans top 3'].mean():.0f} %")
    m3.metric("Bons dans le top 5", f"{df['Bons'].mean():.1f} / 5")
    m4.metric("Favori gagnant", f"{100 * df['Favori gagne'].mean():.0f} %")
    st.caption(f"Sur {n} course(s). Repère : au hasard, avec 16 partants, on trouve en moyenne 1,6 bon cheval sur 5.")
    with st.expander(f"📋 Détail des {n} course(s) — clique pour voir la liste"):
        st.dataframe(df, hide_index=True, use_container_width=True,
                     column_config={"Bons": st.column_config.ProgressColumn("Bons", min_value=0, max_value=5, format="%d / 5")})


def page_frere():
    with st.expander("ℹ️ Comment marche ce test — clique pour lire"):
      st.markdown("**Méthode du grand frère** : 8 chevaux choisis d'après leur **musique**, puis un filtre "
                "**pair / impair**. On la teste sur des courses déjà courues, contre un filtre **au hasard** :")
      st.markdown("- **A** : les 8 de la musique + filtre pair / impair\n"
                "- **B** : les mêmes 8 + filtre au hasard (même nombre de chevaux que A)\n"
                "- **C** : les 8 de la musique, sans filtre")
    c1, c2 = st.columns(2)
    fin = c1.date_input("Jusqu'au", value=aujourdhui - dt.timedelta(days=1), max_value=aujourdhui,
                        format="DD/MM/YYYY", key="frere_fin")
    nb_jours = c2.slider("Nombre de jours", 1, 30, 14, key="frere_jours")
    c3, c4 = st.columns(2)
    portee = c3.selectbox("Courses", ["Quinté+ seulement", "Courses en France"], key="frere_portee")
    regle = c4.selectbox("Filtre pair / impair", list(REGLES), format_func=lambda r: REGLES[r], key="frere_regle")
    if not st.button("🧪 Lancer le test", key="frere_go"):
        st.caption("Plus il y a de courses, plus le verdict est fiable : vise au moins 50 courses.")
        return

    jours = [fin - dt.timedelta(days=i) for i in range(nb_jours)]
    resultats, barre = [], st.progress(0.0, text="Lecture des courses…")
    max_courses = 150
    for i, j in enumerate(jours, start=1):
        try:
            courses = charger_courses_v3(j)
        except pmu.PMUError:
            courses = []
        courses = [c for c in courses if c["arrivee"] and (c["quinte"] if portee.startswith("Quinté") else c["france"])]
        for c in courses:
            if len(resultats) >= max_courses:
                break
            try:
                r = tester_course(charger_partants(j, c["reunion"], c["course"]), c["arrivee"], regle,
                                  graine=hash((j.isoformat(), c["reunion"], c["course"])) % 10**6)
            except pmu.PMUError:
                r = None
            if r:
                r["course"] = f"{j:%d/%m} · R{c['reunion']}C{c['course']} · {c['hippodrome']}"
                r["arrivee"] = c["arrivee"][:4]
                resultats.append(r)
        barre.progress(i / len(jours), text=f"Lecture des courses… {i}/{len(jours)} jours")
    barre.empty()
    if not resultats:
        st.warning("Aucune course exploitable sur cette période.")
        return

    n = len(resultats)
    tab = pd.DataFrame(synthese(resultats))
    st.markdown(f'<div class="ck-h2">🧪 Résultat sur {n} course(s) '
                f'<span class="ck-par">test par l\'IA Kamusona</span></div>', unsafe_allow_html=True)
    st.dataframe(tab, hide_index=True, use_container_width=True, column_config={
        "Chevaux joués (moy.)": st.column_config.NumberColumn(format="%.1f"),
        "2 sur 4 touché": st.column_config.NumberColumn(format="%.0f %%"),
        "Mises 2 sur 4": st.column_config.NumberColumn(format="%.0f"),
        "Combinaisons gagnantes / 100 mises": st.column_config.NumberColumn(format="%.1f"),
        "Multi en 4 touché": st.column_config.NumberColumn(format="%.0f %%"),
        "Mises Multi": st.column_config.NumberColumn(format="%.0f"),
    })

    eff = dict(zip(tab["Méthode"].str[0], tab["Combinaisons gagnantes / 100 mises"]))
    ecart = eff["A"] - eff["B"]
    if n < 50:
        st.info(f"Seulement {n} courses : c'est trop peu pour conclure. Augmente le nombre de jours.")
    elif abs(ecart) < 1.5:
        st.success(f"**Verdict** : A ({eff['A']:.1f}) et B ({eff['B']:.1f}) font presque pareil. "
                   "Le pair / impair ne fait pas mieux que le hasard : c'est la **musique** qui fait le travail.")
    elif ecart > 0:
        st.warning(f"**Verdict** : A ({eff['A']:.1f}) fait mieux que B ({eff['B']:.1f}) sur cette période. "
                   "Refais le test sur d'autres dates : si l'écart revient à chaque fois, ce n'est plus de la chance.")
    else:
        st.warning(f"**Verdict** : A ({eff['A']:.1f}) fait moins bien que B ({eff['B']:.1f}). "
                   "Le pair / impair n'aide pas sur cette période.")
    with st.expander("ℹ️ Comment lire ce tableau — clique pour lire"):
      st.caption("« Combinaisons gagnantes / 100 mises » : pour 100 combinaisons de 2 sur 4 jouées, combien ont gagné. "
               "C'est la colonne qui compte, car elle tient compte du prix : jouer plus de chevaux touche plus souvent "
               "mais coûte plus cher. Les rapports (montants gagnés) ne sont pas pris en compte.")

    with st.expander("📋 Détail course par course"):
        st.dataframe(pd.DataFrame([{
            "Course": r["course"], "8 de la musique": " ".join(map(str, r["selection"])),
            "Après pair/impair (A)": " ".join(map(str, r["A_chevaux"])),
            "Arrivée (4)": " - ".join(map(str, r["arrivee"])),
            "A : bons": len(set(r["A_chevaux"]) & set(r["arrivee"])),
            "C : bons": len(set(r["selection"]) & set(r["arrivee"])),
        } for r in resultats]), hide_index=True, use_container_width=True)


def page_bilan_et_tests():
    choix = st.radio("Que veux-tu vérifier ?", ["📊 L'IA Kamusona", "🧪 La méthode du grand frère"],
                     horizontal=True, key="bilan_choix")
    if choix.startswith("📊"):
        page_bilan()
    else:
        page_frere()


with onglet_jour:
    onglet_courses_du_jour()

with onglet_perso:
    onglet_ma_course()

with onglet_arrivees:
    page_arrivees()

with onglet_strategie:
    page_strategie()

with onglet_bilan:
    page_bilan_et_tests()

# ---------------------------------------------------------------- pied de page

st.divider()
with st.expander("ℹ️ Comment le score est calculé"):
    st.markdown(
        "- **Forme** : les 5 dernières places (la *musique*), la plus récente compte le plus.\n"
        "- **Régularité** : % de victoires et de places sur la carrière (lissé pour les jeunes chevaux).\n"
        "- **Aptitude** : ses résultats récents dans la même discipline que la course (attelé, plat…).\n"
        "- **Gains** : gains moyens par course, comparés aux autres partants.\n"
        "- **Cote** : comptée **une seule fois**, dans la simulation (réglage « Poids de l'avis des parieurs »), "
        "jamais dans la note technique.\n"
        "- **Consensus** : 1er cité = 8 points, 2e = 7… 8e = 1 point, additionnés sur toutes les sources, "
        "puis mélangés avec le moteur selon le curseur.\n\n"
        "**Simulation** : la note devient une chance de victoire, mélangée avec la cote selon le réglage "
        "« Poids de l'avis des parieurs ». La course est ensuite rejouée 10 000 fois ; un cheval peut être "
        "éliminé selon son **risque de faute** (D, A, T dans sa musique). On obtient ses chances de gagner, "
        "d'être dans les 3 et dans les 5 premiers.\n\n"
        "**Profils** : *Base solide* = plus de 55 % de chances d'être dans les 3 et peu de fautes · "
        "*Outsider prometteur* = plus de 35 % de chances d'être dans les 5 avec une cote de 15 ou plus · "
        "*Value* = chance de gagner × cote − 1 supérieure à 0,20.\n\n"
        "Les chevaux sans information reçoivent une note neutre (40). "
        "Règle l'importance de chaque critère dans les réglages."
    )
st.caption("Prototype personnel, sans garantie : aucun calcul ne prédit une course. "
           "Jouer comporte des risques — Joueurs Info Service : 09 74 75 13 13.")
st.markdown('<div class="ck-foot">© 2026 <b>Coach Kamusona</b> — Tous droits réservés</div>',
            unsafe_allow_html=True)
