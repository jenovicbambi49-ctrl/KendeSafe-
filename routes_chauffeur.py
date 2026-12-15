# =========================================================
#  KendeSafe - Espace CHAUFFEUR
#  Le chauffeur s'inscrit lui-même (même entrée que les clients).
#  Son compte reste "en attente" jusqu'à la validation par l'administrateur.
# =========================================================
import io

import qrcode
from flask import Blueprint, render_template, request, redirect, url_for, session, send_file, abort
from werkzeug.security import check_password_hash, generate_password_hash

from db import query, execute
from helpers import (chauffeur_required, qr_url, normaliser_plaque, enregistrer_photo, supprimer_photo,
                     flash_ok, flash_err)

bp = Blueprint("chauffeur", __name__, url_prefix="/chauffeur")


def mon_profil():
    return query("""SELECT c.*, e.nom AS entreprise_nom FROM chauffeurs c
                    LEFT JOIN entreprises e ON e.id = c.entreprise_id WHERE c.id=%s""", (session["user_id"],), one=True)


def mon_vehicule():
    return query("SELECT * FROM vehicules WHERE chauffeur_id=%s ORDER BY id LIMIT 1", (session["user_id"],), one=True)


def image_qr(texte, taille=10):
    img = qrcode.make(texte, box_size=taille, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


@bp.route("/connexion")
def connexion():
    """Ancienne adresse : les chauffeurs utilisent maintenant l'entrée commune."""
    return redirect(url_for("client.connexion", role="chauffeur"))


@bp.route("/")
@chauffeur_required
def tableau():
    ch = mon_profil()
    if not ch:
        session.clear()
        return redirect(url_for("client.connexion", role="chauffeur"))
    v = mon_vehicule()
    if ch["statut_verification"] in ("en_attente", "refuse"):
        # Écran d'attente : pas de QR tant que l'administration n'a pas validé
        return render_template("chauffeur/attente.html", ch=ch, v=v)

    uid = ch["id"]
    active = query("""SELECT co.*, cl.nom AS client_nom, cl.photo AS client_photo FROM courses co
                      JOIN clients cl ON cl.id = co.client_id
                      WHERE co.chauffeur_id=%s AND co.statut IN ('en_cours','alerte')
                      ORDER BY co.id DESC LIMIT 1""", (uid,), one=True)
    jour = query("SELECT COUNT(*) AS nb FROM courses WHERE chauffeur_id=%s AND DATE(heure_depart)=CURDATE()",
                 (uid,), one=True)
    signalements = query("""SELECT COUNT(*) AS nb FROM evaluations e JOIN courses co ON co.id = e.course_id
                            WHERE co.chauffeur_id=%s AND e.motif_signalement IS NOT NULL""", (uid,), one=True)
    return render_template("chauffeur/index.html", ch=ch, v=v, active=active,
                           jour=jour["nb"], signalements=signalements["nb"])


@bp.route("/qr.png")
@chauffeur_required
def mon_qr():
    ch, v = mon_profil(), mon_vehicule()
    if not v or ch["statut_verification"] != "verifie":
        abort(403)
    return send_file(image_qr(qr_url(v)), mimetype="image/png")


@bp.route("/courses")
@chauffeur_required
def courses():
    liste = query("""SELECT co.*, cl.nom AS client_nom, e.note FROM courses co
                     JOIN clients cl ON cl.id = co.client_id
                     LEFT JOIN evaluations e ON e.course_id = co.id
                     WHERE co.chauffeur_id=%s ORDER BY co.heure_depart DESC LIMIT 100""", (session["user_id"],))
    return render_template("chauffeur/courses.html", courses=liste)


@bp.route("/signaler", methods=["POST"])
@chauffeur_required
def signaler():
    """Le chauffeur signale un problème avec son client (sécurité du chauffeur)."""
    uid = session["user_id"]
    course = query("SELECT * FROM courses WHERE id=%s AND chauffeur_id=%s",
                   (request.form.get("course_id", type=int), uid), one=True)
    execute("""INSERT INTO alertes (course_id, client_id, chauffeur_id, type, latitude, longitude, message)
               VALUES (%s,%s,%s,'incident_chauffeur',%s,%s,%s)""",
            (course["id"] if course else None, course["client_id"] if course else None, uid,
             request.form.get("lat") or None, request.form.get("lng") or None,
             (request.form.get("motif", "") + " — " + request.form.get("details", ""))[:500]))
    flash_ok("Signalement envoyé. L'équipe de sécurité KendeSafe a été prévenue.")
    return redirect(url_for("chauffeur.tableau"))


# ---------------------------------------------------------
#  Paramètres du chauffeur
#  - nom, téléphone, mot de passe : modifiables librement
#  - photo, permis, véhicule : toute modification renvoie le dossier
#    en vérification (l'admin doit revalider), par sécurité
# ---------------------------------------------------------
@bp.route("/profil")
@chauffeur_required
def profil():
    return redirect(url_for("chauffeur.parametres"))


@bp.route("/parametres", methods=["GET", "POST"])
@chauffeur_required
def parametres():
    ch, v = mon_profil(), mon_vehicule()
    if request.method == "POST":
        f = request.form
        nom, tel = f.get("nom", "").strip(), f.get("telephone", "").replace(" ", "")
        if len(nom) < 3 or len(tel) < 9:
            flash_err("Nom et téléphone obligatoires.")
            return redirect(url_for("chauffeur.parametres"))
        if query("SELECT id FROM chauffeurs WHERE telephone=%s AND id<>%s", (tel, ch["id"]), one=True):
            flash_err("Ce numéro est déjà utilisé par un autre chauffeur.")
            return redirect(url_for("chauffeur.parametres"))
        if f.get("nouveau"):
            if not check_password_hash(ch["mot_de_passe"], f.get("actuel", "")):
                flash_err("Mot de passe actuel incorrect.")
                return redirect(url_for("chauffeur.parametres"))
            if len(f["nouveau"]) < 6 or f["nouveau"] != f.get("confirmation", ""):
                flash_err("Nouveau mot de passe : 6 caractères minimum, identique dans les deux champs.")
                return redirect(url_for("chauffeur.parametres"))
            execute("UPDATE chauffeurs SET mot_de_passe=%s WHERE id=%s",
                    (generate_password_hash(f["nouveau"]), ch["id"]))

        a_revalider = False
        fichier = request.files.get("photo")
        if fichier and fichier.filename:
            try:
                photo = enregistrer_photo(fichier, "chauffeur")
            except ValueError as e:
                flash_err(str(e))
                return redirect(url_for("chauffeur.parametres"))
            supprimer_photo(ch["photo"])
            execute("UPDATE chauffeurs SET photo=%s WHERE id=%s", (photo, ch["id"]))
            session["photo"] = photo
            a_revalider = True

        permis = f.get("numero_permis", "").strip()[:50]
        if permis and permis != (ch["numero_permis"] or ""):
            execute("UPDATE chauffeurs SET numero_permis=%s WHERE id=%s", (permis, ch["id"]))
            a_revalider = True

        if v:
            plaque = normaliser_plaque(f.get("plaque")) or v["plaque"]
            champs = (plaque, f.get("marque", "").strip() or v["marque"], f.get("modele", "").strip() or v["modele"],
                      f.get("couleur", "").strip() or v["couleur"])
            if champs != (v["plaque"], v["marque"], v["modele"], v["couleur"]):
                if query("SELECT id FROM vehicules WHERE plaque=%s AND id<>%s", (plaque, v["id"]), one=True):
                    flash_err("Cette plaque est déjà enregistrée par un autre véhicule.")
                    return redirect(url_for("chauffeur.parametres"))
                execute("UPDATE vehicules SET plaque=%s, marque=%s, modele=%s, couleur=%s WHERE id=%s",
                        champs + (v["id"],))
                a_revalider = True

        execute("UPDATE chauffeurs SET nom=%s, telephone=%s WHERE id=%s", (nom, tel, ch["id"]))
        session["nom"] = nom

        if a_revalider or ch["statut_verification"] == "refuse":
            execute("UPDATE chauffeurs SET statut_verification='en_attente', motif_refus=NULL WHERE id=%s", (ch["id"],))
            flash_ok("Modifications enregistrées. Votre dossier repart en vérification chez l'administration.")
        else:
            flash_ok("Vos paramètres ont été enregistrés.")
        return redirect(url_for("chauffeur.parametres"))
    entreprises = query("SELECT id, nom FROM entreprises ORDER BY nom")
    return render_template("chauffeur/parametres.html", ch=ch, v=v, entreprises=entreprises)
