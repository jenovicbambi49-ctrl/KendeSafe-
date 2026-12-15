# KendeSafe – Application de sécurité pour les courses (Kinshasa)

KendeSafe sert d'intermédiaire entre les entreprises de transport (VTC, taxis) et leurs clients :
- le client **vérifie le chauffeur** (photo, plaque, couleur) avant de monter ;
- il **scanne le QR code** du véhicule : la course est enregistrée (heure, lieu de départ, trajet GPS) ;
- ses **proches suivent le trajet** en direct grâce à un lien ;
- il dispose d'un **bouton SOS**, d'une **alerte de détour** et d'une **alerte d'arrêt prolongé** ;
- à l'arrivée, un **second scan** clôture la course, puis il note le chauffeur.

L'application est **responsive** : elle s'adapte au téléphone, à la tablette et à l'ordinateur.
Elle est aussi **installable sur téléphone** comme une vraie application (PWA).

---

## 0. Deux façons d'ouvrir le même dossier

| Façon | Comment | Ce qu'on obtient |
|---|---|---|
| **Application complète** | XAMPP → Start MySQL, puis double-clic sur **lancer.bat** → http://localhost:5000 | Vraie base MySQL : les comptes, photos et courses s'enregistrent |
| **Voir le design** | Ouvrir le dossier dans **VS Code**, clic droit sur `index.html` → **Open with Live Server** | Toutes les pages avec le design, en mode démo (données d'exemple) |

Les pages de chaque espace sont rangées dans leur dossier, avec la page centrale `index.html`
et sa feuille de style `index.css` :

```
index.html  index.css  index.js     Accueil
client/     index.html  index.css   Espace client (+ fiche, scanner, course, parametres…)
chauffeur/  index.html  index.css   Espace chauffeur (+ attente, courses, parametres…)
admin/      index.html  index.css   Administration (+ connexion, alertes, chauffeurs…)
connexion/  inscription/  suivi/    Entrée commune et suivi des proches
img/  uploads/  vendor/             Logo, photos de démo, cartes et icônes
```

**Un seul CSS par espace pour les deux façons** : l'application Python charge elle aussi
`client/index.css`, `chauffeur/index.css`, `admin/index.css`… Si vous modifiez une couleur dans
`client/index.css`, elle change à la fois dans Live Server et dans l'application.
Les couleurs sont tout en haut de chaque fichier, dans `:root`.

---

## 1. Ce qu'il faut installer

| Logiciel | Pourquoi | Lien |
|---|---|---|
| Python 3.10 ou plus | fait tourner l'application | python.org |
| XAMPP (ou WAMP) | fournit MySQL + phpMyAdmin | apachefriends.org |

Pendant l'installation de Python, cochez **« Add Python to PATH »**.

## 2. Installation (Windows)

1. Décompressez le dossier `kendesafe` (par exemple dans `C:\projets\kendesafe`).
2. Ouvrez **XAMPP Control Panel** et cliquez sur **Start** devant **MySQL**.
3. Ouvrez un terminal (cmd) dans le dossier du projet :
   ```
   cd C:\projets\kendesafe
   pip install -r requirements.txt
   ```
4. Si votre MySQL a un mot de passe, modifiez `DB_PASSWORD` dans **config.py**
   (avec XAMPP : utilisateur `root`, mot de passe vide, rien à changer).
5. Créez la base et les données de démonstration :
   ```
   python init_db.py
   ```
   *(Vous pouvez aussi importer `database/schema.sql` dans phpMyAdmin, mais la base sera vide : sans comptes.)*
6. Lancez l'application : double-cliquez sur **lancer.bat** (ou tapez `python app.py`).
7. Ouvrez **http://localhost:5000** dans votre navigateur.

## 3. Les deux entrées et les comptes de démonstration

**Entrée 1 – clients et chauffeurs** : `http://localhost:5000/connexion`
Un sélecteur en haut de l'écran choisit « Je suis client » ou « Je suis chauffeur ».
Les inscriptions se font au même endroit (`/inscription`). La photo est obligatoire pour tous.
Un chauffeur qui s'inscrit reste **en attente** jusqu'à la validation par l'administration.

**Entrée 2 – administration** : `http://localhost:5000/admin/connexion`
Elle n'apparaît sur aucune page publique : seule l'équipe connaît l'adresse.

| Espace | Identifiant | Mot de passe |
|---|---|---|
| Client | 0810000001 | client123 |
| Chauffeur validé | 0990000001 | chauffeur123 |
| Chauffeur en attente | 0990000005 | chauffeur123 |
| Chauffeur refusé | 0990000006 | chauffeur123 |
| Administrateur | admin@kendesafe.cd | admin123 |

Chaque espace a sa page **Paramètres** (photo, nom, téléphone ou email, mot de passe).
Pour un chauffeur validé, changer la photo, le permis ou le véhicule renvoie le dossier
en vérification : c'est une règle de sécurité.

## 4. Tester un parcours complet sur un seul ordinateur

1. Connectez-vous à l'**admin**, ouvrez **Véhicules & QR**, cliquez sur **Imprimer** pour le véhicule `1234 AB 01`.
   Le code sous le QR (ex. `1.1.a3f9…`) peut être saisi à la main si vous n'avez pas de caméra.
2. Dans un autre navigateur (ou en navigation privée), connectez-vous en **client**.
3. Tapez la plaque `1234 AB 01` → la fiche du chauffeur s'affiche.
4. Cliquez sur **Scanner le QR** → scannez l'étiquette ou collez le code → **Démarrer la course**.
5. Sur la page de course : essayez le **SOS** (appui long 3 s), **Partager le trajet**, puis **Scanner l'arrivée**.
6. Revenez dans l'**admin** : la course, l'alerte et l'évaluation apparaissent.

## 5. Tester sur un vrai téléphone (caméra + GPS)

Les navigateurs n'autorisent la caméra et le GPS **qu'en HTTPS**. Pour le tester sur le même Wi-Fi :

1. Trouvez l'adresse IP de l'ordinateur : `ipconfig` → « Adresse IPv4 » (ex. `192.168.1.20`).
2. Dans le terminal :
   ```
   set KS_HTTPS=1
   set KS_APP_URL=https://192.168.1.20:5000
   python app.py
   ```
3. Sur le téléphone, ouvrez `https://192.168.1.20:5000` et acceptez l'avertissement de certificat.
4. Menu du navigateur → **« Ajouter à l'écran d'accueil »** : KendeSafe s'installe comme une app.

> `KS_APP_URL` est l'adresse mise dans les QR codes. Après l'avoir changée, réimprimez les QR.

## 6. Organisation du code

```
kendesafe/
├── lancer.bat           Lancement en un double-clic (Windows)
├── app.py               Application principale (pages publiques, filtres)
├── config.py            Réglages : MySQL, clé secrète, règles de sécurité
├── db.py                Connexion MySQL
├── helpers.py           Connexion, CSRF, QR signés, calcul de distance
├── routes_client.py     Entrée commune (connexion/inscription) + espace client
├── routes_chauffeur.py  Espace chauffeur (attente de validation, QR, paramètres)
├── routes_admin.py      Back-office (tableau de bord, alertes, chauffeurs, QR…)
├── routes_api.py        API JSON (positions GPS, alertes, suivi en direct)
├── init_db.py           Crée la base + données de démo
├── database/schema.sql  Structure MySQL (11 tables)
├── templates/           Pages de l'application Python (client/index.html, chauffeur/index.html,
│                        admin/index.html, public/index.html = pages centrales)
├── client/ chauffeur/ admin/ …  Pages Live Server + index.css de chaque espace (voir § 0)
└── static/
    ├── img/logo.png     Logo (img/logo-complet.png = icône complète de l'app)
    ├── js/app.js        Scan QR, GPS, SOS, détection de détour, cartes
    ├── js/admin.js      Menu mobile, carte en direct de l'admin
    └── vendor/          Leaflet (cartes) et html5-qrcode (scanner)
```

## 6 bis. Icônes Flaticon

L'œil des champs mot de passe vient de **Flaticon UIcons** (style « regular rounded »), installé dans
`static/vendor/uicons/` pour fonctionner même sans Internet. Pour ajouter une icône :
`<i class="fi fi-rr-NOM"></i>` (noms sur flaticon.com/uicons). L'usage gratuit demande le crédit
« Uicons by Flaticon », placé en bas de la page d'accueil.

## 7. Géolocalisation réelle (Kinshasa)

- **Position** : GPS réel du téléphone, avec l'adresse lisible du point de départ (OpenStreetMap).
- **Destination** : recherche d'adresses limitée à Kinshasa (Photon / OpenStreetMap), lieux fréquents
  proposés, ou choix en touchant la carte.
- **Itinéraire** : calculé par les routes (OSRM). Il affiche la distance et la durée estimée hors embouteillages.
- **Détour** : si le véhicule s'écarte de plus de 400 m de l'itinéraire, l'application demande « Tout va bien ? ».

Ces services sont gratuits mais limités : ils conviennent pour les tests et la présentation.
Pour une vraie mise en service, on passe à un fournisseur payant (Google Maps Platform, Mapbox)
ou on héberge ses propres serveurs OSRM et Photon.

## 8. Sécurité intégrée

- **QR signés (HMAC)** : un faux QR est refusé. L'admin peut **révoquer** un QR copié (bouton « Régénérer »).
- **Mots de passe hachés** (Werkzeug), **protection CSRF** sur tous les formulaires.
- Un chauffeur **non vérifié** ne peut pas démarrer de course.
- Positions GPS enregistrées **uniquement pendant une course**.
- **Mode hors ligne** : les positions sont gardées dans le téléphone et renvoyées au retour du réseau.

## 9. À faire pour une vraie mise en production

- **SMS automatiques** aux proches : brancher une passerelle (ex. Africa's Talking) à l'endroit
  indiqué dans `routes_api.py`. En attendant, le client partage le lien par WhatsApp ou SMS.
- **Code SMS à l'inscription** (vérification du numéro).
- **Espace entreprise** (statistiques par flotte), prévu en version 2 dans le cahier des charges.
- Changer `SECRET_KEY` dans `config.py`, désactiver `debug=True`, héberger en HTTPS.
