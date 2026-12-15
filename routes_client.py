# =========================================================
#  KendeSafe - Espace CLIENT (passager)
# =========================================================
import random
import secrets
from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, session, abort
from werkzeug.security import generate_password_hash, check_password_hash

import config
from db import query, execute
from helpers import (client_required, current_client, verifier_qr, vehicule_complet, normaliser_plaque,
                     longueur_trajet, flash_ok, flash_err, enregistrer_photo, supprimer_photo)

bp = Blueprint("client", __name__)


def course_du_client(course_id):
    c = query("SELECT * FROM courses WHERE id=%s AND client_id=%s", (course_id, session["user_id"]), one=True)
    if not c:
        abort(404)
    return c


def course_active():
    return query("SELECT * FROM courses WHERE client_id=%s AND statut IN ('en_cours','alerte') ORDER BY id DESC LIMIT 1",
                 (session["user_id"],), one=True)


def lien_suivant(defaut):
    s = request.values.get("suivant", "")
    return s if s.startswith("/") and not s.startswith("//") else defaut


# ---------------------------------------------------------
#  ENTRÉE COMMUNE clients + chauffeurs (connexion / inscription)
#  Un sélecteur en haut de l'écran choisit « client » ou « chauffeur ».
#  L'administration a sa propre entrée : /admin/connexion
# ---------------------------------------------------------
def role_choisi():
    return "chauffeur" if request.values.get("role") == "chauffeur" else "client"


def ouvrir_session(role, compte):
    session.clear()
    session.update(role=role, user_id=compte["id"], nom=compte["nom"], photo=compte.get("photo"))


@bp.route("/connexion", methods=["GET", "POST"])
def connexion():
    role = role_choisi()
    if request.method == "POST":
        tel = request.form.get("telephone", "").replace(" ", "")
        mdp = request.form.get("mot_de_passe", "")
        table = "chauffeurs" if role == "chauffeur" else "clients"
        compte = query(f"SELECT * FROM {table} WHERE telephone=%s", (tel,), one=True)
        if not compte or not check_password_hash(compte["mot_de_passe"], mdp):
            flash_err("Numéro ou mot de passe incorrect. Vérifiez aussi que vous êtes sur le bon onglet "
                      "(client ou chauffeur).")
        elif role == "client" and compte["statut"] == "suspendu":
            flash_err("Ce compte est suspendu. Contactez le support KendeSafe.")
        elif role == "chauffeur" and compte["statut_verification"] == "suspendu":
            flash_err("Votre compte chauffeur est suspendu. Contactez KendeSafe.")
        else:
            ouvrir_session(role, compte)
            if role == "chauffeur":
                return redirect(url_for("chauffeur.tableau"))
            return redirect(lien_suivant(url_for("client.tableau")))
    return render_template("auth/connexion.html", role=role)


@bp.route("/inscription", methods=["GET", "POST"])
def inscription():
    role = role_choisi()
    entreprises = query("SELECT id, nom FROM entreprises WHERE statut_partenariat='actif' ORDER BY nom")
    if request.method == "POST":
        f = request.form
        nom = f.get("nom", "").strip()
        tel = f.get("telephone", "").replace(" ", "")
        mdp = f.get("mot_de_passe", "")
        erreur = None
        if len(nom) < 3 or len(tel) < 9:
            erreur = "Indiquez votre nom complet et un numéro de téléphone valide."
        elif len(mdp) < 6:
            erreur = "Le mot de passe doit contenir au moins 6 caractères."
        elif mdp != f.get("confirmation", ""):
            erreur = "Les deux mots de passe ne sont pas identiques."
        elif role == "client" and query("SELECT id FROM clients WHERE telephone=%s", (tel,), one=True):
            erreur = "Ce numéro a déjà un compte client. Connectez-vous."
        elif role == "chauffeur" and query("SELECT id FROM chauffeurs WHERE telephone=%s", (tel,), one=True):
            erreur = "Ce numéro a déjà un compte chauffeur. Connectez-vous."
        if role == "chauffeur" and not erreur:
            plaque = normaliser_plaque(f.get("plaque"))
            if not (f.get("numero_permis", "").strip() and plaque and f.get("marque", "").strip()
                    and f.get("modele", "").strip() and f.get("couleur", "").strip()):
                erreur = "Remplissez le permis et toutes les informations du véhicule."
            elif query("SELECT id FROM vehicules WHERE plaque=%s", (plaque,), one=True):
                erreur = "Cette plaque est déjà enregistrée. Contactez KendeSafe si c'est votre véhicule."
        photo = None
        if not erreur:
            try:
                photo = enregistrer_photo(request.files.get("photo"), role)
            except ValueError as e:
                erreur = str(e)
        if erreur:
            flash_err(erreur)
            return render_template("auth/inscription.html", role=role, entreprises=entreprises, f=f)

        if role == "client":
            uid = execute("INSERT INTO clients (nom, telephone, mot_de_passe, photo) VALUES (%s,%s,%s,%s)",
                          (nom, tel, generate_password_hash(mdp), photo))
            ouvrir_session("client", {"id": uid, "nom": nom, "photo": photo})
            flash_ok("Bienvenue sur KendeSafe ! Ajoutez maintenant vos contacts de confiance.")
            return redirect(url_for("client.contacts"))

        uid = execute("""INSERT INTO chauffeurs (entreprise_id, nom, telephone, mot_de_passe, photo, numero_permis,
                         statut_verification) VALUES (%s,%s,%s,%s,%s,%s,'en_attente')""",
                      (f.get("entreprise_id", type=int) or None, nom, tel, generate_password_hash(mdp), photo,
                       f.get("numero_permis", "").strip()[:50]))
        execute("INSERT INTO vehicules (chauffeur_id, plaque, marque, modele, couleur) VALUES (%s,%s,%s,%s,%s)",
                (uid, normaliser_plaque(f.get("plaque")), f["marque"].strip()[:60], f["modele"].strip()[:60],
                 f["couleur"].strip()[:40]))
        ouvrir_session("chauffeur", {"id": uid, "nom": nom, "photo": photo})
        flash_ok("Inscription envoyée ! Votre compte sera actif dès que l'administration l'aura validé.")
        return redirect(url_for("chauffeur.tableau"))
    return render_template("auth/inscription.html", role=role, entreprises=entreprises, f={})


@bp.route("/deconnexion")
def deconnexion():
    role = session.get("role")
    session.clear()
    if role == "admin":
        return redirect(url_for("admin.connexion"))
    return redirect(url_for("client.connexion", role=role or "client"))


# Photo obligatoire : un client sans photo (ancien compte) doit d'abord l'ajouter
@bp.before_app_request
def exiger_photo():
    role = session.get("role")
    if role not in ("client", "chauffeur") or session.get("photo"):
        return
    point = request.endpoint or ""
    libres = ("client.parametres", "chauffeur.parametres", "client.deconnexion", "static", "api.suivi")
    if point in libres:
        return
    table = "clients" if role == "client" else "chauffeurs"
    compte = query(f"SELECT photo FROM {table} WHERE id=%s", (session["user_id"],), one=True)
    if compte and compte["photo"]:
        session["photo"] = compte["photo"]
        return
    if request.path.startswith("/api/"):
        return
    flash_err("Votre photo est obligatoire : ajoutez-la pour continuer.")
    return redirect(url_for("client.parametres" if role == "client" else "chauffeur.parametres"))


# ---------------------------------------------------------
#  Accueil de l'application
# ---------------------------------------------------------
@bp.route("/app")
@client_required
def tableau():
    uid = session["user_id"]
    contacts = query("SELECT * FROM contacts_confiance WHERE client_id=%s", (uid,))
    courses = query("""SELECT co.*, v.plaque FROM courses co JOIN vehicules v ON v.id = co.vehicule_id
                       WHERE co.client_id=%s AND co.statut NOT IN ('en_cours','alerte')
                       ORDER BY co.heure_depart DESC LIMIT 3""", (uid,))
    stats = query("""SELECT COUNT(*) AS nb, COALESCE(SUM(distance_km),0) AS km FROM courses
                     WHERE client_id=%s AND statut IN ('arrivee','mi_chemin')""", (uid,), one=True)
    return render_template("client/index.html", client=current_client(), contacts=contacts,
                           courses=courses, active=course_active(), stats=stats)


# ---------------------------------------------------------
#  Étape 1 : vérifier un véhicule par sa plaque
# ---------------------------------------------------------
@bp.route("/app/verifier")
@client_required
def verifier():
    plaque = normaliser_plaque(request.args.get("plaque"))
    if not plaque:
        return redirect(url_for("client.tableau"))
    v = vehicule_complet("REPLACE(UPPER(v.plaque),' ','') = %s AND v.actif = 1", (plaque.replace(" ", ""),))
    if not v:
        return render_template("client/non_reconnu.html", plaque=plaque)
    return render_template("client/fiche.html", v=v, qr_ok=False)


@bp.route("/app/signaler-vehicule", methods=["POST"])
@client_required
def signaler_vehicule():
    plaque = normaliser_plaque(request.form.get("plaque"))
    execute("""INSERT INTO alertes (client_id, type, latitude, longitude, message)
               VALUES (%s,'vehicule_non_reconnu',%s,%s,%s)""",
            (session["user_id"], request.form.get("lat") or None, request.form.get("lng") or None,
             f"Plaque : {plaque or 'inconnue'} — {request.form.get('details', '')[:300]}"))
    flash_ok("Signalement envoyé à l'équipe de sécurité. Ne montez pas dans ce véhicule.")
    return redirect(url_for("client.tableau"))


# ---------------------------------------------------------
#  Étape 2 : scanner le QR du véhicule
# ---------------------------------------------------------
@bp.route("/app/scanner")
@client_required
def scanner():
    mode = request.args.get("mode", "depart")
    course = None
    if mode == "arrivee":
        course = course_du_client(request.args.get("course", type=int))
    elif course_active():
        return redirect(url_for("client.course", course_id=course_active()["id"]))
    return render_template("client/scanner.html", mode=mode, course=course)


@bp.route("/app/confirmer")
@client_required
def confirmer():
    token = request.args.get("t", "")
    v = verifier_qr(token)
    if not v:
        return render_template("client/non_reconnu.html", plaque="", qr_invalide=True)
    return render_template("client/fiche.html", v=v, qr_ok=True, token=token)


# ---------------------------------------------------------
#  Étape 3 : démarrer la course (1er scan)
# ---------------------------------------------------------
@bp.route("/app/course/demarrer", methods=["POST"])
@client_required
def demarrer():
    active = course_active()
    if active:
        return redirect(url_for("client.course", course_id=active["id"]))
    token = request.form.get("t", "")
    v = verifier_qr(token)
    if not v:
        flash_err("QR code non valide. Ne montez pas dans ce véhicule.")
        return redirect(url_for("client.tableau"))
    if v["statut_verification"] != "verifie":
        flash_err("Ce chauffeur n'est pas vérifié par KendeSafe. Par sécurité, la course ne peut pas démarrer.")
        return redirect(url_for("client.tableau"))
    f = request.form
    course_id = execute("""INSERT INTO courses (client_id, chauffeur_id, vehicule_id, code_confirmation, token_suivi,
                           heure_depart, depart_lat, depart_lng, depart_adresse, destination_prevue, dest_lat, dest_lng)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                        (session["user_id"], v["chauffeur_id"], v["id"], f"{random.randint(0, 9999):04d}",
                         secrets.token_hex(16), datetime.now(), f.get("lat") or None, f.get("lng") or None,
                         (f.get("adresse") or "")[:250] or None, (f.get("destination") or "")[:250] or None,
                         f.get("dest_lat") or None, f.get("dest_lng") or None))
    if f.get("lat") and f.get("lng"):
        execute("INSERT INTO positions (course_id, latitude, longitude) VALUES (%s,%s,%s)",
                (course_id, f["lat"], f["lng"]))
    return redirect(url_for("client.course", course_id=course_id, partager=1))


# ---------------------------------------------------------
#  Étape 4 : course en cours (suivi, SOS, alertes)
# ---------------------------------------------------------
@bp.route("/app/course/<int:course_id>")
@client_required
def course(course_id):
    c = course_du_client(course_id)
    if c["statut"] not in ("en_cours", "alerte"):
        return redirect(url_for("client.detail", course_id=course_id))
    v = vehicule_complet("v.id=%s", (c["vehicule_id"],))
    positions = query("SELECT latitude, longitude FROM positions WHERE course_id=%s ORDER BY id", (course_id,))
    contacts = query("SELECT * FROM contacts_confiance WHERE client_id=%s", (session["user_id"],))
    lien = f"{config.APP_URL}/suivi/{c['token_suivi']}"
    return render_template("client/course.html", c=c, v=v, positions=positions, contacts=contacts, lien=lien)


# ---------------------------------------------------------
#  Étape 5 : 2e scan à l'arrivée
# ---------------------------------------------------------
@bp.route("/app/course/<int:course_id>/arrivee", methods=["GET", "POST"])
@client_required
def arrivee(course_id):
    c = course_du_client(course_id)
    if c["statut"] not in ("en_cours", "alerte"):
        return redirect(url_for("client.detail", course_id=course_id))
    token = request.values.get("t", "")
    v = verifier_qr(token)
    if not v or v["id"] != c["vehicule_id"]:
        flash_err("Ce QR code ne correspond pas au véhicule de votre course. Scannez le QR du bon véhicule.")
        return redirect(url_for("client.scanner", mode="arrivee", course=course_id))
    if request.method == "GET":
        return render_template("client/arrivee.html", c=c, v=v, token=token)

    statut = "mi_chemin" if request.form.get("statut") == "mi_chemin" else "arrivee"
    lat, lng = request.form.get("lat") or None, request.form.get("lng") or None
    if lat and lng:
        execute("INSERT INTO positions (course_id, latitude, longitude) VALUES (%s,%s,%s)", (course_id, lat, lng))
    pos = query("SELECT latitude, longitude FROM positions WHERE course_id=%s ORDER BY id", (course_id,))
    execute("""UPDATE courses SET heure_arrivee=%s, arrivee_lat=%s, arrivee_lng=%s, distance_km=%s, statut=%s
               WHERE id=%s""", (datetime.now(), lat, lng, longueur_trajet(pos), statut, course_id))
    execute("UPDATE chauffeurs SET nb_courses = nb_courses + 1 WHERE id=%s", (c["chauffeur_id"],))
    return redirect(url_for("client.fin", course_id=course_id))


@bp.route("/app/course/<int:course_id>/fin", methods=["GET", "POST"])
@client_required
def fin(course_id):
    c = course_du_client(course_id)
    v = vehicule_complet("v.id=%s", (c["vehicule_id"],))
    deja = query("SELECT id FROM evaluations WHERE course_id=%s", (course_id,), one=True)
    if request.method == "POST" and not deja:
        note = max(1, min(5, request.form.get("note", type=int) or 5))
        execute("""INSERT INTO evaluations (course_id, note, tags, commentaire, motif_signalement)
                   VALUES (%s,%s,%s,%s,%s)""",
                (course_id, note, ",".join(request.form.getlist("tags"))[:250],
                 request.form.get("commentaire", "")[:500] or None, request.form.get("motif") or None))
        execute("""UPDATE chauffeurs SET note_moyenne = (SELECT ROUND(AVG(e.note),1) FROM evaluations e
                   JOIN courses co ON co.id = e.course_id WHERE co.chauffeur_id=%s) WHERE id=%s""",
                (c["chauffeur_id"], c["chauffeur_id"]))
        flash_ok("Merci ! Votre avis rend les trajets plus sûrs pour tout le monde.")
        return redirect(url_for("client.tableau"))
    contacts = query("SELECT nom FROM contacts_confiance WHERE client_id=%s", (session["user_id"],))
    return render_template("client/fin.html", c=c, v=v, deja=deja, contacts=contacts)


# ---------------------------------------------------------
#  Historique, détail, objets perdus
# ---------------------------------------------------------
@bp.route("/app/courses")
@client_required
def historique():
    courses = query("""SELECT co.*, v.plaque, v.marque, v.modele, ch.nom AS chauffeur_nom, e.note
                       FROM courses co JOIN vehicules v ON v.id = co.vehicule_id
                       LEFT JOIN chauffeurs ch ON ch.id = co.chauffeur_id
                       LEFT JOIN evaluations e ON e.course_id = co.id
                       WHERE co.client_id=%s ORDER BY co.heure_depart DESC""", (session["user_id"],))
    return render_template("client/historique.html", courses=courses)


@bp.route("/app/courses/<int:course_id>")
@client_required
def detail(course_id):
    c = course_du_client(course_id)
    v = vehicule_complet("v.id=%s", (c["vehicule_id"],))
    positions = query("SELECT latitude, longitude FROM positions WHERE course_id=%s ORDER BY id", (course_id,))
    ev = query("SELECT * FROM evaluations WHERE course_id=%s", (course_id,), one=True)
    objets = query("SELECT * FROM objets_perdus WHERE course_id=%s", (course_id,))
    return render_template("client/detail.html", c=c, v=v, positions=positions, ev=ev, objets=objets)


@bp.route("/app/courses/<int:course_id>/objet-perdu", methods=["POST"])
@client_required
def objet_perdu(course_id):
    course_du_client(course_id)
    desc = request.form.get("description", "").strip()
    if len(desc) < 3:
        flash_err("Décrivez l'objet oublié.")
    else:
        execute("INSERT INTO objets_perdus (course_id, client_id, description) VALUES (%s,%s,%s)",
                (course_id, session["user_id"], desc[:500]))
        flash_ok("Déclaration envoyée. Le chauffeur et l'équipe KendeSafe sont prévenus.")
    return redirect(url_for("client.detail", course_id=course_id))


# ---------------------------------------------------------
#  Contacts de confiance
# ---------------------------------------------------------
@bp.route("/app/contacts", methods=["GET", "POST"])
@client_required
def contacts():
    uid = session["user_id"]
    liste = query("SELECT * FROM contacts_confiance WHERE client_id=%s", (uid,))
    if request.method == "POST":
        nom = request.form.get("nom", "").strip()
        tel = request.form.get("telephone", "").replace(" ", "")
        if len(liste) >= config.MAX_CONTACTS:
            flash_err(f"Vous avez déjà {config.MAX_CONTACTS} contacts de confiance.")
        elif len(nom) < 2 or len(tel) < 9:
            flash_err("Indiquez un nom et un numéro valide.")
        else:
            execute("INSERT INTO contacts_confiance (client_id, nom, telephone) VALUES (%s,%s,%s)", (uid, nom, tel))
            flash_ok(f"{nom} suivra désormais vos courses.")
        return redirect(url_for("client.contacts"))
    return render_template("client/contacts.html", contacts=liste)


@bp.route("/app/contacts/<int:contact_id>/supprimer", methods=["POST"])
@client_required
def supprimer_contact(contact_id):
    execute("DELETE FROM contacts_confiance WHERE id=%s AND client_id=%s", (contact_id, session["user_id"]))
    flash_ok("Contact retiré.")
    return redirect(url_for("client.contacts"))


# ---------------------------------------------------------
#  Paramètres du client (photo, nom, téléphone, mot de passe)
# ---------------------------------------------------------
@bp.route("/app/profil")
@client_required
def profil():
    return redirect(url_for("client.parametres"))


@bp.route("/app/parametres", methods=["GET", "POST"])
@client_required
def parametres():
    c = current_client()
    if request.method == "POST":
        f = request.form
        nom, tel = f.get("nom", "").strip(), f.get("telephone", "").replace(" ", "")
        if len(nom) < 3 or len(tel) < 9:
            flash_err("Nom et téléphone obligatoires.")
            return redirect(url_for("client.parametres"))
        if query("SELECT id FROM clients WHERE telephone=%s AND id<>%s", (tel, c["id"]), one=True):
            flash_err("Ce numéro est déjà utilisé par un autre compte.")
            return redirect(url_for("client.parametres"))
        if f.get("nouveau"):
            if not check_password_hash(c["mot_de_passe"], f.get("actuel", "")):
                flash_err("Mot de passe actuel incorrect.")
                return redirect(url_for("client.parametres"))
            if len(f["nouveau"]) < 6 or f["nouveau"] != f.get("confirmation", ""):
                flash_err("Nouveau mot de passe : 6 caractères minimum, identique dans les deux champs.")
                return redirect(url_for("client.parametres"))
            execute("UPDATE clients SET mot_de_passe=%s WHERE id=%s", (generate_password_hash(f["nouveau"]), c["id"]))
        fichier = request.files.get("photo")
        if fichier and fichier.filename:
            try:
                photo = enregistrer_photo(fichier, "client")
            except ValueError as e:
                flash_err(str(e))
                return redirect(url_for("client.parametres"))
            supprimer_photo(c["photo"])
            execute("UPDATE clients SET photo=%s WHERE id=%s", (photo, c["id"]))
            session["photo"] = photo
        execute("UPDATE clients SET nom=%s, telephone=%s WHERE id=%s", (nom, tel, c["id"]))
        session["nom"] = nom
        flash_ok("Vos paramètres ont été enregistrés.")
        return redirect(url_for("client.parametres"))
    stats = query("""SELECT COUNT(*) AS nb, COALESCE(SUM(distance_km),0) AS km FROM courses
                     WHERE client_id=%s AND statut IN ('arrivee','mi_chemin')""", (c["id"],), one=True)
    return render_template("client/parametres.html", c=c, stats=stats)
