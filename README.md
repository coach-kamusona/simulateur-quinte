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

---

## 8. Version 5 — nouveautés

- **Simulation de 10 000 courses** (`simulation.py`) : chances de gagner, d'être dans les 3 et dans les 5 premiers.
- **Risque de faute** tiré de la musique (D, A, T) : un cheval fautif peut être éliminé dans la simulation.
- **Signaux forts** en badges : déferré des 4, œillères, changement de pilote, inédit, cheval très joué ou délaissé.
- **Profils** : Base solide, Outsider prometteur, Value (chance × cote − 1 > 0,20).
- **Réglage « Poids de l'avis des parieurs »** : 0 = calcul technique seul, 100 = la cote seule.
- **Onglet 📊 Bilan** : compare le top 5 du simulateur aux arrivées réelles d'un jour passé.
- **Collecte automatique** (`collect.py` + `.github/workflows/collecte.yml`) : chaque jour, GitHub
  enregistre partants, cotes et arrivées dans le dossier `data/` (base pour améliorer le moteur).

### Activer la collecte automatique (une fois)
1. Envoie aussi le dossier **.github** sur GitHub (glisse le dossier entier dans « Upload files »).
2. Sur GitHub : onglet **Actions** → si demandé, clique sur **I understand… enable them**.
3. Clique sur **Collecte quotidienne** → **Run workflow** pour un premier essai.
4. Si l'étape « Enregistrer » échoue : **Settings → Actions → General → Workflow permissions →
   Read and write permissions → Save**, puis relance.
5. Ensuite, tout est automatique (vers 10h40 et 23h40). Chaque collecte redémarre l'appli quelques secondes : c'est normal.

© 2026 **Coach Kamusona** — Tous droits réservés.

## 9. Nouveauté v9 : onglet 🗳️ Consensus

La méthode du grand frère : colle les pronostics de plusieurs experts (une ligne par source,
par exemple `ZEturf : 7 6 1 5 11`). Le 1er cité vaut 8 points, le 2e 7 points… le 8e 1 point.
L'appli additionne, croise avec le moteur Coach Kamusona (curseur), retire les non-partants,
propose des tickets et signale les chevaux « 🎯 oubliés par les experts » pour maximiser les rapports.

© 2026 Coach Kamusona — Tous droits réservés.

## 10. Nouveauté v10 : test de la méthode du grand frère (onglet 📊 Bilan)

Choisis « 🧪 La méthode du grand frère ». L'appli prend des courses déjà courues et compare :
A = 8 chevaux par la musique + filtre pair/impair · B = les mêmes 8 + filtre au hasard · C = les 8 sans filtre.
La colonne « Combinaisons gagnantes / 100 mises » dit quelle méthode rapporte le plus de combinaisons gagnantes
pour le même argent. Si A ≈ B, le pair/impair n'apporte rien et c'est la musique qui fait le travail.

© 2026 Coach Kamusona — Tous droits réservés.

## 11. Nouveautés v11 et v12

- v11 : écran « 👪 Méthode du grand frère » sous les tickets (8 meilleures musiques, pairs / impairs,
  2 sur 4 et Multi en 4) ; le Multi des tickets suggérés passe en Multi en 4.
- v12 : onglet « 🏁 Arrivées » : toutes les courses du jour avec leur arrivée, et pour chaque course
  les favoris (cotes les plus basses), outsiders (cote 8 à 30) et tocards (cote 30 et plus) choisis par
  l'IA Coach Kamusona. ✅ = cheval arrivé dans les 3 premiers. Bilan du jour en pourcentage.

© 2026 Coach Kamusona — Tous droits réservés.
- v13 : dans l'onglet « 🏁 Arrivées », section « 🔍 Une course en détail » : arrivée officielle avec les noms,
  non-partants, tombés, arrêtés, disqualifiés ; arrivée à la main si le PMU ne répond pas ; contrôle de tes
  sélections (groupes, tiercés, ticket : bons chevaux, ordre ou désordre, place de chaque cheval) ;
  💾 enregistrement et cumul du test, téléchargeable en .csv.

© 2026 Coach Kamusona — Tous droits réservés.
- v14 : « 🔍 Une course en détail » propose automatiquement les sélections de l'IA Coach Kamusona :
  Groupe 1 et 2 (Quinté), Tiercé 1 et 2, Couplé 1 et 2, avec remplaçant. 1 = moteur avec la cote,
  2 = moteur technique sans la cote. Après la course, comparaison automatique avec l'arrivée et cumul.

© 2026 Coach Kamusona — Tous droits réservés.

## 12. Nouveauté v15 : moteur plus robuste et calibration

- scoring.py : une donnée manquante (courses, discipline, cote…) ne pénalise plus le cheval ; la note est la
  moyenne des seuls critères connus. Contrôle des poids et des statistiques incohérentes.
- simulation.py : contrôles des paramètres, classement corrigé des chevaux éliminés (faute), cotes manquantes
  tolérées. Avec « Poids de l'avis des parieurs » à 0, les cotes ne sont jamais lues.
- calibrate.py : cherche les meilleurs poids à partir des courses collectées dans data/ (apprentissage,
  validation et test séparés par date). Lancement : Actions → Calibration → Run workflow, puis lire le résultat
  dans l'étape « Calibrer ». Les poids trouvés ne s'appliquent pas tout seuls : on décide ensemble.
- tests/ : tests automatiques (pytest).

© 2026 Coach Kamusona — Tous droits réservés.

## 13. Nouveauté v16 : bouton « 🤖 Pronostic IA Coach Kamusona »

Dans chaque course (🏇 Courses du jour et ✍️ Ma course), un grand bouton rédige en un clic une fiche
complète : type de course (fermée / ouverte), fiabilité des données, base, chances régulières, surprises
(outsiders et tocards), points de vigilance (favori fragile, risque de faute), signaux, avis des experts
si le consensus a été collé, et tickets (Simple placé, Couplé placé, 2 sur 4, Tiercé, Multi en 4, Quinté+).
Un résumé est prêt à copier. Gratuit : aucun service extérieur n'est appelé.

© 2026 Coach Kamusona — Tous droits réservés.

## 14. Nouveauté v17 : tickets composés de la méthode du grand frère

L'écran « 👪 Méthode du grand frère » affiche les 8 meilleures musiques avec leur profil de cote
(⭐ favori < 6, 🔷 outsider 6-20, 💣 tocard > 20), les groupes pairs / impairs, puis deux jeux complets :
🅰️ frère strict (uniquement le groupe retenu) et 🅱️ mixte (le groupe + la meilleure musique de l'autre parité),
chacun avec Simple placé, Couplé placé, 2 sur 4, Tiercé, Multi en 4 et Quinté+. Sous chaque ticket : sa
composition (favoris / outsiders / tocards) et le rapport attendu.

© 2026 Coach Kamusona — Tous droits réservés.

## 15. Nouveautés v18-v19 : prochains départs et nombre de partants

Dans 🏇 Courses du jour, la liste s'ouvre directement sur la prochaine course à partir (marquée « ⏱ PROCHAINE »)
au lieu de la première de la journée. Au-dessus, le bloc « ⏱️ Prochains départs » montre les 4 prochaines
courses du filtre choisi (France, Étranger, Toutes…) avec un compte à rebours en direct (« 🔴 IMMINENT » dans
la dernière minute), le nombre de partants (🟢 = petite course de 8 partants ou moins) et un bouton 🎯
pour analyser la course d'un clic. Le nombre de partants est aussi affiché dans la liste déroulante.

© 2026 Coach Kamusona — Tous droits réservés.

## 16. Nouveautés v20 : nouveau titre et calculateur de champ réduit

- Le bandeau affiche « Kamusona Turf » et la phrase « Pronostics PMU et Quinté+ du jour : l'IA Coach Kamusona, la synthèse des
  experts et la méthode de famille ». Pour changer le nom, modifier seulement NOM_APP en haut de app.py.
- Sous les tickets de chaque course : « 🧮 Calculateur de champ réduit ». On choisit le pari (Quinté+, Quarté+,
  Tiercé, Trio, Couplé, 2 sur 4, Multi), la ou les bases et les associés : l'appli donne le nombre de combinaisons
  en désordre et le coût total. Par défaut, base et champ proposés par l'IA Coach Kamusona.

© 2026 Coach Kamusona — Tous droits réservés.

## 17. Nouveauté v21 : fenêtre Quinté+

Avec le filtre ⭐ Quinté+, la longue liste déroulante est remplacée par une petite fenêtre rouge : numéro de
réunion et de course, heure, nom du prix, hippodrome, discipline, distance, nombre de partants, allocation,
compte à rebours en direct avant le départ, puis l'arrivée (5 premiers) une fois la course courue.

© 2026 Coach Kamusona — Tous droits réservés.

## 18. Nouveautés v22-v23 : page plus simple

- La recherche devient une petite case « 🔎 R4C9, Vincennes… » sur la même ligne que les filtres (plus de grand
  titre ni de bouton Simuler) : on tape, la course s'affiche. Effacer la case ramène aux filtres.
- On peut aussi taper directement dans la liste des courses ; les courses étrangères affichent le nom du pays.
- Le grand bouton rouge « 🤖 Pronostic IA Coach Kamusona » est remonté juste sous la course choisie, avant les
  partants. v24 : bouton plus petit ; ouvert, il devient « ✖ Fermer le pronostic IA », et un second bouton
  « ✖ Fermer » se trouve en bas de la fiche.

© 2026 Coach Kamusona — Tous droits réservés.

## 19. Nouveauté v25 : plus aucune saisie à la main

L'onglet « ✍️ Ma course » devient « 📋 Course hors PMU ». Les courses du PMU sont déjà automatiques dans
🏇 Courses du jour. Pour une course hors PMU (ZEturf « EXCLU », étranger…), on colle seulement la liste des
partants copiée sur le site, puis « ✨ Analyser cette course » : la discipline est détectée dans les musiques,
et l'appli affiche directement l'analyse, les tickets, le bouton IA et la méthode du frère. Le tableau à remplir
(nom, hippodrome, distance, terrain, carrière, « Mon avis ») est supprimé.

© 2026 Coach Kamusona — Tous droits réservés.

## 20. Nouveauté v26 : chevaux prometteurs repliés

Les 6 chevaux prometteurs s'affichent sur une ligne chacun (rang, numéro, nom, note /100, % top 3, ⭐ base
solide, 💎 outsider prometteur). Un clic sur la ligne ouvre la fiche complète : jockey, entraîneur, musique, cote,
% gagne / top 3 / top 5, badges et explication.

© 2026 Coach Kamusona — Tous droits réservés.

## 21. Nouveauté v27 : bandeau allégé et sections repliées

- Bandeau : « Kamusona Turf », puis « Pronostics PMU et Quinté+ du jour : la synthèse des experts et la
  méthode de la famille Kamusona », puis l'étiquette « 🤖 IA incluse » (le « par Coach Kamusona » est retiré).
- « 🐎 Les partants » et « 👪 Méthode du grand frère » sont repliés : un clic pour les ouvrir.
- Fenêtre Quinté+ : ajout de la corde, hauteur corrigée sur téléphone, et la grande fiche en double est masquée.

© 2026 Coach Kamusona — Tous droits réservés.
- v28 : partout dans l'appli, « IA Coach Kamusona » devient « IA Kamusona » (bouton « 🤖 Pronostic IA Kamusona »,
  « Tickets suggérés par l'IA Kamusona », etc.). La signature © 2026 Coach Kamusona reste en bas de page.
- **v29** : nouvel onglet 🎟️ Tickets suggérés (tickets IA, méthode du grand frère pairs/impairs strict et mixte, consensus avec mode d'emploi) ; onglet Consensus fusionné ; listes repliées dans Arrivées. ; Arrivées s'ouvre sur la course choisie dans Courses du jour. ; textes et listes pliés partout (consensus, arrivées, hors PMU, bilan). ; menu de gauche : Date + Actualiser visibles, le reste dans « ⚙️ Réglages » replié. ; bandeau date du jour (📅 JEUDI 17 DÉCEMBRE 2026) au-dessus des onglets. — Coach Kamusona
- **v30** (audit du 18/12/2026) : cote comptée une seule fois (simulation uniquement, plus dans la note) ; probabilités top 2 et top 4 (Couplé = top 2 ; Quarté+, Multi, 2 sur 4 = top 4) ; numéros en double rejetés, gains négatifs ignorés ; consensus : une source collée deux fois comptée une fois ; 📌 pronostics gardés avant le départ (horodatés, comparés à l'arrivée sans recalcul, .csv) ; 🔬 comparaison des modèles (technique, forme, régularité, discipline, marché seul, écart) ; collecte horodatée ; calibration sur captures du matin avant départ et découpage par journées entières. — Coach Kamusona
- **v30b** : une seule fenêtre pour le Quinté+ (compte à rebours + bouton 🔔 Alerte dans la fenêtre rouge). — Coach Kamusona
- **v31** : Tickets suggérés pour TOUTES les courses — carte de la course façon ZEturf (R/C, heure, partants, distance, prix, terrain, compte à rebours, 🔔), titre « 🎟️ Ticket R9 C6 · nom de la course », méthode du grand frère adaptée aux petites courses (4 à 7 chevaux). — Coach Kamusona
- **v31b** : non-partants mieux détectés (toutes les façons dont le PMU les écrit) ; carte de Tickets suggérés : « 15 partants · 1 NP ». — Coach Kamusona
- **v32** : nouvel onglet « 📖 Stratégie » (9 parties pliées : idée, note, simulation, chevaux prometteurs, méthode du frère, consensus, tickets, vérification 📌, limites). — Coach Kamusona
- **v33 (essai)** : accueil façon PMU — gros bouton rouge ⭐ Quinté+, titre « Courses du jour », bouton 📖 stratégie, liste des courses en cartes cliquables (R/C, hippodrome, prix, discipline-distance-partants, heure / ⏱ / 🔴 En cours) ; une course touchée ouvre sa page complète (ruban, 🤖 IA, 📌, tickets, frère, consensus, outils) avec ← Retour ; onglet Tickets suggérés supprimé ; carte de course qui s'adapte à la hauteur sur iPhone. — Coach Kamusona
- **v33b** : couleurs bleues (au lieu du vert PMU) ; cartes de course vraiment cliquables (bouton bleu « 👆 Ouvrir » qui recouvre la carte) ; bandeau « 👆 Touche une course pour l'ouvrir » ; plus d'espace blanc sous le ruban sur ordinateur. — Coach Kamusona
- **v33c** : bouton stratégie retiré de l'accueil (déjà dans l'onglet 📖 Stratégie) ; bandeau bleu en gras « 👆 Touche une course pour voir les tickets suggérés par l'IA Kamusona ». — Coach Kamusona
- **v33d** : ruban de course en HTML simple (hauteur automatique : plus de grand espace vide sur téléphone ni sur ordinateur) ; compte à rebours + 🔔 Alerte dans une petite barre juste dessous ; titre complet visible. — Coach Kamusona
- **v33e** : consensus — affiche tous les non-partants (même ceux qu'aucun expert ne cite) et « 14 partants + 2 non-partant(s) ». — Coach Kamusona
- **v34** : 🧩 Ticket Kamusona mix — 2 bases de l'IA + complément choisi par plusieurs méthodes (🤖 IA, 💎 outsider prometteur, 💰 cote intéressante, 👪 frère), avec le coût du champ réduit (Quinté+, Quarté+, Tiercé, Trio). — Coach Kamusona
- **v34b** : 📌 garde aussi le 🧩 Mix et la méthode du frère (strict/mixte) ; Arrivées affiche la meilleure stratégie (nombre de chevaux dans les 5, objectif 3 à 4). — Coach Kamusona
- **v34c** : Arrivées — sans 📌, le Mix et la méthode du frère sont aussi comparés (lignes 🔁, recalculés) ; pastille « champ réduit » qui ne se coupe plus. — Coach Kamusona
- **v34d** : consensus — la case des pronostics est propre à chaque course (plus de pronos de la veille ou d'une autre course) ; méthode du frère : « cotes pas encore publiées » au lieu de « 2 sans cote » le matin. — Coach Kamusona

- **v35** : le Ticket Kamusona mix utilise aussi les pronos des experts (🗳️) — bases IA + experts dès 3 sources collées.
- **v36** : signes 🎯 chasseur de places (3e-5e) et 💸 cote en forte baisse dans le Mix, pour trouver les chevaux de l arrière.
- **v37** : le Mix affiche des tickets unitaires conseillés (Quinté+, Quarté+, Tiercé) au lieu des coûts en champ réduit.
- **v38** : 🔎 Radar outsiders dans 🗳️ Consensus — jusqu'à 3 chevaux hors du top 8 de la presse avec au moins un signe fort (💶 cote parmi les 6 plus basses, 🤖 6 premiers du moteur, 🩹 dernière course ratée mais 2 fois dans les 5 avant). Une ligne « Radar outsiders : … » est prête à coller dans 🏁 Arrivées pour mesurer sur 20 à 30 courses. Le radar ne change pas le consensus. — Coach Kamusona
- **v38b** (audit) : radar — signes renommés 💶 (le marché le voit) et 🩹 (course avec excuse) pour ne pas confondre avec 💸 cote en forte baisse (Mix) et 🔁 recalculé (Arrivées). — Coach Kamusona
- **v39** : 📒 Journal de mes mises dans 🏁 Arrivées (mise, gain, bilan en €, export/rechargement .csv) ; 🎯 régularité 3e-5e lue dans la musique (au moins 3 fois sur les 8 dernières courses) ajoutée au 🔎 radar et au signe 🎯 du Mix (jamais pour un favori). — Coach Kamusona
- **v40** : 🔎 Tickets chevaux cachés (sous le radar) — Quinté+, Quarté+, Tiercé : les chevaux sûrs du consensus en tête, les outsiders du radar (entourés en jaune) aux dernières places ; lignes prêtes à coller dans 🏁 Arrivées. — Coach Kamusona
- **v41** : 🔎 Tickets chevaux cachés remontés juste sous le Mix et toujours visibles (sans presse : signes IA 🎯💸💎, jamais un favori ; avec presse : le radar) et gardés par le 📌 ; méthode du grand frère compacte (Pairs/Impairs + une carte Quinté+/Tiercé strict et mixte, le reste replié). — Coach Kamusona
- **v42** : 📈 cheval en progression (chaque course meilleure que la précédente, en partant de loin, ex. 0a 8a 7a 6a 5a ; jamais un favori) — nouveau signe dans le Mix, le 🔎 radar et les tickets chevaux cachés. — Coach Kamusona
- **v43** : 🟢 pastille « Petite course » (8 partants ou moins) sur les cartes et le ruban ; carte « 💡 Conseil petite course » sous les tickets IA (Couplé, Trio, Super 4 conseillé seulement si les 2 premiers sont nettement devant). — Coach Kamusona
- **v44** : 👴 méthode Gaby dans le 🔎 radar — parmi les chevaux oubliés par la presse, les 3 plus petites cotes (30 au plus). Méthode du grand frère Gaby Tshik (Deauville 21/12 : Couplé placé 6-8, 2 € → 53 €). — Coach Kamusona
- **v45** : 🎟️ Mon ticket — un seul ticket, 6 styles au choix (👍 Logique, ⚖️ Équilibré, 😲 Surprises, 🎲 Hasard pondéré avec « Nouveau tirage », 👪 Pair / Impair, 👴 Gaby) ; le 📌 garde aussi les tickets 🎲 et 👴. — Coach Kamusona
- **v46** : 👪 Pair / Impair affiche le 🔄 remplaçant (6e cheval du groupe) à échanger avec le 5e du Quinté. — Coach Kamusona
- **v47** : 👴 méthode Gaby selon sa feuille (liste Equidia via une ligne « Gaby: », sinon la presse), volet 👴 à part du radar ; les 6 boutons de 🎟️ Mon ticket et le 🔄 remplaçant restent. — Coach Kamusona
- **v47b** : curseur « Poids de l'avis de l'IA » du consensus réglé à 100 par défaut (IA seule), à baisser si on veut. — Coach Kamusona
- **v48** : page allégée — Tickets IA : 3 paris ouverts (Quinté/Quarté/Tiercé, ou Couplé/Trio/Super 4 en petite course), le reste dans « ➕ Autres paris IA » ; 🧩 Mix, 🔎 cachés, 👪 frère en détail et 🎟️ tickets consensus repliés (doublons de 🎟️ Mon ticket). — Coach Kamusona

---

## Mise à jour du 28/12/2026

- `app.py` : remise en place du vrai Kamusona Turf (celui de Radar avait été déposé ici par erreur le 27/12 et empêchait l'appli de s'ouvrir). Le contrôle des partants accepte aussi les courses avec non-partants.
- `collect.py` : le robot du soir garde la bonne date après minuit et reprend tout seul les soirs sans arrivées.
- `scoring.py` : une 10e, 11e ou 12e place n'est plus lue comme une bonne place.
- `calibrate.py` : message clair s'il n'y a qu'une seule journée de données.

© 2026 Coach Kamusona — Tous droits réservés.
