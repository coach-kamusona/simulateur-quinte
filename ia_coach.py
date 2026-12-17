"""
© 2026 Coach Kamusona — Tous droits réservés.
🤖 Pronostic IA Coach Kamusona : rédige une fiche complète pour une course,
à partir de tout ce que l'appli a déjà calculé (moteur, simulation, signaux, consensus).
Gratuit : aucun service extérieur n'est appelé.
"""

from __future__ import annotations

import pandas as pd

from selections import choisir
from simulation import signaux


def _pct(x) -> str:
    try:
        return f"{100 * float(x):.0f} %"
    except (TypeError, ValueError):
        return "—"


def _cote(x) -> str:
    try:
        return f"{float(x):.1f}".replace(".0", "") if float(x) > 0 else "?"
    except (TypeError, ValueError):
        return "?"


def _cheval(r: pd.Series) -> str:
    return f"N°{int(r['num'])} {r.get('nom') or ''}".strip()


def rediger(course: dict, sim: pd.DataFrame, consensus: pd.DataFrame | None = None) -> tuple[str, str]:
    """Renvoie (fiche complète en markdown, résumé court à copier)."""
    if sim is None or sim.empty:
        return "Pas assez de données pour rédiger un pronostic.", ""
    df = sim.copy()
    df["num"] = pd.to_numeric(df["num"], errors="coerce")
    df = df.dropna(subset=["num"])
    df["num"] = df["num"].astype(int)
    df["cote"] = pd.to_numeric(df.get("cote"), errors="coerce")
    par_top3 = df.sort_values(["p_top3", "p_gagne"], ascending=False).reset_index(drop=True)
    par_top5 = df.sort_values(["p_top5", "p_gagne"], ascending=False).reset_index(drop=True)
    rang_moteur = {n: i + 1 for i, n in enumerate(par_top3["num"])}
    disc = course.get("discipline") or ""
    lignes: list[str] = []

    # ----- en-tête
    titre = " · ".join(str(x) for x in [
        course.get("hippodrome"), f"R{course['reunion']}C{course['course']}" if course.get("reunion") else None,
        course.get("nom"), disc, f"{course['distance']} m" if course.get("distance") else None,
        f"{len(df)} partants"] if x)
    lignes.append(f"### 🤖 Pronostic IA Coach Kamusona\n**{titre}**")

    # ----- type de course et fiabilité
    p_max = float(par_top3["p_gagne"].max())
    if p_max >= 0.30:
        genre = "🔒 **Course assez fermée** : un cheval domine nettement."
    elif p_max >= 0.18:
        genre = "⚖️ **Course classique** : quelques chevaux se détachent."
    else:
        genre = ("🌪️ **Course très ouverte** : aucun cheval ne domine. Prudence : préfère des paris "
                 "larges (2 sur 4, Multi) ou une petite mise.")
    avec_cote = int(df["cote"].notna().sum())
    avec_musique = int(df["musique"].fillna("").astype(str).str.strip().ne("").sum()) if "musique" in df else 0
    fiab = "complètes" if avec_cote == len(df) and avec_musique == len(df) else "partielles"
    lignes.append(f"{genre}\n\nDonnées {fiab} : cote connue pour {avec_cote}/{len(df)} chevaux, "
                  f"musique pour {avec_musique}/{len(df)}." + ("" if avec_cote == len(df) else
                  " Les cotes manquent souvent le matin : relance l'analyse 25 minutes avant le départ."))

    # ----- la base
    candidats = par_top3[par_top3["risque_faute"] < 0.25]
    base = (candidats if not candidats.empty else par_top3).iloc[0]
    lignes.append(f"#### 🎯 Ma base : {_cheval(base)}\n"
                  f"{_pct(base['p_gagne'])} de chances de gagner, **{_pct(base['p_top3'])} d'être dans les 3**, "
                  f"cote {_cote(base['cote'])}. {str(base.get('pourquoi') or '').capitalize()}. "
                  f"Risque de faute : {_pct(base['risque_faute'])}.")

    # ----- les chances régulières
    autres = par_top3[par_top3["num"] != base["num"]].head(3)
    lignes.append("#### 🐎 Les chances régulières\n" + "\n".join(
        f"- **{_cheval(r)}** : {_pct(r['p_top3'])} dans les 3, cote {_cote(r['cote'])} — {r.get('pourquoi') or ''}"
        for _, r in autres.iterrows()))

    # ----- outsiders et tocards
    choix = choisir(df, 3, 2, 2)
    p5 = dict(zip(df["num"], df["p_top5"]))
    surprises = [n for n in choix["outsiders"] + choix["tocards"]
                 if n not in set(autres["num"]) | {base["num"]} and p5.get(n, 0) >= 0.15]   # pas de tocard sans chance
    if surprises:
        lignes.append("#### 💎 Les surprises à surveiller\n" + "\n".join(
            f"- **{_cheval(r)}** (cote {_cote(r['cote'])}) : {_pct(r['p_top5'])} d'être dans les 5, "
            f"{rang_moteur[r['num']]}e du moteur — à mettre en **complément**."
            for _, r in df.set_index("num", drop=False).loc[surprises].iterrows()))

    # ----- points de vigilance
    alertes: list[str] = []
    if df["cote"].notna().any():
        fav = df.loc[df["cote"].idxmin()]
        if rang_moteur[fav["num"]] > 4:
            alertes.append(f"⚠️ Le favori des parieurs **{_cheval(fav)}** (cote {_cote(fav['cote'])}) n'est que "
                           f"**{rang_moteur[fav['num']]}e du moteur** : favori fragile.")
    for _, r in par_top5.head(6).iterrows():
        if r["risque_faute"] >= 0.25:
            alertes.append(f"⚠️ **{_cheval(r)}** : risque de faute élevé ({_pct(r['risque_faute'])}).")
    if alertes:
        lignes.append("#### 🚦 Points de vigilance\n" + "\n".join(f"- {a}" for a in alertes))

    # ----- signaux
    sig = []
    for _, r in par_top5.head(8).iterrows():
        badges = signaux(r, disc)
        if badges:
            sig.append(f"- {_cheval(r)} : {', '.join(badges)}")
    if sig:
        lignes.append("#### 📡 Signaux du jour\n" + "\n".join(sig))

    # ----- consensus des experts (s'il a été collé dans l'onglet 🗳️)
    if consensus is not None and not consensus.empty:
        top_cons = [int(n) for n in consensus["num"].head(5)]
        top_mot = list(par_top5["num"].head(5))
        accord = [n for n in top_mot if n in top_cons]
        oublies = [n for n in top_mot if n not in consensus["num"].astype(int).tolist()[:8]]
        txt = f"Experts et moteur d'accord sur : **{', '.join(map(str, accord)) or 'aucun'}**."
        if oublies:
            txt += f" Le moteur aime aussi **{', '.join(map(str, oublies))}**, peu cité par les experts : possible cheval oublié."
        lignes.append("#### 🗳️ Avis des experts\n" + txt)

    # ----- tickets
    ordre3 = [base["num"]] + [n for n in par_top3["num"] if n != base["num"]]
    ordre5 = [base["num"]] + [n for n in par_top5["num"] if n != base["num"]]
    complement = surprises[0] if surprises else (ordre5[5] if len(ordre5) > 5 else None)
    tickets = [
        ("Simple placé", ordre3[:1]),
        ("Couplé placé", ordre3[:2]),
        ("2 sur 4", [base["num"], complement] if complement else ordre3[:2]),
        ("Tiercé", ordre3[:3]),
        ("Multi en 4", ordre5[:4]),
        ("Quinté+", ordre5[:5] + ([complement] if complement and complement not in ordre5[:5] else [])),
    ]
    paris = set(course.get("paris") or [])
    codes = {"Couplé placé": "COUPLE", "2 sur 4": "DEUX_SUR_QUATRE", "Tiercé": "TIERCE",
             "Multi en 4": "MULTI", "Quinté+": "QUINTE", "Simple placé": "SIMPLE"}
    tickets = [(n, nums) for n, nums in tickets if (not paris or codes[n] in paris) and len(nums) >= 1]
    lignes.append("#### 🎟️ Mes tickets\n" + "\n".join(
        f"- **{n}** : {' - '.join(map(str, nums))}" for n, nums in tickets)
        + ("\n\n*Le Quinté+ contient 6 chevaux : la base, les 4 suivants et une surprise (combiné ou champ réduit).*"
           if any(n == "Quinté+" and len(v) == 6 for n, v in tickets) else ""))

    lignes.append("---\n*Estimation statistique, pas une garantie de résultat. Garde un budget fixe.*  \n"
                  "— Pronostic IA Coach Kamusona")

    resume = "\n".join([f"Pronostic IA Coach Kamusona — {titre}", f"Base : {_cheval(base)}"]
                       + [f"{n} : {' - '.join(map(str, nums))}" for n, nums in tickets])
    return "\n\n".join(lignes), resume
