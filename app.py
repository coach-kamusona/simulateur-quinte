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

from page_zeturf import est_page_zeturf, lire_page

import pmu_client as pmu
from consensus import (calculer_consensus, croiser, lire_pronos, lire_ref_gaby, methode_gaby,
                       radar_outsiders)
from ia_coach import rediger
from combinaisons import PARIS, nb_combinaisons, nb_multi
from demo import COURSE_DEMO, partants_demo
from selections import choisir, controle, statut_cheval, verifier_selection
from methode_frere import REGLES, composer, filtre_parite, profil_cote, selection_musique, synthese, tester_course
from scoring import POIDS_PAR_DEFAUT, calculer
from simulation import probabilites, signaux, signaux_arriere, simuler
from radar_hidden import classer as classer_hidden, before_start, evaluation
import performance as perf
from radar_schema import active as snapshot_actifs, stamp as snapshot_date, validate as snapshot_validate
from pmu_live import norm as nom_normalise, collect_loaded, bounded_history

NOM_APP = "Kamusona Turf Radar"       # nom de l'appli : à changer ici seulement (ex. "K-Turf")
SOUS_TITRE = "Analyse hippique · recherche des chevaux négligés · méthodes de la famille Kamusona"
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
    "paris": [], "quinte": False, "terminee": False, "arrivee": [], "arrivee_officielle": False, "arrivee_ex_aequo": False,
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


def analyse_avant_depart(course, jour, partants=None, maintenant=None):
    """Distinguish a live forecast from a diagnostic after departure."""
    depart=depart_de(course,jour)
    maintenant=maintenant or dt.datetime.now(PARIS_TZ)
    return bool(depart and maintenant < depart and not course.get("terminee")
                and not course.get("arrivee")
                and pmu.statut_avant_depart(course.get("statut_pmu"),course.get("categorie_statut_pmu"))
                and not any(p.get("place") not in (None,0,"0","") for p in (partants or [])))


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
    num_r, num_c = course.get("rc") or (course["reunion"], course["course"])
    st.markdown(
        f'<div class="ck-card ck-course">'
        f'<div class="ck-badge">R{esc(num_r)}<br>C{esc(num_c)}'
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


STYLES = ["👍 Logique", "⚖️ Équilibré", "😲 Surprises", "🎲 Hasard pondéré", "👪 Pair / Impair", "👴 Gaby", "🏇 Performance"]
NOMS_STYLE = {STYLES[0]: "Logique", STYLES[1]: "Équilibré", STYLES[2]: "Surprises", STYLES[3]: "Hasard",
              STYLES[4]: "Pair/Impair", STYLES[5]: "Gaby", STYLES[6]: "Performance"}
REGLE_COURTE = {"Quinté+": "les 5 premiers", "Quarté+": "les 4 premiers", "Tiercé": "les 3 premiers",
                "Trio": "les 3 premiers, sans ordre", "Super 4": "les 4 premiers, ordre exact",
                "2 sur 4": "2 dans les 4 premiers", "Multi en 4": "les 4 premiers, sans ordre",
                "Couplé": "gagnant ou placé", "Couplé gagnant": "les 2 premiers", "Couplé placé": "2 dans les 3 premiers",
                "Simple": "gagnant ou placé", "Simple gagnant": "le 1er", "Simple placé": "dans les 3 premiers"}


def tirage_pondere(sim: pd.DataFrame, nb: int, graine: int) -> list[int]:
    """🎲 Tirage au sort pondéré : les chevaux probables sortent plus souvent, un outsider peut apparaître."""
    nums = pd.to_numeric(sim["num"], errors="coerce").astype(int).to_numpy()
    poids = np.clip(pd.to_numeric(sim["p_top5"], errors="coerce").fillna(0).to_numpy(), 1e-3, None)
    rng = np.random.default_rng(graine)
    cles = np.log(poids) + rng.gumbel(size=len(poids))
    return [int(nums[i]) for i in np.argsort(-cles)[:nb]]



def liste_connue(course: dict, partants: list[dict]) -> list[int]:
    """👴 Liste automatique : les chevaux que tout le monde connaît, devinés avec les partants.
    La presse cite les favoris du matin ET les meilleurs sur le papier : on additionne les deux rangs.
    8 chevaux au plus, et il en reste toujours au moins 3 en dehors."""
    actifs = [p for p in partants if p.get("num") is not None and not p.get("non_partant")]
    papier = analyser(course, actifs, poids, 0.0)      # sans les cotes
    if papier.empty:
        return []
    papier = [int(n) for n in papier["num"]]
    def cote_matin(p):
        for k in ("cote_ref", "cote"):
            v = pd.to_numeric(p.get(k), errors="coerce")
            if pd.notna(v) and v > 1:
                return float(v)
        return 9999.0
    matin = [int(float(p["num"])) for p in sorted(actifs, key=lambda p: (cote_matin(p), int(float(p["num"]))))]
    rang = {n: papier.index(n) + matin.index(n) for n in papier if n in matin}
    return sorted(rang, key=lambda n: (rang[n], matin.index(n)))[:max(0, min(8, len(actifs) - 3))]


@st.cache_data(ttl=900, show_spinner=False)
def _pronos_pmu(jour_: dt.date, reunion: int, numero: int) -> dict:
    """Pronostics publiés par le PMU, gardés 15 minutes. Un échec est gardé aussi : la page ne ralentit pas."""
    try:
        return bounded_history(pmu.get_pronostics, jour_, reunion, numero, timeout=6)
    except Exception as err:  # noqa: BLE001
        return {"equidia": None, "avis": [], "etat": f"pas de réponse ({type(err).__name__})"}


def pronos_pmu(course: dict, partants: list[dict]) -> dict:
    """Les listes du PMU qui correspondent bien aux partants de la course."""
    vide = {"equidia": None, "avis": [], "etat": "non demandé"}
    if mode_demo or course.get("reunion") == "P":
        return vide
    d = _pronos_pmu(jour, course.get("reunion"), course.get("course"))
    nums = {int(float(p["num"])) for p in partants if p.get("num") is not None}
    e = d["equidia"]
    if e and not set(e[1]) <= nums:
        d = {**d, "equidia": None, "etat": "liste Equidia différente des partants"}
    return {**d, "avis": [(s, n) for s, n in d["avis"] if set(n) <= nums]}


def gaby_course(course: dict, partants: list[dict], sim: pd.DataFrame):
    """👴 (ordre de tête, chevaux de Gaby, liste devinée ?, tableau, origine).
    Priorité : ta ligne Gaby/Equidia collée, sinon Equidia chargé du PMU, sinon ta presse, sinon liste devinée."""
    actifs = set(pd.to_numeric(sim["num"], errors="coerce").dropna().astype(int))
    texte = st.session_state.get(cle_pronos(course)) or ""
    pronos, ref = lire_pronos(texte), lire_ref_gaby(texte)
    np_nums = {int(float(p["num"])) for p in partants if p.get("non_partant") and p.get("num") is not None}
    cites = {n for _, ns in pronos for n in ns} | set(ref[1] if ref else [])
    valide = bool(cites) and cites <= actifs | np_nums
    if valide and ref:
        ref = ("ta liste", ref[1])
    else:
        equidia = pronos_pmu(course, partants)["equidia"]
        ref = ("Equidia (liste du PMU)", equidia[1][:8]) if equidia else None
    if valide or ref:
        pronos = [(src, [n for n in ns if n in actifs]) for src, ns in pronos] if valide else []
        gdf, origine = methode_gaby(ref, calculer_consensus(pronos) if pronos else None, partants)
        ordre = consensus_course(course, partants, sim)[0] if valide else None
        return (ordre or ordre_par(sim, "p_top5")), [int(n) for n in gdf["num"]], False, gdf, origine
    connus = liste_connue(course, partants)
    gdf, _o = methode_gaby(("auto", connus), None, partants) if connus else methode_gaby(None, None, [])
    return ordre_par(sim, "p_top5"), [int(n) for n in gdf["num"]], True, gdf, connus


def chevaux_gaby(course: dict, partants: list[dict], sim: pd.DataFrame):
    """👴 L'ordre de tête + les chevaux de la méthode Gaby (liste collée, sinon automatique)."""
    ordre, gaby, auto, _gdf, _origine = gaby_course(course, partants, sim)
    return ordre, gaby, auto


def nom_archive(style: str, version: str = "strict") -> str:
    """Nom du bouton dans les 📌 et le bilan."""
    return NOMS_STYLE[style] + (f" {version}" if style == STYLES[4] else "")


def jeux_course(course: dict, n: int) -> list[tuple]:
    """Les paris vraiment proposés sur la course (tous si le PMU ne les donne pas)."""
    return perf.available_games(course if course.get("paris") else {**course, "reunion": "P"}, n)


def _tete_et_caches(ordre: list[int], caches: list[int], k: int, nb_max: int) -> list[int]:
    choisis = caches[:min(nb_max, len(caches), k)]
    return [n for n in ordre if n not in caches][:k - len(choisis)] + choisis


def tickets_par_style(course: dict, partants: list[dict], sim: pd.DataFrame, style: str, graine: int = 0,
                      version: str = "strict") -> dict[str, list[int]]:
    """Les tickets d'un bouton, pour tous les paris de la course : {nom du pari : numéros}."""
    if style == STYLES[6]:
        debut = "Performance · "
        return {k[len(debut):]: list(v) for k, v in analyser_performance(course, partants)["tickets"].items()
                if k.startswith(debut)}
    if style == STYLES[1]:
        bases, complement, _v, _e = calcul_mix(partants, sim, course)
        tete = bases + complement
    elif style == STYLES[2]:
        ordre, caches, _s, _g = chevaux_caches(course, partants, sim)
    elif style == STYLES[4]:
        sel = selection_musique(partants)
        frere = dict(composer(sel)[version]) if len(sel) >= 4 else {}
        q4 = (frere.get("Multi en 4") if version == "mixte" else (frere.get("Quinté+") or [])[:4]) or []
        frere.update({"Quarté+": q4, "Super 4": q4, "Trio": frere.get("Tiercé") or [],
                      "Simple gagnant": frere.get("Simple placé") or [], "Couplé gagnant": frere.get("Couplé placé") or []})
    elif style == STYLES[5]:
        ordre, caches, _p = chevaux_gaby(course, partants, sim)
    out = {}
    for _code, nom, k, _top, _ordre in jeux_course(course, len(sim)):
        if style == STYLES[0]:
            crit = ("p_gagne" if k == 1 or nom == "Super 4" else "p_top4" if nom == "2 sur 4" else f"p_top{k}")
            nums = ordre_par(sim, crit)[:k]
        elif style == STYLES[1]:
            nums = tete[:k]
        elif style == STYLES[2]:                         # 3 cachés au Quinté, 2 à quatre chevaux, 1 sinon
            nums = _tete_et_caches(ordre, caches, k, {5: 3, 4: 2}.get(k, 1)) if caches else []
        elif style == STYLES[3]:
            nums = tirage_pondere(sim, k, graine)
        elif style == STYLES[4]:
            nums = list(frere.get(nom) or [])
        else:                                            # Gaby : ses 2 oubliés forment le Couplé, comme sur sa feuille
            nums = _tete_et_caches(ordre, caches, k, {5: 3, 4: 2, 2: 2}.get(k, 1)) if caches else []
        if len(nums) == k and len(set(nums)) == k:
            out[nom] = nums
    return out


def archive_figee(course: dict, partants: list[dict]) -> dict | None:
    """Course partie : les pronostics 📌 gardés avant le départ (sinon None)."""
    if mode_demo or course.get("reunion") == "P" or analyse_avant_depart(course, jour, partants):
        return None
    a = st.session_state.get("archives", {}).get(cle_archive(course))
    return a if a and before_start(a, depart_de(course, jour)) else None


def tickets_figes(archive: dict, nom: str) -> dict[str, list[int]]:
    if nom == "Gaby" and any(k.startswith("Gaby auto · ") for k in archive["tickets"]):
        nom = "Gaby auto"
    debut = f"{nom} · "
    return {k[len(debut):]: v for k, v in archive["tickets"].items() if k.startswith(debut)}


def cartes_tickets(tickets: dict[str, list[int]], logique: dict[str, list[int]], petite: bool) -> list[str]:
    """Une carte par pari. Gagnant et placé avec les mêmes chevaux : une seule carte. Les 3 plus utiles d'abord."""
    couleurs = {t[1]: t[3] for t in TICKETS}
    groupes = {}
    for nom, nums in tickets.items():
        famille = nom.split()[0] if nom.startswith(("Simple ", "Couplé ")) else nom
        groupes.setdefault((famille, tuple(nums)), []).append(nom)
    voulus = ["Couplé", "Trio", "Super 4", "Simple"] if petite else ["Quinté+", "Quarté+", "Tiercé", "Trio", "Couplé", "Simple"]
    if not petite and "Tiercé" in tickets:
        voulus.remove("Trio")                            # mêmes chevaux que le Tiercé
    rang = lambda g: voulus.index(g[0][0]) if g[0][0] in voulus else 99
    cartes = []
    for (famille, nums), noms in sorted(groupes.items(), key=rang):
        titre = famille if len(noms) > 1 else noms[0]
        base = set(logique.get(noms[0], []))
        pastilles = "".join(
            f'<span class="ck-num" style="{"box-shadow:0 0 0 3px #FFD166;" if n not in base else ""}">{n}</span>'
            for n in nums)
        mise = PARIS.get("Multi" if famille == "Multi en 4" else famille)
        prix = f"{mise[1]:.2f}".replace(".00", "").replace(".", ",") + " € · " if mise else ""
        cartes.append(f'<div class="ck-ticket" style="background:{couleurs.get(famille, BLEU_FONCE)}">'
                      f'<div class="n">{titre}</div><div class="e">{prix}{REGLE_COURTE.get(titre, "")}</div>{pastilles}</div>')
    return cartes


def note_gaby(course: dict, partants: list[dict], sim: pd.DataFrame) -> str:
    """Dit clairement quelle liste sert : la tienne, celle d'Equidia (PMU) ou la liste devinée."""
    _o, _g, devinee, _t, origine = gaby_course(course, partants, sim)
    texte = st.session_state.get(cle_pronos(course)) or ""
    ref = lire_ref_gaby(texte)
    cites = {n for _, ns in lire_pronos(texte) for n in ns} | set(ref[1] if ref else [])
    absents = sorted(cites - {int(float(p["num"])) for p in partants if p.get("num") is not None})
    alerte = (f" **⚠️ Ta liste n'est pas utilisée : N°{', N°'.join(map(str, absents))} ne court pas ici.**" if absents else "")
    if devinee:
        return alerte + (" Liste automatique à la place." if absents else " Automatique, rien à coller.")
    if "Equidia (liste du PMU)" in str(origine):
        return alerte + " **✅ Liste d'Equidia chargée toute seule.**"
    return " **✅ Ta liste collée est utilisée.**"


def niveau_course(sim: pd.DataFrame) -> str:
    """🛡️ Combien de chevaux réguliers (45 % ou plus d'être dans les 3, moins de 25 % de risque de faute) ?

    Rien n'est dit à moins de 8 partants (tout le monde a une grosse chance) ni quand les cotes manquent.
    Simple information : aucun ticket n'est changé.
    """
    if len(sim) < 8 or "cote" not in sim or pd.to_numeric(sim["cote"], errors="coerce").notna().mean() < 0.8:
        return ""
    surs = sim[(sim["p_top3"] >= 0.45) & (sim["risque_faute"] < 0.25)].sort_values("p_top3", ascending=False)
    nums = [int(n) for n in surs["num"]]
    liste = " · ".join(map(str, nums))
    if len(nums) >= 3:
        return f"🛡️ **Course sûre** : {len(nums)} chevaux réguliers ({liste})."
    if nums:
        return (f"🟡 **Course moyenne** : {'2 chevaux réguliers' if len(nums) == 2 else '1 seul cheval régulier'} "
                f"({liste}). Le reste est ouvert.")
    return "⚠️ **Course floue** : aucun cheval vraiment régulier. Mieux vaut passer."


def ticket_styles(course: dict, partants: list[dict], sim: pd.DataFrame):
    """🎟️ Mon ticket : 7 boutons, la même présentation pour tous (3 cartes, autres jeux, pourquoi)."""
    cle = f"R{course.get('reunion')}C{course.get('course')}"
    st.markdown('<div class="ck-h2">🎟️ Mon ticket <span class="ck-par">choisis ton style</span></div>',
                unsafe_allow_html=True)
    style = st.radio("Style", STYLES, horizontal=True, key=f"style_{cle}", label_visibility="collapsed")
    version = "strict"
    if style == STYLES[4]:            # les deux versions du grand frère
        choix = st.radio("Version du grand frère", ["🅰️ Strict", "🅱️ Mixte"], horizontal=True, key=f"fam_{cle}")
        version = "mixte" if "Mixte" in choix else "strict"
    graine = st.session_state.setdefault(f"graine_{cle}", 1)
    archive = archive_figee(course, partants)
    if archive:
        st.caption(f"📌 Ticket figé à {archive['heure_capture']}, avant le départ.")
        tickets, logique = tickets_figes(archive, nom_archive(style, version)), tickets_figes(archive, "Logique")
    else:
        if not mode_demo and course.get("reunion") != "P" and not analyse_avant_depart(course, jour, partants):
            st.caption("🔁 Recalculé après le départ : ce n'est pas un pronostic.")
        try:
            tickets = tickets_par_style(course, partants, sim, style, graine, version)
            logique = tickets_par_style(course, partants, sim, STYLES[0])
        except Exception:  # noqa: BLE001 — ne jamais bloquer la page
            tickets, logique = {}, {}
    if not tickets:
        st.caption("Ce bouton n'avait pas de ticket gardé avant le départ." if archive else
                   {STYLES[2]: "Aucun cheval caché repéré pour cette course (pas d'outsider avec un signe fort).",
                    STYLES[5]: "👴 Pas de ticket : aucun oublié avec une cote de 30 ou moins, ou cotes pas encore publiées."}.get(
                       style, "Pas de ticket possible avec ce style pour cette course."))
        return
    phrases = {
        STYLES[0]: "Les chevaux les plus probables.",
        STYLES[1]: "Les 2 bases + les chevaux qui ont le plus de signes.",
        STYLES[2]: "Les chevaux sûrs + les chevaux cachés.",
        STYLES[3]: "Un tirage au sort : plus un cheval a de chances, plus il sort.",
        STYLES[4]: "Les 8 meilleures musiques, puis le groupe pair ou impair"
                   + (" + le meilleur de l'autre groupe." if version == "mixte" else "."),
        STYLES[5]: "Les chevaux sûrs + les oubliés aux plus petites cotes."
                   + (note_gaby(course, partants, sim) if style == STYLES[5] and not archive else ""),
        STYLES[6]: "Le sport seul : forme, distance, terrain, historique. Sans les cotes.",
    }
    st.caption(phrases[style] + ("" if style == STYLES[0] else " Entourés en jaune : absents du ticket 👍 Logique."))
    if style == STYLES[0] and not archive and (mode_demo or course.get("reunion") == "P"
                                               or analyse_avant_depart(course, jour, partants)):
        niveau = niveau_course(sim)
        if niveau:
            st.markdown(niveau)
    cartes = cartes_tickets(tickets, logique, est_petite(len(sim)))
    st.markdown(f'<div class="ck-tickets">{"".join(cartes[:3])}</div>', unsafe_allow_html=True)
    if style == STYLES[3] and not archive:
        def nouveau():
            st.session_state[f"graine_{cle}"] = st.session_state.get(f"graine_{cle}", 1) + 1
        st.button("🎲 Nouveau tirage", key=f"tirage_{cle}", on_click=nouveau)
    if style == STYLES[4] and version == "strict" and not archive:       # 🔄 le 6e cheval du groupe
        groupe = filtre_parite(selection_musique(partants))
        if len(groupe) >= 6 and "Quinté+" in tickets:
            st.markdown(f"🔄 **Remplaçant : {groupe[5]}** — à échanger contre le {tickets['Quinté+'][4]} "
                        "si ton instinct te le dit.")
    if len(cartes) > 3:
        with st.expander("➕ Autres jeux — clique pour voir"):
            st.markdown(f'<div class="ck-tickets">{"".join(cartes[3:])}</div>', unsafe_allow_html=True)
    if not archive:                   # après le départ, l'explication serait recalculée : on ne la montre pas
        with st.expander("🤖 Pronostic IA écrit — clique pour lire" if style == STYLES[0]
                         else "❓ Pourquoi ces chevaux — clique pour voir"):
            try:
                pourquoi_style(course, partants, sim, style)
            except Exception:  # noqa: BLE001
                st.caption("Explication indisponible pour cette course.")


def pourquoi_style(course: dict, partants: list[dict], sim: pd.DataFrame, style: str):
    """❓ Le détail de chaque méthode (les anciens blocs du bas de page)."""
    pastille = lambda n: f'<span class="ck-num">{n}</span>'
    texte = st.session_state.get(f"cons_texte_{jour:%Y%m%d}_R{course.get('reunion')}C{course.get('course')}") or ""
    if style == STYLES[0]:
        pronos = lire_pronos(texte)
        cites = {n for _, ns in pronos for n in ns}
        actifs = set(pd.to_numeric(sim["num"], errors="coerce").dropna().astype(int))
        fiche, resume = rediger(course, sim, calculer_consensus(pronos) if cites and cites <= actifs else None)
        st.markdown(fiche)
        st.caption("Résumé à copier :")
        st.code(resume, language=None)
    elif style == STYLES[1]:
        bases, complement, votes, avec_experts = calcul_mix(partants, sim, course)
        lignes = "".join(f'<div class="mx-l">{pastille(n)}<span>{" ".join(votes[n])}</span></div>' for n in complement)
        st.markdown(
            f'<div class="ck-mix"><div class="mx-b"><span class="mx-k">BASES</span>{"".join(map(pastille, bases))}</div>'
            f'<div class="mx-k">AVEC</div><div class="mx-c">{lignes}</div></div>', unsafe_allow_html=True)
        st.caption(("Bases : IA + presse collée. " if avec_experts else "Bases : les 2 premiers de l'IA. ")
                   + "Plus il y a de signes, plus les méthodes sont d'accord : 🤖 IA · 🗳️ presse · 💎 outsider prometteur · "
                     "💰 cote intéressante · 🎯 chasseur de places · 📈 en progression · 💸 cote en forte baisse · 👪 grand frère.")
    elif style == STYLES[2]:
        _o, caches, _s, signes = chevaux_caches(course, partants, sim)
        st.markdown("\n".join(f"- **N°{n}** {signes.get(n, '')}" for n in caches))
        st.caption("🎯 souvent 3e-5e · 📈 en progression · 💸 cote en baisse · 🤖 bien noté pour les places · 🗳️ peu cité par la "
                   "presse · 💎 mieux noté que sa cote · 🩹 course ratée avec excuse · 🏟️ conditions favorables. "
                   "Jamais une cote sous 6, jamais une base de l'IA.")
    elif style == STYLES[3]:
        st.markdown("Chaque cheval a sa part du tirage, selon ses chances d'être dans les 5 premiers :")
        t = sim[["num", "nom", "p_top5"]].sort_values("p_top5", ascending=False)
        st.dataframe(pd.DataFrame({"N°": t["num"], "Cheval": t["nom"],
                                   "Part du tirage (%)": (100 * t["p_top5"] / t["p_top5"].sum()).round(0)}),
                     hide_index=True, use_container_width=True)
        st.caption("Pas meilleur en moyenne : ça sert à varier tes tickets.")
    elif style == STYLES[4]:
        sel8 = selection_musique(partants)
        infos = {int(float(p["num"])): p for p in partants if p.get("num") is not None}
        cartes = "".join(
            f'<div class="ck-ticket" style="background:{coul}"><div class="n">{nom} ({len(g)})</div>'
            f'<div class="e">par ordre de musique</div>{"".join(map(pastille, g))}</div>'
            for nom, coul, g in (("Pairs", BLEU, [n for n in sel8 if n % 2 == 0]),
                                 ("Impairs", VERT, [n for n in sel8 if n % 2 == 1])))
        st.markdown(f'<div class="ck-tickets">{cartes}</div>', unsafe_allow_html=True)
        groupe = filtre_parite(sel8)
        st.caption(f"Groupe retenu : les **{'pairs' if groupe and groupe[0] % 2 == 0 else 'impairs'}** "
                   "(le plus nombreux ; à égalité, celui de la meilleure musique).")
        etiquette = {"F": "⭐ Favori", "O": "🔷 Outsider", "T": "💣 Tocard", "?": "— sans cote"}
        st.dataframe(pd.DataFrame([{
            "N°": n, "Cheval": infos.get(n, {}).get("nom"), "Cote": infos.get(n, {}).get("cote"),
            "Profil": etiquette[profil_cote(infos.get(n, {}).get("cote"))], "Musique": infos.get(n, {}).get("musique"),
        } for n in sel8]), hide_index=True, use_container_width=True)
    elif style == STYLES[5]:
        _ordre, _gaby, devinee, gdf, origine = gaby_course(course, partants, sim)
        recu = pronos_pmu(course, partants)
        liste = sorted(origine) if devinee else (recu["equidia"] or ("", []))[1][:8] if "du PMU" in str(origine) else []
        if liste:
            st.markdown(("**1. Les chevaux connus** (devinés : favoris du matin + meilleurs sur le papier) : " if devinee
                         else "**1. La liste d'Equidia** : ") + " · ".join(map(str, liste)))
        st.markdown(("**2. Les oubliés avec les plus petites cotes :**\n\n" if liste else "")
                    + "\n".join(f"- 👴 **N°{int(x['num'])} {esc(x['nom'])}** · cote {x['cote']:g}" for _, x in gdf.iterrows()))
        st.caption("Pour la vraie méthode de Gaby, colle la liste d'Equidia dans 🗳️ Consensus (« Gaby: 3 2 14 … »)." if devinee else
                   f"Les 3 plus petites cotes (30 au plus) des chevaux {origine}.")
        st.caption(f"Equidia au PMU : {recu['etat']}.")
    else:
        details_performance(analyser_performance(course, partants))


def plie(titre: str, cle: str) -> bool:
    """Section repliée — on l'ouvre d'un clic."""
    return st.toggle(f"{titre} — clique pour voir", value=False, key=f"plie_{cle}")

@st.cache_data(ttl=45, show_spinner=False, max_entries=30)
def _performance_calc(course, partants, hidden, snapshot, day, minute, _now):
    return perf.analyse(course, partants, hidden=hidden, snapshot=snapshot,
                        day=day, now=_now)

def analyser_performance(course, partants):
    live=not mode_demo and course.get("reunion")!="P" and analyse_avant_depart(course,jour,partants)
    snapshot=snapshot_live_valide(course,partants) if live else None
    try:
        hidden=analyse_hidden(course,partants)["candidates"]
    except Exception:
        hidden=[]
    maintenant=dt.datetime.now(PARIS_TZ)
    # Cache only within minute; strict snapshot acceptance also checks race deadline.
    return _performance_calc(course,partants,tuple(hidden),snapshot,jour.isoformat(),maintenant.strftime("%Y%m%d%H%M"),maintenant)

def details_performance(r: dict):
    """📊 Critères et chances du moteur Performance."""
    hist = sum(x["history"] > 0 for x in r["rows"])
    st.caption(f"Profil {r['profile']} · historiques détaillés : {hist}/{len(r['rows'])}")
    colonnes = [{"N°": x["num"], "Cheval": x["nom"], "Note": round(100 * x["score"], 1),
                 "1er (%)": round(100 * x["top1"], 1), "Top 3 (%)": round(100 * x["top3"], 1),
                 "Top 5 (%)": round(100 * x["top5"], 1), "Couverture (%)": round(100 * x["coverage"], 1),
                 "Historiques": x["history"],
                 **{k: round(100 * v, 1) if v is not None else None for k, v in x["factors"].items()}}
                for x in r["rows"]]
    st.dataframe(pd.DataFrame(colonnes), hide_index=True, use_container_width=True)
    st.caption("Poids des critères : " + " · ".join(f"{k} {100 * v:.0f} %" for k, v in r["weights"].items())
               + ". Critère inconnu = neutre. Chances calculées par l'appli, pas des garanties.")


def afficher_analyse(course: dict, partants: list[dict], poids: dict, poids_marche: float):
    """Calcule les scores, simule la course et affiche tickets + chevaux prometteurs."""
    restaurer_pronos(course)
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
    if poids_marche>0:
        cotes_valides=sum(pd.notna(v) and float(v)>1 for v in pd.to_numeric(sim.get("cote",pd.Series(dtype=float)),errors="coerce"))
        if cotes_valides*2<nb_partants: st.caption("Cotes majoritairement absentes : IA technique sans marché.")
        elif cotes_valides<nb_partants: st.caption("Cotes incomplètes : poids minimal du marché pour les cotes absentes.")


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
    mon_ticket=st.container()
    panneau_hidden(course,partants)
    with mon_ticket:
        ticket_styles(course,partants,sim)
        if est_petite(nb_partants) and not archive_figee(course, partants):
            with st.expander("💡 Conseil petite course — clique pour voir"):
                conseil_petite_course(course,sim)
    bloc_consensus(course,partants)
    archiver_pronostics(course, partants, sim)
    afficher_archives()
    cle = f"R{course.get('reunion')}C{course.get('course')}"
    # ----- outils (pliés)
    st.markdown('<div class="ck-h2">🧰 Pour aller plus loin</div>', unsafe_allow_html=True)
    calculateur_champ(course, sim)
    afficher_comparateurs(course, partants)

    # ----- chevaux prometteurs
    if plie("🎯 Chevaux prometteurs", f"prometteurs_{cle}"):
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
        st.session_state.pop("hidden_snapshots",None)
        st.session_state.pop("hidden_attempts",None)
        st.session_state["capture_pending"]=st.session_state.get("vue_course")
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
    st.session_state["capture_pending"] = vue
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


@st.cache_data(ttl=20, show_spinner=False)
def _programme_frais(jour_: dt.date) -> list[dict]:
    """Programme relu pendant une course, sans attendre les 10 minutes habituelles."""
    try:
        return [norm_course(c) for c in pmu.lister_courses(pmu.get_programme(jour_))]
    except Exception:  # noqa: BLE001 — on réessaiera au prochain passage
        return []


def etat_course(c: dict) -> tuple:
    return tuple(c.get("arrivee") or []), bool(c.get("arrivee_officielle"))


def doit_recharger(etat_vu: tuple, avant_depart_vu: bool, frais: dict | None, depart: dt.datetime, maintenant: dt.datetime) -> bool:
    """La page doit changer si le départ vient d'avoir lieu, ou si l'arrivée est tombée ou devenue officielle."""
    if avant_depart_vu:
        return maintenant >= depart
    return bool(frais and frais.get("arrivee") and etat_course(frais) != etat_vu)


def surveiller_course(course: dict, partants: list[dict]):
    """⏳ Met la page à jour toute seule : au départ, puis à l'arrivée (contrôle toutes les 30 secondes)."""
    depart, maintenant = depart_de(course, jour), dt.datetime.now(PARIS_TZ)
    if mode_demo or course.get("reunion") == "P" or depart is None or course.get("arrivee_officielle"):
        return
    if maintenant > depart + dt.timedelta(minutes=90):
        return
    avant = analyse_avant_depart(course, jour, partants, maintenant)
    st.session_state["guet_page"] = True                 # la page vient d'être dessinée : rien à contrôler encore

    def guetter():
        if not st.session_state.pop("guet_page", False):
            t = dt.datetime.now(PARIS_TZ)
            frais = None if avant else next((c for c in _programme_frais(jour) if id_course(c) == id_course(course)), None)
            if doit_recharger(etat_course(course), avant, frais, depart, t):
                charger_courses_v3.clear()
                charger_partants.clear()
                st.rerun(scope="app")
        if not avant:
            st.caption(f"⏳ {'Arrivée provisoire' if course.get('arrivee') else 'Arrivée attendue'} : la page se met à jour "
                       f"toute seule (dernier contrôle {dt.datetime.now(PARIS_TZ):%H:%M:%S}).")

    attente = max(5, int((depart - maintenant).total_seconds()) + 2) if avant else 30
    st.fragment(guetter, run_every=attente)()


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
    surveiller_course(course, partants)
    depart=depart_de(course,jour)
    retrospective=not analyse_avant_depart(course,jour,partants)
    if retrospective:
        archive=st.session_state.get("archives",{}).get(cle_archive(course))
        if archive and before_start(archive,depart):
            st.success(f"📌 Course partie : tu vois les pronostics gardés à {archive['heure_capture']}, avant le départ.")
            with st.expander("📌 Pronostics réellement gardés avant départ — voir tous les tickets", expanded=False):
                st.caption(f"Capture : {archive.get('horodatage') or archive.get('heure_capture')}")
                for label,seq in archive["tickets"].items():
                    st.write(f"{label} : {' · '.join(map(str,seq)) or 'Aucun cheval'}")
        else:
            st.warning("🔁 ANALYSE RÉTROSPECTIVE — course partie et aucun pronostic gardé avant. Les tickets sont recalculés maintenant : ils ne prouvent rien.")
    # Same interface before and after the race. Only archiving is disabled after departure.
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

    restaurer_archives()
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
    dispo=set(course.get("paris") or [])
    def autorise(r):
        code="QUINTE" if r[0].startswith("Groupe") else ("TIERCE" if r[0].startswith("Tiercé") else "COUPLE")
        k={"QUINTE":5,"TIERCE":3,"COUPLE":2}[code]
        return code in dispo and len(r[1])==k
    gardees, vues = [], set()
    for r in sorted((r for r in res if autorise(r)), key=lambda r: ordre[r[0]]):
        if frozenset(r[1]) not in vues:                  # mêmes chevaux dans un autre ordre : une seule fois
            vues.add(frozenset(r[1]))
            gardees.append(r)
    return gardees


EXEMPLE_SELECTIONS = "Groupe 1 : 9 3 4 12 5\nGroupe 2 : 4 9 12 3 13\nTiercé 1 : 9 3 4\nTiercé 2 : 4 9 12\nMon ticket : 4 9 6 14 12 3 5"


def detail_course(courses: list[dict]):
    """Arrivée officielle d'une course, contrôle de tes sélections et cumul de ton test."""
    st.markdown('<div class="ck-h2">🔍 Une course en détail <span class="ck-par">contrôle de tes sélections</span></div>',
                unsafe_allow_html=True)
    restaurer_archives()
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
        st.caption("🔁 Recalcul sur données actuelles, non compté comme pronostic avant départ.")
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
    if partants and arrivee:
        try:
            extra.extend((f"🔁 {nom}",nums) for nom,nums in analyser_performance(c,partants)["tickets"].items() if nom.startswith("Performance · "))
        except (ValueError,TypeError,KeyError) as err:
            st.caption(f"Performance indisponible pour cette course : {err}")
    selections = ([(f"📌 {nom}", nums) for nom, nums in archive["tickets"].items()] if archive else []) \
        + [(f"🔁 🤖 {nom}", nums) for nom, nums, _ in ia] + extra \
        + [(f"👤 {n}", nums) for n, nums in lire_pronos(texte)]
    if not (selections and arrivee):
        return

    resultats = []
    for nom, nums in selections:
        v = verifier_selection(nums, arrivee, par_num)
        nom_brut=nom.removeprefix("📌 ").removeprefix("🔁 ")
        taille=sum(not p.get("non_partant") for p in partants) or int(c.get("partants") or 0)
        np_selection=any(par_num.get(n,{}).get("non_partant") for n in nums)
        ev=None if np_selection or c.get("arrivee_ex_aequo") else perf.evaluate(nom_brut,nums,arrivee,taille)
        if ev is not None:
            v["dans_les_k"]=ev["hits"]
            v["verdict"]="✅ Objectif sportif complet" if ev["complete"] else "❌ Objectif sportif non complet"
        elif nom_brut.split(" · ",1)[0] in perf.FAMILIES:
            v["verdict"]="Non évalué — arrivée incomplète, ex æquo ou non-partant"
        resultats.append({"Sélection": nom, "Chevaux": " ".join(map(str, nums)),
                          "Bons": f"{v['dans_les_k']} / {len(nums)}", "Dans les 5": v["dans_les_5"],
                          "Résultat": v["verdict"], "Places 3–5": evaluation(nums,arrivee)["places35"], "Gagnant": evaluation(nums,arrivee)["gagnant"], "Place de chaque cheval": v["places"],
                          "_k": len(nums), "_bons": v["dans_les_k"]})
    complets = sum(r["Résultat"].startswith("✅") for r in resultats)
    meilleur = max(resultats, key=lambda r: r["Dans les 5"]) if resultats else None
    if meilleur:
        st.markdown(f'<div class="ck-touch">🎯 Meilleure couverture brute : <b>{esc(meilleur["Sélection"])}</b> — '
                    f'{meilleur["Dans les 5"]} cheval(aux) dans les 5 premiers'
                    f'<small>Objectif : 3 à 4 chevaux dans l\'arrivée · {complets} ticket(s) complet(s) sur {len(resultats)}</small></div>',
                    unsafe_allow_html=True)
    with st.expander(f"📊 Toutes les stratégies comparées à l'arrivée ({len(resultats)}) — clique pour voir"):
        st.dataframe(pd.DataFrame(resultats).drop(columns=["_k", "_bons"]), hide_index=True, use_container_width=True)

    histo = st.session_state.setdefault("historique_test", [])
    prospectifs=[r for r in resultats if r["Sélection"].startswith("📌 ") and not r["Résultat"].startswith("Non évalué")] if before_start(archive,depart_de(c,jour)) and not manuel.strip() and c.get("arrivee_officielle") and not c.get("arrivee_ex_aequo") else []
    if not prospectifs:st.caption("Cumul prospectif : archive avant départ et arrivée définitive sans ex æquo requises.")
    if st.button("💾 Enregistrer ce résultat", key="det_save",disabled=not bool(prospectifs)):
        cle_course = f"{jour:%d/%m/%Y} R{c['reunion']}C{c['course']}"
        histo[:] = [h for h in histo if h["Course"] != cle_course]      # pas de doublon si on réenregistre
        for r in prospectifs:
            histo.append({"Course": cle_course, "Hippodrome": c["hippodrome"], "Sélection": r["Sélection"],
                          "Chevaux": r["Chevaux"], "Arrivée": " ".join(map(str, arrivee[:5])),
                          "Nb chevaux": r["_k"], "Bons": r["_bons"], "Dans les 5": r["Dans les 5"], "Places 3–5": r["Places 3–5"], "Gagnant": r["Gagnant"], "Prospectif": True,
                          "Complet": r["Résultat"].startswith("✅")})
        autres = [h for h in _memoire()["resultats"] if h["Course"] not in {x["Course"] for x in histo}]
        _memoire()["resultats"][:] = (autres + histo)[-20000:]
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
        if "Prospectif" not in df:df["Prospectif"]=False
        valid=df[df["Prospectif"].astype(str).str.lower().isin(["true","1","oui"])].copy()
        if len(valid)!=len(df):st.caption("Anciens résultats non prospectifs exclus du cumul, conservés à l'export.")
        if not valid.empty:
            for col in ("Places 3–5","Gagnant"):
                if col not in valid:valid[col]=float("nan")
            comparaison=perf.comparable_summary(valid.to_dict("records"))
            if comparaison:
                st.markdown("**Tes boutons comparés — mêmes courses, par jeu**")
                st.dataframe(pd.DataFrame(comparaison),hide_index=True,use_container_width=True)
                st.caption("Intersection des courses archivées pour les méthodes présentes ; une fréquence de succès sportive, pas un taux de gain financier.")
            else:
                st.caption("Comparaison directe des nouveaux moteurs : il faut au moins deux méthodes enregistrées sur les mêmes courses et le même jeu.")
            cumul = valid.groupby("Sélection").agg(
            Courses=("Course", "nunique"), Moyenne_bons=("Bons", "mean"), Chevaux=("Nb chevaux", "mean"),
            Complet=("Complet", "mean"), Dans_les_5=("Dans les 5", "mean"), Places_3_5=("Places 3–5", "mean"), Gagnants=("Gagnant","sum")).reset_index()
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


def lire_collage(texte: str):
    """Page ZEturf entière ou liste « une ligne par cheval ». Renvoie (tableau, discipline, infos)."""
    chevaux, infos = lire_page(texte)
    if chevaux:
        noms = {v: k for k, v in COLS_SAISIE.items()}
        lignes = [{**{col: None for col in COLS_SAISIE}, **{noms[k]: v for k, v in c.items()}} for c in chevaux]
        lettres = re.findall(r"[a-z]", "".join(c["musique"] for c in chevaux))
        disc = infos.get("discipline") or (LETTRE_VERS_DISC.get(max(set(lettres), key=lettres.count)) if lettres else None)
        return pd.DataFrame(lignes), disc, infos
    if est_page_zeturf(texte):          # page reconnue mais illisible : surtout ne rien inventer
        return None, None, {}
    return (*lire_liste(texte), {})


def onglet_ma_course():
    st.caption("Colle ici une course **hors PMU** (la page ZEturf entière, sans rien trier), puis clique sur ✨ Analyser.")
    with st.expander("ℹ️ Comment faire — clique pour lire"):
        st.markdown("Les courses du **PMU** sont déjà toutes dans **🏇 Courses du jour**, rien à saisir. "
                    "Cet onglet sert seulement pour une course **hors PMU** (ZEturf « EXCLU », course étrangère…).\n\n"
                    "**Sur ordinateur :** ouvre la course sur ZEturf, puis **Ctrl + A** et **Ctrl + C**. "
                    "Clique dans la case ci-dessous, fais **Ctrl + V**, puis touche ✨ Analyser. "
                    "L'appli garde les chevaux et jette le reste.\n\n"
                    "**Sinon :** une ligne par cheval (N° Nom Musique Cote).")
    texte = st.text_area("Liste des partants", key="liste_collee", height=170, label_visibility="collapsed",
                         placeholder="Colle ici la page ZEturf entière\n\nou une ligne par cheval : N° Nom Musique Cote\n"
                                     "1 GONELLI 3p 1p 1p 6p 7p 7.2\n2 MACALLAN 7p 4p 3p 5p 1p 15.4")
    if st.button("✨ Analyser cette course", key="btn_coller", type="primary"):
        tableau, disc, infos = lire_collage(texte)
        if tableau is None:
            st.warning("Je n'ai pas trouvé les chevaux. Copie la page depuis un **ordinateur**, là où on voit la liste "
                       "des partants, ou écris une ligne par cheval en commençant par son numéro.")
            st.session_state.pop("course_collee", None)
        else:
            st.session_state["course_collee"] = (tableau, disc, infos)
    if "course_collee" not in st.session_state:
        return

    tableau, disc, infos = st.session_state["course_collee"]
    if disc and infos:
        discipline = disc
    elif disc:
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
        "drapeau": "📋", "discipline": discipline, "distance": None,
        "partants": sum(1 for p in partants if not p["non_partant"]),
    })
    if infos:
        course.update({k: infos[k] for k in ("hippodrome", "heure", "nom", "distance", "terrain", "corde") if infos.get(k)})
        if infos.get("r"):
            course["course"], course["rc"] = f"{infos['r']}-{infos['c']}", (infos["r"], infos["c"])
        absents = [str(p["num"]) for p in partants if p["non_partant"]]
        sans_cote = [str(p["num"]) for p in partants if not p["non_partant"] and pd.isna(p.get("cote"))]
        st.success(f"✅ Page ZEturf lue : **{course['partants']} partants**"
                   + (f", {len(absents)} non-partant{'s' if len(absents) > 1 else ''} écarté{'s' if len(absents) > 1 else ''} "
                      f"({', '.join(absents)})" if absents else "") + ".")
        if sans_cote:
            st.warning(f"Pas de cote trouvée pour : {', '.join(sans_cote)}.")
        if infos.get("date") and infos["date"] != f"{dt.datetime.now(PARIS_TZ):%d/%m/%Y}":
            st.warning(f"⚠️ Cette page date du {infos['date']}, pas d'aujourd'hui.")
        st.caption("Cotes du moment où tu as copié la page : recopie-la juste avant le départ si elles ont bougé.")
    st.divider()
    fiche_course(course)
    afficher_analyse(course, partants, poids, poids_marche)





# ================================================================ onglet 3 : consensus

EXEMPLE_PRONOS = "EXEMPLE (à effacer, colle tes pronos) :\nZEturf IA : 5 3 7 1 11 6 15\nZEturf prono : 7 6 1 5 11 3 15 14\nEquidia : 7 5 6 3 15 1 11 8\nJournal : 5 7 6 1 3 14 11 2"


@st.cache_resource(show_spinner=False)
def _pronos_gardes() -> dict:
    """Listes collées, gardées sur le serveur : elles survivent au changement de page, de session et d'appareil
    (jusqu'au prochain redémarrage de l'appli)."""
    return {}


def cle_pronos(course: dict) -> str:
    return f"cons_texte_{jour:%Y%m%d}_R{course.get('reunion')}C{course.get('course')}"


def garder_pronos(cle: str):
    """Enregistre la liste dès qu'elle change (ou l'oublie si la case est vidée)."""
    gardes, texte = _pronos_gardes(), (st.session_state.get(cle) or "")[:4000]
    if texte.strip():
        gardes.pop(cle, None)
        gardes[cle] = texte
        while len(gardes) > 200:                       # les plus anciennes partent d'abord
            gardes.pop(next(iter(gardes)))
    else:
        gardes.pop(cle, None)


def effacer_pronos(cle: str):
    st.session_state[cle] = ""
    _pronos_gardes().pop(cle, None)


def remplir_pronos(cle: str, presse: dict):
    """📥 Met les listes du PMU dans la case (Equidia en tête, comme référence de Gaby)."""
    lignes = ["Gaby: " + " ".join(map(str, presse["equidia"][1][:8]))] if presse["equidia"] else []
    lignes += [" ".join(s.replace(":", " ").split()) + " : " + " ".join(map(str, n[:8])) for s, n in presse["avis"]]
    st.session_state[cle] = "\n".join(lignes)
    garder_pronos(cle)


def restaurer_pronos(course: dict):
    """Remet la liste collée et le réglage quand Streamlit les a oubliés (page quittée, téléphone en veille…)."""
    cle = cle_pronos(course)
    if cle not in st.session_state and cle in _pronos_gardes():
        st.session_state[cle] = _pronos_gardes()[cle]
    if "cons_poids" not in st.session_state and "cons_poids_garde" in st.session_state:
        st.session_state["cons_poids"] = st.session_state["cons_poids_garde"]


def bloc_consensus(course, partants):
    """🗳️ Consensus de la presse (comptage des journaux), avec le mode d'emploi pour tout le monde."""
    st.markdown('<div class="ck-h2">🗳️ Consensus de la presse <span class="ck-par">croisé avec l\'IA Kamusona</span></div>',
                unsafe_allow_html=True)
    with st.expander("❓ Comment faire — clique pour lire le mode d'emploi (4 étapes)"):
      st.markdown(
        "**Comment faire, en 4 étapes :**\n"
        "1. Sur Google, tape **« pronostics presse quinté »** et la date du jour (ex. *pronostics presse quinté 17 décembre*).\n"
        "2. Ouvre un site qui regroupe les journaux : **Fréquence Turf**, **Turfoo** ou **Canalturf**.\n"
        "3. Recopie les numéros de chaque journal, **une ligne par journal** : `Nom : numéros dans l'ordre` "
        "(ex. `Equidia : 7 5 6 3 15 1 11 8`).\n"
        "4. Colle tout dans la case ci-dessous et clique sur **🗳️ Calculer le consensus**.\n\n"
        "Les numéros cités le plus souvent passent devant, puis l'appli les croise avec l'avis de l'**IA Kamusona**.")
    cle_cons = cle_pronos(course)
    texte = st.text_area("Pronostics (une ligne par journal)", height=170, key=cle_cons,
                         on_change=garder_pronos, args=(cle_cons,),
                         placeholder=EXEMPLE_PRONOS,
                         help="Format : Nom de la source : numéros dans l'ordre. "
                              "Le 1er cité vaut 8 points, le 2e 7 points… le 8e 1 point.")
    presse = pronos_pmu(course, partants)
    if presse["avis"] and not texte.strip():
        st.button(f"📥 Remplir avec la presse du PMU ({len(presse['avis'])})", key="cons_pmu",
                  on_click=remplir_pronos, args=(cle_cons, presse))
    # des boutons, pas un curseur : le doigt ne peut plus le bouger en faisant défiler la page
    choix_poids = st.radio("Poids de l'avis de l'IA Kamusona", [100, 80, 60, 40, 20, 0], horizontal=True, key="cons_poids",
                           format_func=lambda v: {100: "100 · IA seule", 0: "0 · presse seule"}.get(v, str(v)),
                           help="100 = l'IA seule choisit les chevaux de tête · plus bas = la presse compte plus")
    st.session_state["cons_poids_garde"] = choix_poids
    poids_moteur = choix_poids / 100
    st.button("🗳️ Calculer le consensus", key="cons_go")
    if not texte.strip():
        st.caption("Astuce : plus tu colles de sources différentes (au moins 4), plus le consensus est fiable.")
        return
    st.caption("✅ Liste enregistrée : elle reste là si tu changes de page ou de réglage.")
    st.button("🗑️ Effacer la liste", key="cons_effacer", on_click=effacer_pronos, args=(cle_cons,))

    pronos = lire_pronos(texte)
    if not pronos:
        ref = lire_ref_gaby(texte)
        if ref:                                   # seulement la ligne « Gaby: » : on montre quand même la méthode
            st.success("👴 Liste Gaby prise en compte : regarde le bouton 👴 Gaby dans 🎟️ Mon ticket.")
            st.caption("Ajoute aussi les pronos de la presse pour avoir le consensus complet.")
            return
        st.warning("Aucun pronostic reconnu. Exemple de ligne :  ZEturf : 7 6 1 5 11")
        return
    np_nums = {int(float(p["num"])) for p in partants if p.get("non_partant") and p.get("num") is not None}
    retires = sorted({n for _, nums in pronos for n in nums} & np_nums)
    if np_nums:
        cites = f" (cités par la presse : {', '.join(f'N°{n}' for n in retires)})" if retires else ""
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
        if absents or (course.get("partants") and len(partants) != course["partants"]):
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
    oublies = final[final["etiquette"] == "🎯 Oublié par la presse"]
    mefiance = final[final["etiquette"] == "⚠️ Le moteur s'en méfie"]
    if len(oublies) or len(mefiance):
      with st.expander(f"💡 Pour maximiser : {len(oublies) + len(mefiance)} cheval(aux) à surveiller — clique pour lire"):
        for _, r in oublies.iterrows():
            st.markdown(f"🎯 **N°{int(r['num'])} {esc(r['nom'] or '')}** : le moteur le classe "
                        f"**{int(r['rang_moteur'])}e**, mais presque aucun journal ne le cite. "
                        "C'est le genre de cheval qui fait monter les rapports : à mettre en **complément**.")
        for _, r in mefiance.iterrows():
            st.markdown(f"⚠️ **N°{int(r['num'])} {esc(r['nom'] or '')}** : beaucoup de journaux le citent, "
                        f"mais le moteur ne le classe que **{int(r['rang_moteur'])}e**. "
                        "Prudence si tu en fais une base.")
    # ----- v38 : 🔎 radar outsiders (ne compte pas dans le consensus)
    radar = radar_outsiders(cons_presse, partants, sim)
    afficher_radar(radar)
    st.caption("🔎 Radar presse : comparaison secondaire. Les chevaux cachés viennent du radar principal.")

    st.caption("ℹ️ Le consensus repère les chevaux sûrs, mais les favoris rapportent peu. "
               "Les gros rapports viennent souvent d'un cheval oublié.")

    with st.expander("📰 Détail par source"):
        st.dataframe(final[["num", "sources"]], hide_index=True, use_container_width=True,
                     column_config={"num": "N°", "sources": "Cité par (place)"})



def cle_hidden(course):
    return f"{jour.isoformat()}-{id_course(course)}"

@st.cache_data(ttl=45, show_spinner=False, max_entries=30)
def _hidden_result(partants,tech,texte,snapshot,bases):
    return classer_hidden(partants,tech,texte,snapshot,bases=bases)

def analyse_hidden(course,partants):
    live=not mode_demo and course.get("reunion")!="P" and analyse_avant_depart(course,jour,partants)
    tech=analyser(course,partants,poids,0.)
    texte=st.session_state.get(f"cons_texte_{jour:%Y%m%d}_R{course.get('reunion')}C{course.get('course')}","")
    # Never pass an expired live snapshot into the strict pre-start model.
    # Retrospective mode uses the independent technical calculation on currently available data.
    snapshot=snapshot_live_valide(course,partants) if live else None
    bases=ordre_par(analyser(course,partants,poids,poids_marche),"p_top2")[:2] if not tech.empty else []
    return _hidden_result(partants,tech,texte,snapshot,tuple(bases))

def identite_partants(partants):
    """Signature des partants actifs : réutilisation uniquement pour le même peloton."""
    return tuple(sorted((int(float(p["num"])),nom_normalise(p.get("nom")))
                        for p in partants if p.get("num") is not None and not p.get("non_partant")))

def snapshot_live_valide(course,partants,snapshot=None):
    """N'expose jamais une capture incompatible ou hors délai aux deux moteurs."""
    if mode_demo or course.get("reunion")=="P" or not analyse_avant_depart(course,jour,partants):
        return None
    if snapshot is None:
        snapshot=st.session_state.get("hidden_snapshots",{}).get(cle_hidden(course))
    if not snapshot:
        return None
    try:
        snapshot_validate(snapshot)
        maintenant=dt.datetime.now(PARIS_TZ)
        if snapshot.get("race_id")!=cle_hidden(course) or not snapshot_date(snapshot["as_of"])<=maintenant<snapshot_date(snapshot["start_at"]):
            return None
        if snapshot_date(snapshot["start_at"]).astimezone(PARIS_TZ).replace(second=0,microsecond=0)!=depart_de(course,jour):
            return None
        if tuple(sorted((int(h["num"]),nom_normalise(h.get("nom"))) for h in snapshot_actifs(snapshot)))!=identite_partants(partants):
            return None
        return snapshot
    except (ValueError,TypeError,KeyError,OverflowError):
        return None

def charger_historiques_auto(course,partants,forcer=False):
    """Une tentative par course/peloton dans la session ; relance explicite possible."""
    if mode_demo or course.get("reunion")=="P" or not analyse_avant_depart(course,jour,partants):
        return None
    cle=cle_hidden(course)
    bank=st.session_state.setdefault("hidden_snapshots",{})
    essais=st.session_state.setdefault("hidden_attempts",{})
    identite=(course.get("heure"),identite_partants(partants))
    ancien=essais.get(cle,{})
    existant=snapshot_live_valide(course,partants)
    now=dt.datetime.now(PARIS_TZ)
    recent=ancien.get("at") and now-ancien["at"]<dt.timedelta(minutes=10)
    if not forcer and ancien.get("identite")==identite and recent:
        return existant
    # Invalidate old data before fetching; do not loop on a failed or empty response.
    bank.pop(cle,None)
    essais[cle]={"identite":identite,"message":None,"at":now}
    try:
        with st.spinner("🟠 Chargement automatique des performances détaillées PMU…" if not forcer else "🟠 Actualisation des performances détaillées PMU…"):
            brut=bounded_history(collect_loaded,jour,course,partants)
            capture=snapshot_live_valide(course,partants,brut)
            if capture is None:
                raise ValueError("Capture incompatible avec les partants ou le délai avant départ.")
        bank[cle]=capture
        essais[cle]["at"]=dt.datetime.now(PARIS_TZ)
        essais[cle]["message"]=capture.get("history_notice")
        return capture
    except Exception as e:
        essais[cle]["message"]=f"Historiques non disponibles ({type(e).__name__})."
        return None

def panneau_hidden(course,partants):
    live=not mode_demo and course.get("reunion")!="P" and analyse_avant_depart(course,jour,partants)
    if live:
        # A manual click and an expired cache cause only one request.
        retry=st.button("🔄 Actualiser",key="hh_"+cle_hidden(course),help="Relancer les historiques de cette course")
        capture=charger_historiques_auto(course,partants,forcer=retry)
        if not analyse_avant_depart(course,jour,partants):
            capture=None
            st.info("Départ atteint pendant le chargement : consultation rétrospective seulement.")
        else:
            total=len(identite_partants(partants))
            n=sum(any(p.get("discipline")==capture["discipline"] for p in h.get("history",[]))
                  for h in snapshot_actifs(capture)) if capture else 0
            if total and n==total:
                st.success(f"🟢 Historiques : {n}/{total} · chargés à {snapshot_date(capture['as_of']).astimezone(PARIS_TZ):%H:%M}")
            elif n:
                st.warning(f"🟠 Historiques : {n}/{total} · chargés à {snapshot_date(capture['as_of']).astimezone(PARIS_TZ):%H:%M} (partiels)")
            else:
                st.warning(f"🔴 Historiques détaillés indisponibles : 0/{total}. Analyse technique disponible sans historique détaillé.")
            notice=st.session_state.get("hidden_attempts",{}).get(cle_hidden(course),{}).get("message")
            if notice:
                st.caption(notice+" Tu peux réessayer avec le bouton ci-dessus.")
    archive=archive_figee(course,partants)
    if archive:
        nums=archive["tickets"].get("🔎 Radar (chevaux détectés)",[])
        st.markdown(f"**🔎 Radar figé à {archive['heure_capture']} :** "+(" · ".join(map(str,nums)) if nums else "aucun cheval caché"))
        return
    try:
        resume=analyse_hidden(course,partants)
        nums=resume["candidates"]
        st.markdown("**🔎 Radar Hidden Horse :** "+(" · ".join(map(str,nums)) if nums else "Aucun profil qualifié"))
    except Exception:
        st.caption("Radar indisponible.")
    with st.expander("Historiques et critères du radar — clique pour voir"):
        if not mode_demo and course.get("reunion")!="P" and not analyse_avant_depart(course,jour,partants):
            st.caption("🔁 Radar technique rétrospectif : données actuelles. La capture détaillée avant départ n'est pas recréée.")
        try:
            r=analyse_hidden(course,partants)
        except Exception as e:
            st.warning(f"Radar indisponible : {e}. Actualise les partants et les historiques.")
            return
        st.caption("Historique détaillé" if r["historical"] else "Mode technique : musique et données de carrière, sans historique détaillé exploitable.")
        st.caption(f"{r['sources']} sources presse exploitables · 3 sources minimum pour qualifier un profil peu cité.")
        if r["rows"]:
            st.dataframe(pd.DataFrame([{"N°":x["num"],"Cheval":x["nom"],"3–5 estimé (%)":round(100*x["p35"],1),
                "Cote":x["cote"],"Rang technique":x["rang_tech"],"Rang cote":x["rang_cote"],
                "Rang presse":x["rang_presse"],"Historique":x["history"],"Signes":" · ".join(x["signes"]),
                "Radar":"Retenu" if x["num"] in r["candidates"] else ("Réserve" if x["qualifie"] else "Non qualifié")}
                for x in r["rows"]]),hide_index=True,use_container_width=True)
        st.caption("Estimations heuristiques non calibrées. Aucun cheval ajouté artificiellement.")

def chevaux_caches(course: dict, partants: list[dict], sim: pd.DataFrame):
    r=analyse_hidden(course,partants)
    ordre,_nb=consensus_course(course,partants,sim)
    ordre=ordre or ordre_par(sim,"p_top5")
    signes={x["num"]:" ".join(v.split(" ")[0] for v in x["signes"]) for x in r["rows"] if x["num"] in r["candidates"]}
    return ordre,r["candidates"],"radar indépendant",signes


def afficher_radar(radar: pd.DataFrame):
    """🔎 Radar outsiders : chevaux hors du top 8 de la presse avec au moins un signe fort."""
    titre = f"🔎 Radar presse ({len(radar)}) — détail secondaire"
    with st.expander(titre):
        if radar is None or radar.empty:
            st.markdown("Aucun cheval hors du top 8 de la presse n'a de signe fort aujourd'hui. "
                        "(Les cotes manquent souvent le matin : recalcule 25 minutes avant le départ.)")
            return
        for _, r in radar.iterrows():
            presse = (f"{int(r['rang_presse'])}e de la presse, cité {int(r['citations'])} fois"
                      if pd.notna(r["rang_presse"]) else "cité par aucun journal")
            cote = f" · cote {r['cote']:.1f}".replace(".0", "") if pd.notna(r["cote"]) else ""
            st.markdown(f"🔎 **N°{int(r['num'])} {esc(r['nom'])}** ({presse}{cote}) : " + " · ".join(r["signes"]))
        nums = " ".join(str(int(n)) for n in radar["num"])
        st.markdown("À coller dans **🏁 Arrivées → Tes propres sélections** pour suivre le test :")
        st.code(f"Radar outsiders : {nums}", language=None)
        st.caption("Règles fixes : hors du top 8 de la presse, et au moins un signe parmi 💶 cote parmi les 6 plus "
                   "basses, 🤖 6 premiers du moteur, 🩹 dernière course ratée mais 2 fois dans les 5 avant, "
                   "🎯 au moins 3 fois 3e-5e sur ses 8 dernières courses, 📈 en progression course après course. "
                   "(La méthode 👴 Gaby a son bouton dans 🎟️ Mon ticket.) "
                   "C'est un test pour les places (3e à 5e), pas une garantie : le radar ne change pas le consensus.")


def cle_archive(course: dict) -> str:
    return f"{jour:%d/%m/%Y} R{course.get('reunion')}C{course.get('course')}"


@st.cache_resource(show_spinner=False)
def _memoire() -> dict:
    """📌 et résultats gardés sur le serveur : ils survivent à une page rechargée ou à un changement de téléphone
    (jusqu'au prochain redémarrage de l'appli)."""
    return {"archives": {}, "resultats": []}


def restaurer_archives():
    """Rend à cette session les 📌 et les résultats qu'elle n'a plus. Ce qu'elle a déjà n'est jamais remplacé."""
    archives = st.session_state.setdefault("archives", {})
    for cle, a in list(_memoire()["archives"].items()):
        archives.setdefault(cle, a)
    if "historique_test" not in st.session_state:
        st.session_state["historique_test"] = list(_memoire()["resultats"])


def garder_archive(cle: str, archive: dict):
    gardes = _memoire()["archives"]
    gardes.pop(cle, None)
    gardes[cle] = archive
    while len(gardes) > 400:
        gardes.pop(next(iter(gardes)))


def archiver_pronostics(course: dict, partants: list[dict], sim: pd.DataFrame):
    """📌 Capture à l’ouverture et lors d’un changement de données, figée après départ."""
    archives = st.session_state.setdefault("archives", {})
    cle = cle_archive(course)
    maintenant = dt.datetime.now(PARIS_TZ)
    depart = depart_de(course, jour)
    if mode_demo or course.get("reunion")=="P" or not analyse_avant_depart(course,jour,partants,maintenant):
        if cle in archives: st.caption(f"📌 Capture figée : {archives[cle]['heure_capture']}")
        return
    pending=st.session_state.get("capture_pending")==id_course(course)
    capture=snapshot_live_valide(course,partants)
    ident=(tuple(identite_partants(partants)),capture.get("as_of") if capture else None,
           tuple((p.get("num"),p.get("cote")) for p in partants),
           st.session_state.get(f"cons_texte_{jour:%Y%m%d}_R{course.get('reunion')}C{course.get('course')}", ""),
           st.session_state.get("cons_poids",100),
           st.session_state.get(f"graine_R{course.get('reunion')}C{course.get('course')}",1),
           str(pronos_pmu(course, partants)["equidia"]))
    previous=st.session_state.setdefault("archive_identites",{}).get(cle)
    if cle in archives and not pending and (previous is None or previous==ident):
        st.caption(f"📌 Capture avant départ : {archives[cle]['heure_capture']} · export CSV disponible.")
        return
    tickets = {}
    graine = st.session_state.get(f"graine_R{course.get('reunion')}C{course.get('course')}", 1)
    for style in STYLES:                                 # les 7 boutons, exactement comme à l'écran
        for version in (("strict", "mixte") if style == STYLES[4] else ("strict",)):
            try:
                for pari, nums in tickets_par_style(course, partants, sim, style, graine, version).items():
                    nom = nom_archive(style, version)
                    if style == STYLES[5] and chevaux_gaby(course, partants, sim)[2]:
                        nom = "Gaby auto"                # bilan séparé : liste devinée ou liste collée
                    tickets[f"{nom} · {pari}"] = nums
            except Exception as err:  # noqa: BLE001
                st.warning(f"{NOMS_STYLE[style]} non gardé : {err}")
    for nom, nums, _rempl in selections_ia(course, partants):
        tickets[nom] = nums
    ordre_cons,nb_src=consensus_course(course,partants,sim)
    if ordre_cons and nb_src:
        tickets.update({f"Consensus · {nom}":ordre_cons[:nb] for code,nom,nb,*_ in TICKETS
                        if code in set(course.get("paris") or []) and len(ordre_cons)>=nb})
    bases, complement, _v, _e = calcul_mix(partants, sim, course)
    if len(complement) >= 3:
        tickets["🧩 Mix (bases + avec)"] = bases + complement
    try:
        r=analyse_hidden(course,partants)
        tickets["🔎 Radar (chevaux détectés)"]=r["candidates"]
        if r.get("baseline"):tickets["🔎 Radar témoin technique (même taille)"]=r["baseline"]
    except Exception as e:
        st.warning(f"Radar non archivé : {e}.")
    try:
        _o, gaby, _p = chevaux_gaby(course, partants, sim)
        if gaby:
            tickets["👴 Gaby (chevaux)"] = gaby
    except Exception:  # noqa: BLE001
        pass
    maintenant=dt.datetime.now(PARIS_TZ)
    if maintenant>=depart:
        st.warning("Départ atteint : archive refusée.")
        return
    archives[cle] = {
        "Course": cle, "hippodrome": course.get("hippodrome"), "heure_depart": course.get("heure"),
        "heure_capture": maintenant.strftime("%H:%M"), "horodatage": maintenant.isoformat(timespec="seconds"),
        "avant_depart": bool(depart and maintenant < depart),
        "tickets": {k:v for k,v in tickets.items() if v},
    }
    garder_archive(cle, archives[cle])
    st.session_state["archive_identites"][cle]=ident
    st.session_state["capture_pending"]=None
    st.caption(f"📌 Capture automatique à {maintenant:%H:%M} · export CSV disponible.")


def afficher_archives():
    """Téléchargement / rechargement des pronostics gardés (ils s'effacent si l'appli redémarre)."""
    archives = st.session_state.setdefault("archives", {})
    with st.expander(f"📌 Pronostics gardés avant le départ ({len(archives)} course(s)) — clique pour voir"):
        st.caption("Seules les courses ouvertes avant leur départ sont capturées. Elles restent même si tu recharges la page ; un redémarrage (Reboot) les efface : exporte le CSV.")
        fichier = st.file_uploader("Recharger des pronostics gardés (.csv)", type="csv", key="arch_upload")
        if fichier is not None and st.session_state.get("arch_upload_fait") != (fichier.name, fichier.size):
            existantes=set(archives)
            for r in pd.read_csv(fichier).to_dict("records"):
                if r["Course"] in existantes:continue
                a = archives.setdefault(r["Course"], {
                    "Course": r["Course"], "hippodrome": r.get("Hippodrome"), "heure_depart": r.get("Départ"),
                    "heure_capture": r.get("Gardé à"), "horodatage": r.get("Horodatage"),
                    "avant_depart": str(r.get("Avant le départ")).lower() in ("true", "1", "oui"), "tickets": {}})
                a["tickets"][r["Ticket"]] = [int(n) for n in re.findall(r"\d+", str(r["Chevaux"]))]
            st.session_state["arch_upload_fait"] = (fichier.name, fichier.size)
        if not archives:
            st.caption("Ouvre une course avant le départ : les pronostics sont gardés automatiquement. Une course non ouverte n’a pas de capture.")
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
         "écouter la presse, appliquer la **méthode de la famille** — et laisser l'ordinateur faire les calculs "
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
        ("🗳️ 6. Le consensus de la presse",
         "Tu colles les pronostics des journaux (une ligne par journal). Pour chaque journal : "
         "1er cité = **8 points**, 2e = 7… 8e = 1 point. On additionne sur toutes les sources.\n\n"
         "Ce classement est ensuite **croisé avec l'IA Kamusona** selon le réglage « Poids de l'avis de l'IA ». "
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
    st.markdown("Diagnostic rétrospectif : les données peuvent avoir changé après la course. Ce n'est pas un test prospectif.")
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
    st.caption("Diagnostic rétrospectif : les musiques peuvent inclure les résultats de la course, aucune preuve prédictive.")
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
