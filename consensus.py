"""
© 2026 Coach Kamusona — Tous droits réservés.
Consensus des pronostics : la méthode du grand frère.
On colle les pronostics de plusieurs sources, on compte les numéros qui reviennent,
on les classe, puis on croise avec l'avis du moteur Coach Kamusona.
v38 : 🔎 Radar outsiders — les chevaux que la presse oublie mais que d'autres signes désignent.
"""

import re

import pandas as pd

from scoring import en_progression, lire_musique, regularite_places

NB_PLACES = 8          # un pronostic compte au plus 8 chevaux (comme la presse)
NUM_MAX = 30           # aucun départ au-delà de 30 partants


def lire_pronos(texte: str) -> list[tuple[str, list[int]]]:
    """Une ligne = un pronostic.  « ZEturf : 7 6 1 5 11 »  ou  « 7-6-1-5-11 »."""
    pronos, vues = [], set()
    for i, ligne in enumerate((texte or "").splitlines(), start=1):
        ligne = ligne.strip()
        if not ligne:
            continue
        if ":" in ligne:
            source, reste = ligne.split(":", 1)
        else:
            m = re.match(r"^\s*([^\d]*)(.*)$", ligne)
            source, reste = m.group(1), m.group(2)
        source = source.strip(" -–—=>\t") or f"Source {len(pronos) + 1}"
        nums = []
        for n in re.findall(r"\d+", reste):
            n = int(n)
            if 1 <= n <= NUM_MAX and n not in nums:
                nums.append(n)
        cle_source = re.sub(r"\s+", " ", source).strip().lower()
        if nums and not cle_source.startswith("source ") and cle_source in vues:
            continue                       # même source collée deux fois : comptée une seule fois
        if nums:
            vues.add(cle_source)
            pronos.append((source, nums[:NB_PLACES]))
    return pronos


def calculer_consensus(pronos: list[tuple[str, list[int]]]) -> pd.DataFrame:
    """Points façon « synthèse de la presse » : 1er = 8 pts, 2e = 7 pts … 8e = 1 pt."""
    lignes = {}
    for source, nums in pronos:
        for pos, n in enumerate(nums):
            l = lignes.setdefault(n, {"num": n, "citations": 0, "points": 0, "en_tete": 0, "sources": []})
            l["citations"] += 1
            l["points"] += NB_PLACES - pos
            l["en_tete"] += pos == 0
            l["sources"].append(f"{source} ({pos + 1}e)")
    if not lignes:
        return pd.DataFrame(columns=["num", "citations", "points", "en_tete", "sources"])
    df = pd.DataFrame(lignes.values())
    df["sources"] = df["sources"].map(" · ".join)
    return df.sort_values(["points", "citations", "en_tete"], ascending=False).reset_index(drop=True)


def croiser(cons: pd.DataFrame, sim: pd.DataFrame | None, nb_sources: int, poids_moteur: float) -> pd.DataFrame:
    """Classement final = (1 − poids) × consensus + poids × moteur, plus des étiquettes."""
    df = cons.copy()
    df["n_consensus"] = 100 * df["points"] / (NB_PLACES * max(nb_sources, 1))
    df["nom"], df["cote"], df["p_top5"], df["rang_moteur"] = None, None, None, None

    if sim is not None and not sim.empty:
        m = sim[["num", "nom", "cote", "p_top5"]].copy()
        m["num"] = pd.to_numeric(m["num"], errors="coerce").astype("Int64")
        m = m.dropna(subset=["num"]).sort_values("p_top5", ascending=False)
        m["rang_moteur"] = range(1, len(m) + 1)
        df = df.drop(columns=["nom", "cote", "p_top5", "rang_moteur"])
        df["num"] = df["num"].astype("Int64")
        df = m.merge(df, on="num", how="outer")           # garde les cités par personne ET les numéros inconnus
        df["p_top5"] = df["p_top5"].fillna(0)
        for c in ["citations", "points", "en_tete", "n_consensus"]:
            df[c] = df[c].fillna(0)
        df["sources"] = df["sources"].fillna("")
        df["n_moteur"] = 100 * df["p_top5"] / max(float(df["p_top5"].max()), 1e-9)
        df["note_finale"] = (1 - poids_moteur) * df["n_consensus"] + poids_moteur * df["n_moteur"]
    else:
        df["n_moteur"] = None
        df["note_finale"] = df["n_consensus"]

    def etiquette(r):
        part = r["citations"] / max(nb_sources, 1)
        moteur = r["rang_moteur"]
        if pd.notna(moteur) and moteur <= 3 and part >= 0.6:
            return "✅ Tout le monde d'accord"
        if pd.notna(moteur) and moteur <= 5 and part <= 0.25:
            return "🎯 Oublié par les experts"
        if pd.notna(moteur) and moteur > 8 and part >= 0.5:
            return "⚠️ Le moteur s'en méfie"
        if part >= 0.7:
            return "📰 Consensus fort"
        return ""

    df["etiquette"] = df.apply(etiquette, axis=1)
    df = df.sort_values(["note_finale", "citations"], ascending=False).reset_index(drop=True)
    df["rang"] = range(1, len(df) + 1)
    return df


# ---------------------------------------------------------------- v38 : 🔎 radar outsiders

RADAR_NB = 3                # au plus 3 chevaux dans le radar
RADAR_HORS_TOP = 8          # le cheval doit être hors du top 8 de la presse
RADAR_RANG_COTE_MAX = 6     # 💶 le marché le voit : parmi les 6 cotes les plus basses
GABY_NB = 3                 # 👴 v44 : méthode Gaby, les 3 plus petites cotes parmi les oubliés
GABY_COTE_MAX = 30.0        # 👴 au-delà, trop gros tocard : écarté
RADAR_PLACES_MIN = 3        # 🎯 v39 : au moins 3 fois 3e-5e sur les 8 dernières courses
RADAR_RANG_MOTEUR_MAX = 6   # 🤖 le moteur l'aime : parmi les 6 premiers du moteur (chance d'être dans les 5)


def _nombre(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and v > 1.0 else None      # NaN ou cote invalide -> None


def course_avec_excuse(musique) -> bool:
    """🩹 Dernière course ratée (faute ou au-delà de la 9e place) alors qu'il était
    dans les 5 premiers au moins 2 fois sur les 4 courses d'avant."""
    places = lire_musique(musique)
    if len(places) < 3:
        return False
    derniere, avant = places[0], places[1:5]
    ratee = (not isinstance(derniere, int)) or derniere == 0
    bonnes = sum(1 for p in avant if isinstance(p, int) and 1 <= p <= 5)
    return ratee and bonnes >= 2


def radar_outsiders(cons: pd.DataFrame, partants: list[dict], sim: pd.DataFrame | None = None,
                    nb: int = RADAR_NB) -> pd.DataFrame:
    """Chevaux hors du top 8 de la presse qui ont au moins un signe fort.
    Règles FIXES (à ne pas changer pendant le test de 20 à 30 courses) :
      💶 le marché le voit  : sa cote est parmi les 6 plus basses de la course ;
      🤖 le moteur l'aime   : 6 premiers du moteur pour finir dans les 5 (si le moteur a tourné) ;
      🩹 course avec excuse : dernière course ratée, mais 2 fois dans les 5 sur les 4 d'avant ;
      🎯 souvent placé (v39) : au moins 3 fois 3e, 4e ou 5e sur les 8 dernières courses ;
      📈 en progression (v42) : chaque course meilleure que la précédente, en partant de loin ;
      👴 méthode Gaby (v44) : parmi les chevaux oubliés par la presse, les 3 plus petites cotes (30 au plus) —
         la presse les ignore, mais l'argent arrive dessus. Méthode du grand frère Gaby Tshik.
    Classement : nombre de signes, puis cote la plus basse, puis plus petit numéro.
    `cons` = classement de la presse seule (calculer_consensus), non-partants déjà retirés.
    Ne compte PAS dans le consensus : sert seulement au suivi dans 🏁 Arrivées."""
    colonnes = ["num", "nom", "rang_presse", "citations", "cote", "signes", "nb_signes"]
    actifs = [p for p in partants or [] if not p.get("non_partant") and p.get("num") is not None]
    if not actifs:
        return pd.DataFrame(columns=colonnes)

    rang_presse = {int(n): i + 1 for i, n in enumerate(cons["num"])} if cons is not None and len(cons) else {}
    citations = dict(zip(cons["num"].astype(int), cons["citations"].astype(int))) if rang_presse else {}

    # 💶 rang de la cote (cote du moment, sinon cote du matin)
    cotes = {int(float(p["num"])): _nombre(p.get("cote")) or _nombre(p.get("cote_ref")) for p in actifs}
    avec_cote = sorted((c, n) for n, c in cotes.items() if c is not None)
    rang_cote = {n: i + 1 for i, (_c, n) in enumerate(avec_cote)}

    # 🤖 rang du moteur
    rang_moteur = {}
    if sim is not None and not sim.empty and "p_top5" in sim.columns:
        m = sim.assign(num=pd.to_numeric(sim["num"], errors="coerce")).dropna(subset=["num"])
        m = m.sort_values("p_top5", ascending=False)
        rang_moteur = {int(n): i + 1 for i, n in enumerate(m["num"])}

    # 👴 v44 méthode Gaby : parmi les chevaux oubliés par la presse, les plus petites cotes (le marché les joue)
    oublies = [int(float(p["num"])) for p in actifs
               if rang_presse.get(int(float(p["num"])), 99) > RADAR_HORS_TOP]
    gaby_pool = sorted((cotes[n], n) for n in oublies if cotes.get(n) is not None and cotes[n] <= GABY_COTE_MAX)
    gaby = {n: (i + 1, c) for i, (c, n) in enumerate(gaby_pool[:GABY_NB])} if rang_presse else {}

    lignes = []
    for p in actifs:
        n = int(float(p["num"]))
        rp = rang_presse.get(n)
        if rp is not None and rp <= RADAR_HORS_TOP:
            continue                                   # la presse le voit déjà : pas un outsider oublié
        signes = []
        if n in gaby:
            signes.append(f"👴 méthode Gaby ({gaby[n][0]}e plus petite cote des oubliés : {gaby[n][1]:g})")
        if rang_cote.get(n, 99) <= RADAR_RANG_COTE_MAX:
            signes.append(f"💶 le marché le voit ({rang_cote[n]}e cote)")
        if rang_moteur.get(n, 99) <= RADAR_RANG_MOTEUR_MAX:
            signes.append(f"🤖 le moteur l'aime ({rang_moteur[n]}e)")
        if course_avec_excuse(p.get("musique")):
            signes.append("🩹 dernière course avec excuse")
        reg = regularite_places(p.get("musique"))
        if reg and reg[0] >= RADAR_PLACES_MIN:                 # v39 : souvent 3e-5e
            signes.append(f"🎯 souvent placé 3e-5e ({reg[0]} fois sur {reg[1]})")
        prog = en_progression(p.get("musique"))                # v42 : en progression
        if prog:
            signes.append("📈 en progression (" + "→".join("0" if x >= 10 else str(x) for x in prog) + ")")
        if signes:
            lignes.append({"num": n, "nom": p.get("nom") or "", "rang_presse": rp,
                           "citations": citations.get(n, 0), "cote": cotes.get(n),
                           "signes": signes, "nb_signes": len(signes)})

    if not lignes:
        return pd.DataFrame(columns=colonnes)
    df = pd.DataFrame(lignes)
    df["_cote_tri"] = df["cote"].fillna(9999.0)
    df = df.sort_values(["nb_signes", "_cote_tri", "num"], ascending=[False, True, True])
    return df.drop(columns="_cote_tri").head(nb).reset_index(drop=True)[colonnes]


# ---------------------------------------------------------------- v40 : 🔎 tickets « chevaux cachés »
# Les bases viennent du classement final (experts + IA), l'arrière vient du radar.
COMPO_CACHES = {          # pari : (nb de chevaux, nb maximum de chevaux du radar)
    "Quinté+": (5, 2),
    "Quarté+": (4, 2),
    "Tiercé": (3, 1),
}


def tickets_caches(ordre_final: list[int], radar_nums: list[int]) -> dict[str, list[int]]:
    """Compose Quinté+ / Quarté+ / Tiercé : les meilleurs du classement final en tête,
    puis les chevaux repérés par le radar pour les dernières places.
    Sans cheval radar, renvoie {} (ce serait le ticket consensus classique)."""
    radar = [int(n) for n in radar_nums]
    if not radar:
        return {}
    tete = [int(n) for n in ordre_final if int(n) not in radar]
    tickets = {}
    for pari, (nb, max_radar) in COMPO_CACHES.items():
        k = min(max_radar, len(radar))
        nums = tete[:nb - k] + radar[:k]
        if len(nums) == nb:
            tickets[pari] = nums
    return tickets
