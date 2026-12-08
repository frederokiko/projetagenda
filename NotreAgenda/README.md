# Notre Agenda — première version du projet

Application personnelle Android en Python/Kivy, avec stockage local SQLite.
Chaque téléphone dispose de sa propre base de données : aucune synchronisation réseau.

## Contenu de cette première base
- Ajout, consultation, modification et suppression de rendez-vous
- Personnes enregistrées dans une liste persistante
- Catégories et icônes
- Vues À venir / Aujourd'hui / Passés / Tous
- Priorité, statut, checklist et champ de récurrence
- Export de sauvegarde JSON
- Export PDF sur ordinateur avec ReportLab

## 1. Préparer l'environnement sur ordinateur
Installer Python 3.11 (ou une version compatible Kivy), puis dans le terminal VS Code :

```bash
python -m venv .venv
```

Windows :
```bash
.venv\Scripts\activate
```

Linux/macOS :
```bash
source .venv/bin/activate
```

Installer les dépendances :
```bash
python -m pip install --upgrade pip
pip install kivy reportlab
```

Lancer :
```bash
python main.py
```

## 2. Données et sauvegardes
La base SQLite est créée automatiquement dans le dossier de données privé de l'application.
Le bouton Sauvegarder produit un fichier JSON dans ce même dossier. Pour une vraie sauvegarde,
copier ce fichier hors du téléphone (ordinateur, clé USB ou stockage personnel).

La fonction de restauration est disponible dans `backup.py` et sera reliée à un écran
Importer une sauvegarde dans une prochaine étape.

## 3. Préparation Android
La compilation Android se fait généralement sous Linux ou via WSL2 sous Windows.
Buildozer n'est pas conçu pour compiler directement depuis Windows natif.

Sous Linux/WSL2, installer les dépendances Buildozer, puis :
```bash
pip install buildozer
buildozer android debug
```

Le fichier APK sera généré dans `bin/`.

Le fichier `buildozer.spec` fourni est une base de configuration, pas une garantie
de compilation immédiate sur toutes les versions Android/SDK.

## 4. Points à terminer avant une utilisation quotidienne
Cette livraison constitue le socle fonctionnel du projet, pas encore la version finale.
Les étapes suivantes sont indispensables :
1. Ajouter la vraie planification des notifications Android (veille, matin même,
   et éventuellement délai avant événement), avec gestion des redémarrages et permissions.
2. Transformer le champ récurrence en génération fiable des occurrences futures.
3. Ajouter un écran de restauration de sauvegarde et une gestion des fichiers Android.
4. Finaliser l'export PDF Android et les tests sur les deux appareils.
5. Ajouter une vraie vue calendrier mensuelle.

Ne pas considérer les rappels comme actifs dans cette version initiale : ils ne sont pas
encore programmés dans Android.
