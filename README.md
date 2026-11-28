# 🏇 Simulateur Quinté — prototype personnel

**Créé par Coach Kamusona** · © 2026 Coach Kamusona — Tous droits réservés.

Une petite appli web qui récupère toute seule la course du jour sur le PMU,
note chaque cheval sur 100 et sort les **chevaux prometteurs**.
Elle s'ouvre par un simple lien, sur ton PC comme sur ton téléphone.

---

## 1. L'architecture (comment c'est construit)

```
 PMU (programme + partants)            ← données du jour, en direct
          │
          ▼
 pmu_client.py   → va chercher les courses et les partants
          │
          ▼
 scoring.py      → note chaque cheval (forme, régularité, gains, cote)
          │
          ▼
 app.py          → l'écran de l'appli (Streamlit)
          │
          ▼
 Streamlit Cloud (gratuit)  → un lien web, ouvert sur PC et téléphone
          ▲
 GitHub          → là où sont rangés tes fichiers ; tu modifies ici,
                   l'appli se met à jour toute seule
```

| Fichier | Rôle |
|---|---|
| `app.py` | L'écran : choix de la date et de la course, résultats |
| `pmu_client.py` | Récupère le programme et les partants du PMU |
| `scoring.py` | Le calcul des notes (c'est ici qu'on améliorera le "cerveau") |
| `demo.py` | Une course inventée pour tester si le PMU ne répond pas |
| `requirements.txt` | La liste des outils Python nécessaires |

**Pourquoi plus de copier-coller ?** Les fichiers vivent sur GitHub.
Streamlit Cloud surveille GitHub : dès qu'un fichier change, l'appli se
met à jour en une minute environ. Tu n'as rien à relancer.

---

## 2. Mettre l'appli en ligne (≈ 15 minutes, une seule fois)

Fais ces étapes sur ton **ordinateur** (plus confortable).

### Étape A — Créer un compte GitHub
1. Va sur **github.com** → *Sign up*. Crée un compte gratuit.

### Étape B — Créer ton "dépôt" (le dossier en ligne)
1. Une fois connecté, clique sur **+** (en haut à droite) → **New repository**.
2. Nom : `simulateur-quinte`.
3. Choisis **Private** (privé : toi seul vois le code).
4. Coche **Add a README file**, puis **Create repository**.

### Étape C — Envoyer les fichiers
1. Décompresse le fichier `simulateur-quinte.zip` sur ton ordinateur.
2. Dans ton dépôt GitHub, clique **Add file → Upload files**.
3. Glisse-dépose **tous les fichiers** du dossier (app.py, pmu_client.py,
   scoring.py, demo.py, requirements.txt, README.md).
4. En bas, clique **Commit changes**.

### Étape D — Publier sur Streamlit Cloud
1. Va sur **share.streamlit.io** → *Continue with GitHub* (autorise l'accès).
2. Clique **Create app** → **Deploy a public app from GitHub**.
3. Repository : `ton-pseudo/simulateur-quinte` · Branch : `main` ·
   Main file path : `app.py`.
4. (Facultatif) Choisis une adresse, par ex. `mon-quinte.streamlit.app`.
5. Clique **Deploy**. Patiente 2–3 minutes : l'appli s'affiche.

### Étape E — Sur ton téléphone
1. Ouvre le lien (`https://….streamlit.app`) dans ton navigateur.
2. Ajoute-le à l'écran d'accueil :
   - **iPhone (Safari)** : bouton Partager → *Sur l'écran d'accueil*.
   - **Android (Chrome)** : menu ⋮ → *Ajouter à l'écran d'accueil*.
   Tu auras une icône comme une vraie appli.

> 🔒 Ton code est privé sur GitHub, mais le lien de l'appli est accessible
> à qui le connaît. Dans les réglages de l'appli sur Streamlit Cloud
> (*Settings → Sharing*), tu peux limiter l'accès à ton adresse e-mail.

---

## 3. Mettre à jour l'appli (sans copier-coller dans Python)

Quand je te donne une nouvelle version d'un fichier :
1. Sur GitHub, ouvre le fichier (ex. `scoring.py`) → icône **crayon ✏️**,
   ou **Add file → Upload files** pour remplacer le fichier entier.
2. **Commit changes**.
3. C'est tout : l'appli se met à jour seule en ~1 minute.
   Ça marche aussi depuis le téléphone, sur github.com.

---

## 4. Utiliser l'appli

- Par défaut : la **date du jour** et le **Quinté+** sont sélectionnés.
- Le menu **≡ / >** (en haut à gauche) ouvre les réglages :
  date, mode démo, importance de chaque critère.
- En haut : les 5 chevaux les plus prometteurs (ex. `1 – 6 – 2 – 3 – 8`),
  avec leur score et une courte explication.
- **Tous les partants** : le tableau complet avec le détail des notes.
- Si le PMU ne répond pas : active le **mode démo** pour tester.

---

## 5. (Facultatif) Lancer l'appli sur ton PC

Utile pour faire des essais sans passer par internet.
1. Ouvre un terminal (Windows : touche Windows → tape `cmd`).
2. Va dans le dossier : `cd chemin\vers\simulateur-quinte`
3. Installe les outils (une fois) : `pip install -r requirements.txt`
4. Lance : `streamlit run app.py` → l'appli s'ouvre dans le navigateur.

---

## 6. Limites à connaître

- Les données viennent des adresses utilisées par le site du PMU :
  **pas une API officielle**, elle peut changer. Si ça casse, il faudra
  adapter `pmu_client.py`.
- Les serveurs de Streamlit Cloud sont hors de France ; si le PMU les
  bloque un jour, l'appli affichera une erreur (le mode démo marche toujours).
- Le score est un **classement indicatif**, pas une prédiction.

## 7. Prochaines étapes possibles

1. Enregistrer chaque jour les partants **et l'arrivée** → constituer un historique.
2. Mesurer si nos chevaux "prometteurs" finissent vraiment dans les 5 premiers.
3. Ajouter les stats jockey/entraîneur, l'aptitude à la distance et au terrain.
4. Remplacer les règles par un vrai modèle statistique, entraîné sur l'historique.

---

© 2026 **Coach Kamusona** — Tous droits réservés.
