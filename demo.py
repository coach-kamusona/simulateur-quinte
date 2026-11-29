"""
© 2026 Coach Kamusona — Tous droits réservés.
Course fictive pour tester l'appli quand le PMU ne répond pas.
Les chevaux, jockeys et entraîneurs sont inventés.
"""

from pmu_client import normaliser_partant

COURSE_DEMO = {
    "reunion": 1, "course": 4, "hippodrome": "Hippodrome Démo",
    "pays": "FRA", "pays_nom": "France", "drapeau": "🇫🇷", "france": True,
    "nom": "Prix De La Démonstration", "discipline": "Attelé",
    "distance": 2700, "partants": 10, "prix": 35000,
    "terrain": "Bon", "corde": "Corde à gauche", "heure": "15:15",
    "paris": ["QUINTE", "QUARTE", "TIERCE", "TRIO", "SUPER_QUATRE",
              "DEUX_SUR_QUATRE", "MULTI", "COUPLE", "SIMPLE"],
    "quinte": True, "terminee": False,
}

_BRUT = [
    ("ETOILE DU MATIN", "M. DUPRE", "J. LEROY", "1a2a1a(25)3a2a", 42, 9, 21, 1_850_000_00, 3.2),
    ("VENT DU NORD", "A. MARTIN", "P. ROUX", "3a1a4a2a5a", 55, 8, 24, 1_420_000_00, 5.5),
    ("BELLE DE LOIRE", "S. PETIT", "J. LEROY", "Da1a2a6a1a", 38, 7, 15, 980_000_00, 7.0),
    ("ROI DES PLAINES", "L. BERNARD", "C. FABRE", "5a4a3a4a2a", 61, 5, 28, 1_100_000_00, 9.5),
    ("CAPITAINE FLASH", "T. MOREAU", "D. GIRARD", "0a7a6aDa8a", 47, 3, 10, 450_000_00, 32.0),
    ("REINE DE NUIT", "E. LAURENT", "P. ROUX", "2a2a3a(25)1a4a", 33, 6, 19, 870_000_00, 6.2),
    ("PETIT TONNERRE", "N. SIMON", "C. FABRE", "9a0a5a7a6a", 52, 2, 12, 390_000_00, 45.0),
    ("FLEUR DE SEL", "M. DUPRE", "A. BLANC", "4a3a2a5a3a", 29, 4, 16, 640_000_00, 12.0),
    ("DIAMANT NOIR", "J. GARNIER", "A. BLANC", "1a0aAa3a2a", 44, 6, 17, 1_020_000_00, 11.0),
    ("SOLEIL LEVANT", "R. FAURE", "D. GIRARD", "6a8a4a9a0a", 36, 2, 9, 310_000_00, 28.0),
]


def partants_demo() -> list[dict]:
    partants = []
    for i, (nom, driver, entr, mus, nc, nv, npl, gains, cote) in enumerate(_BRUT, start=1):
        partants.append(normaliser_partant({
            "numPmu": i, "nom": nom, "driver": driver, "entraineur": entr,
            "musique": mus, "nombreCourses": nc, "nombreVictoires": nv,
            "nombrePlaces": npl, "gainsParticipant": {"gainsCarriere": gains},
            "dernierRapportDirect": {"rapport": cote}, "statut": "NON_PARTANT" if i == 7 else "PARTANT",
            "dernierRapportReference": {"rapport": round(cote * (1.6 if i == 6 else 1.0), 1)},
            "deferre": "DEFERRE_ANTERIEURS_POSTERIEURS" if i in (1, 3) else "",
            "driverChange": i == 8,
            "age": 6, "sexe": "HONGRES",
        }))
    return partants
