# =========================================================
#  KendeSafe - Espace ADMINISTRATEUR (back-office)
# =========================================================
import csv
import io
from datetime import datetime, timedelta

from flask import (Blueprint, render_template, request, redirect, url_for, session, send_file, abort, Response)
from werkzeug.security import check_password_hash, generate_password_hash

from db import query, execute
from helpers import (admin_required, qr_url, qr_token, vehicule_complet, normaliser_plaque, flash_ok, flash_err,
                     enregistrer_photo, supprimer_photo)
from routes_chauffeur import image_qr

bp = Blueprint("admin", __name__, url_prefix="/admin")

# ---------------------------------------------------------
#  Connexion
# ---------------------------------------------------------
@bp.route("/connexion", methods=["GET", "POST"])
def connexion():
    if request.method == "POST":
        a = query("SELECT * FROM admins WHERE email=%s", (request.form.get("email", "").strip().lower(),), one=True)
        if not a or not check_password_hash(a["mot_de_passe"], request.form.get("mot_de_passe", "")):
            flash_err("Email ou mot de passe incorrect.")
        else:
            session.clear()
            session.update(role="admin", user_id=a["id"], nom=a["nom"], photo=a.get("photo"))
            return redirect(url_for("admin.tableau"))
    return render_template("admin/connexion.html")


# ---------------------------------------------------------
#  Tableau de bord
# ---------------------------------------------------------
@bp.route("/")
@admin_required
def tableau():
    k = query("""SELECT
        (SELECT COUNT(*) FROM courses WHERE DATE(heure_depart) = CURDATE())               AS courses_jour,
        (SELECT COUNT(*) FROM courses WHERE statut IN ('en_cours','alerte'))               AS en_cours,
        (SELECT COUNT(*) FROM alertes WHERE statut_traitement = 'nouvelle')                AS alertes,
        (SELECT COUNT(*) FROM chauffeurs WHERE statut_verification = 'verifie')            AS chauffeurs,
        (SELECT COUNT(*) FROM chauffeurs WHERE statut_verification = 'en_attente')         AS a_verifier,
        (SELECT COUNT(*) FROM clients)                                                     AS clients,
        (SELECT COUNT(*) FROM courses)                                                     AS courses_total,
        (SELECT ROUND(AVG(note),1) FROM evaluations)                                       AS note,
        (SELECT COUNT(*) FROM objets_perdus WHERE statut IN ('declare','retrouve'))        AS objets""", one=True)

    # Courses par jour sur 14 jours (pour le graphique)
    rows = query("""SELECT DATE(heure_depart) AS j, COUNT(*) AS nb FROM courses
                    WHERE heure_depart >= CURDATE() - INTERVAL 13 DAY GROUP BY DATE(heure_depart)""")
    par_jour = {r["j"]: r["nb"] for r in rows}
    aujourd_hui = datetime.now().date()
    serie = [{"jour": (aujourd_hui - timedelta(days=13 - i)),
              "nb": par_jour.get(aujourd_hui - timedelta(days=13 - i), 0)} for i in range(14)]
    maxi = max([s["nb"] for s in serie] + [1])

    alertes = query("""SELECT a.*, cl.nom AS client_nom FROM alertes a LEFT JOIN clients cl ON cl.id = a.client_id
                       ORDER BY a.statut_traitement = 'nouvelle' DESC, a.id DESC LIMIT 6""")
    top = query("""SELECT nom, photo, note_moyenne, nb_courses FROM chauffeurs WHERE statut_verification='verifie'
                   ORDER BY note_moyenne DESC, nb_courses DESC LIMIT 5""")
    attente = query("""SELECT ch.id, ch.nom, ch.photo, ch.created_at, v.plaque, v.marque, v.modele FROM chauffeurs ch
                       LEFT JOIN vehicules v ON v.chauffeur_id = ch.id
                       WHERE ch.statut_verification='en_attente' GROUP BY ch.id ORDER BY ch.id LIMIT 5""")
    return render_template("admin/index.html", k=k, serie=serie, maxi=maxi, alertes=alertes, top=top, attente=attente)


# ---------------------------------------------------------
#  Alertes
# ---------------------------------------------------------
@bp.route("/alertes")
@admin_required
def alertes():
    statut = request.args.get("statut", "")
    sql = """SELECT a.*, cl.nom AS client_nom, cl.telephone AS client_tel, ch.nom AS chauffeur_nom,
                    v.plaque, ad.nom AS admin_nom
             FROM alertes a
             LEFT JOIN clients cl ON cl.id = a.client_id
             LEFT JOIN chauffeurs ch ON ch.id = a.chauffeur_id
             LEFT JOIN courses co ON co.id = a.course_id
             LEFT JOIN vehicules v ON v.id = co.vehicule_id
             LEFT JOIN admins ad ON ad.id = a.traitee_par"""
    args = ()
    if statut:
        sql += " WHERE a.statut_traitement = %s"
        args = (statut,)
    sql += " ORDER BY a.id DESC LIMIT 200"
    return render_template("admin/alertes.html", alertes=query(sql, args), statut=statut)


@bp.route("/alertes/<int:aid>/statut", methods=["POST"])
@admin_required
def alerte_statut(aid):
    s = request.form.get("statut")
    if s in ("nouvelle", "en_cours", "traitee"):
        execute("""UPDATE alertes SET statut_traitement=%s, traitee_par=%s,
                   traitee_at = IF(%s='traitee', NOW(), NULL) WHERE id=%s""", (s, session["user_id"], s, aid))
        if s == "traitee":
            execute("""UPDATE courses SET statut='en_cours' WHERE statut='alerte' AND id =
                       (SELECT course_id FROM alertes WHERE id=%s) AND heure_arrivee IS NULL""", (aid,))
        flash_ok("Alerte mise à jour.")
    return redirect(request.referrer or url_for("admin.alertes"))


# ---------------------------------------------------------
#  Courses
# ---------------------------------------------------------
SQL_COURSES = """SELECT co.*, cl.nom AS client_nom, cl.telephone AS client_tel, ch.nom AS chauffeur_nom, v.plaque, e.note
                 FROM courses co JOIN clients cl ON cl.id = co.client_id JOIN vehicules v ON v.id = co.vehicule_id
                 LEFT JOIN chauffeurs ch ON ch.id = co.chauffeur_id LEFT JOIN evaluations e ON e.course_id = co.id"""


def filtrer_courses():
    statut, q = request.args.get("statut", ""), request.args.get("q", "").strip()
    conditions, args = [], []
    if statut:
        conditions.append("co.statut = %s")
        args.append(statut)
    if q:
        conditions.append("(cl.nom LIKE %s OR ch.nom LIKE %s OR v.plaque LIKE %s OR co.depart_adresse LIKE %s OR co.destination_prevue LIKE %s)")
        args += [f"%{q}%"] * 5
    sql = SQL_COURSES + (" WHERE " + " AND ".join(conditions) if conditions else "") + " ORDER BY co.heure_depart DESC LIMIT 500"
    return query(sql, tuple(args)), statut, q


@bp.route("/courses")
@admin_required
def courses():
    liste, statut, q = filtrer_courses()
    return render_template("admin/courses.html", courses=liste, statut=statut, q=q)


@bp.route("/courses.csv")
@admin_required
def courses_csv():
    liste, _, _ = filtrer_courses()
    out = io.StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["ID", "Client", "Chauffeur", "Plaque", "Départ", "Heure départ", "Destination", "Heure arrivée", "Km", "Statut", "Note"])
    for c in liste:
        w.writerow([c["id"], c["client_nom"], c["chauffeur_nom"], c["plaque"], c["depart_adresse"], c["heure_depart"],
                    c["destination_prevue"], c["heure_arrivee"], c["distance_km"], c["statut"], c["note"]])
    return Response("﻿" + out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=courses_kendesafe.csv"})


@bp.route("/courses/<int:course_id>")
@admin_required
def course(course_id):
    c = query(SQL_COURSES + " WHERE co.id=%s", (course_id,), one=True)
    if not c:
        abort(404)
    v = vehicule_complet("v.id=%s", (c["vehicule_id"],))
    positions = query("SELECT latitude, longitude, horodatage FROM positions WHERE course_id=%s ORDER BY id", (course_id,))
    alertes = query("SELECT * FROM alertes WHERE course_id=%s ORDER BY id", (course_id,))
    ev = query("SELECT * FROM evaluations WHERE course_id=%s", (course_id,), one=True)
    return render_template("admin/course.html", c=c, v=v, positions=positions, alertes=alertes, ev=ev)


# ---------------------------------------------------------
#  Clients
# ---------------------------------------------------------
@bp.route("/clients")
@admin_required
def clients():
    q = request.args.get("q", "").strip()
    liste = query("""SELECT cl.*, (SELECT COUNT(*) FROM courses WHERE client_id = cl.id) AS nb_courses,
                            (SELECT COUNT(*) FROM contacts_confiance WHERE client_id = cl.id) AS nb_contacts
                     FROM clients cl WHERE cl.nom LIKE %s OR cl.telephone LIKE %s ORDER BY cl.id DESC""",
                  (f"%{q}%", f"%{q}%"))
    return render_template("admin/clients.html", clients=liste, q=q)


@bp.route("/clients/<int:cid>/statut", methods=["POST"])
@admin_required
def client_statut(cid):
    s = request.form.get("statut")
    if s in ("actif", "suspendu"):
        execute("UPDATE clients SET statut=%s WHERE id=%s", (s, cid))
        flash_ok("Statut du client mis à jour.")
    return redirect(request.referrer or url_for("admin.clients"))


# ---------------------------------------------------------
#  Chauffeurs
# ---------------------------------------------------------
@bp.route("/chauffeurs")
@admin_required
def chauffeurs():
    statut, q = request.args.get("statut", ""), request.args.get("q", "").strip()
    sql = """SELECT ch.*, e.nom AS entreprise_nom, v.plaque, v.marque, v.modele, v.couleur FROM chauffeurs ch
             LEFT JOIN entreprises e ON e.id = ch.entreprise_id
             LEFT JOIN vehicules v ON v.chauffeur_id = ch.id
             WHERE (ch.nom LIKE %s OR ch.telephone LIKE %s OR v.plaque LIKE %s)"""
    args = [f"%{q}%"] * 3
    if statut:
        sql += " AND ch.statut_verification = %s"
        args.append(statut)
    liste = query(sql + " GROUP BY ch.id ORDER BY ch.statut_verification = 'en_attente' DESC, ch.id DESC", tuple(args))
    return render_template("admin/chauffeurs.html", chauffeurs=liste, statut=statut, q=q)


@bp.route("/chauffeurs/nouveau", methods=["GET", "POST"])
@bp.route("/chauffeurs/<int:cid>", methods=["GET", "POST"])
@admin_required
def chauffeur_form(cid=None):
    ch = query("SELECT * FROM chauffeurs WHERE id=%s", (cid,), one=True) if cid else None
    if cid and not ch:
        abort(404)
    if request.method == "POST":
        f = request.form
        nom, tel = f.get("nom", "").strip(), f.get("telephone", "").replace(" ", "")
        ent = f.get("entreprise_id", type=int) or None
        doublon = query("SELECT id FROM chauffeurs WHERE telephone=%s AND id<>%s", (tel, cid or 0), one=True)
        if len(nom) < 2 or len(tel) < 9:
            flash_err("Nom et téléphone obligatoires.")
        elif doublon:
            flash_err("Ce numéro est déjà utilisé par un autre chauffeur.")
        else:
            photo = None
            fichier = request.files.get("photo")
            if (fichier and fichier.filename) or not ch:
                try:
                    photo = enregistrer_photo(fichier, "chauffeur")   # obligatoire à la création
                except ValueError as e:
                    flash_err(str(e))
                    return redirect(request.url)
            if ch:
                execute("""UPDATE chauffeurs SET nom=%s, telephone=%s, entreprise_id=%s, numero_permis=%s,
                           statut_verification=%s WHERE id=%s""",
                        (nom, tel, ent, f.get("numero_permis"), f.get("statut_verification", "en_attente"), cid))
                if f.get("mot_de_passe"):
                    execute("UPDATE chauffeurs SET mot_de_passe=%s WHERE id=%s", (generate_password_hash(f["mot_de_passe"]), cid))
            else:
                if len(f.get("mot_de_passe", "")) < 6:
                    flash_err("Mot de passe initial : 6 caractères minimum.")
                    return redirect(request.url)
                cid = execute("""INSERT INTO chauffeurs (nom, telephone, entreprise_id, numero_permis, statut_verification, mot_de_passe)
                                 VALUES (%s,%s,%s,%s,%s,%s)""",
                              (nom, tel, ent, f.get("numero_permis"), f.get("statut_verification", "en_attente"),
                               generate_password_hash(f["mot_de_passe"])))
            if photo:
                if ch:
                    supprimer_photo(ch["photo"])
                execute("UPDATE chauffeurs SET photo=%s WHERE id=%s", (photo, cid))
            flash_ok("Chauffeur enregistré.")
            return redirect(url_for("admin.chauffeur_form", cid=cid))
    entreprises = query("SELECT id, nom FROM entreprises ORDER BY nom")
    vehicules = query("SELECT * FROM vehicules WHERE chauffeur_id=%s", (cid,)) if cid else []
    courses = query(SQL_COURSES + " WHERE co.chauffeur_id=%s ORDER BY co.heure_depart DESC LIMIT 10", (cid,)) if cid else []
    return render_template("admin/chauffeur_form.html", ch=ch, entreprises=entreprises, vehicules=vehicules, courses=courses)


@bp.route("/chauffeurs/<int:cid>/statut", methods=["POST"])
@admin_required
def chauffeur_statut(cid):
    s = request.form.get("statut")
    if s == "refuse":
        motif = request.form.get("motif", "").strip()[:250]
        if len(motif) < 5:
            flash_err("Indiquez au chauffeur la raison du refus (ex. : photo floue, permis illisible).")
            return redirect(request.referrer or url_for("admin.chauffeurs"))
        execute("UPDATE chauffeurs SET statut_verification='refuse', motif_refus=%s WHERE id=%s", (motif, cid))
        flash_ok("Dossier refusé. Le chauffeur voit le motif et peut corriger ses informations.")
    elif s in ("en_attente", "verifie", "suspendu"):
        execute("UPDATE chauffeurs SET statut_verification=%s, motif_refus=NULL WHERE id=%s", (s, cid))
        flash_ok("Chauffeur validé : son QR code est maintenant actif." if s == "verifie" else "Statut du chauffeur mis à jour.")
    return redirect(request.referrer or url_for("admin.chauffeurs"))


# ---------------------------------------------------------
#  Véhicules + QR codes
# ---------------------------------------------------------
@bp.route("/vehicules")
@admin_required
def vehicules():
    q = request.args.get("q", "").strip()
    liste = query("""SELECT v.*, ch.nom AS chauffeur_nom, ch.statut_verification FROM vehicules v
                     LEFT JOIN chauffeurs ch ON ch.id = v.chauffeur_id
                     WHERE v.plaque LIKE %s OR v.marque LIKE %s OR ch.nom LIKE %s ORDER BY v.id DESC""",
                  (f"%{q}%",) * 3)
    return render_template("admin/vehicules.html", vehicules=liste, q=q)


@bp.route("/vehicules/nouveau", methods=["GET", "POST"])
@bp.route("/vehicules/<int:vid>", methods=["GET", "POST"])
@admin_required
def vehicule_form(vid=None):
    v = query("SELECT * FROM vehicules WHERE id=%s", (vid,), one=True) if vid else None
    if vid and not v:
        abort(404)
    if request.method == "POST":
        f = request.form
        plaque = normaliser_plaque(f.get("plaque"))
        champs = (f.get("chauffeur_id", type=int) or None, plaque, f.get("marque", "").strip(),
                  f.get("modele", "").strip(), f.get("couleur", "").strip(), 1 if f.get("actif") else 0)
        if not all(champs[1:5]):
            flash_err("Plaque, marque, modèle et couleur sont obligatoires.")
        elif query("SELECT id FROM vehicules WHERE plaque=%s AND id<>%s", (plaque, vid or 0), one=True):
            flash_err("Cette plaque existe déjà.")
        else:
            if v:
                execute("""UPDATE vehicules SET chauffeur_id=%s, plaque=%s, marque=%s, modele=%s, couleur=%s, actif=%s
                           WHERE id=%s""", champs + (vid,))
            else:
                vid = execute("""INSERT INTO vehicules (chauffeur_id, plaque, marque, modele, couleur, actif)
                                 VALUES (%s,%s,%s,%s,%s,%s)""", champs)
            flash_ok("Véhicule enregistré. Son QR code est prêt à imprimer.")
            return redirect(url_for("admin.vehicule_form", vid=vid))
    chauffeurs = query("SELECT id, nom, statut_verification FROM chauffeurs ORDER BY nom")
    return render_template("admin/vehicule_form.html", v=v, chauffeurs=chauffeurs)


@bp.route("/vehicules/<int:vid>/regenerer-qr", methods=["POST"])
@admin_required
def regenerer_qr(vid):
    """Révoque l'ancien QR (perdu, volé, copié) en changeant sa version."""
    execute("UPDATE vehicules SET qr_version = qr_version + 1 WHERE id=%s", (vid,))
    flash_ok("Nouveau QR généré. L'ancien autocollant ne fonctionne plus : imprimez le nouveau.")
    return redirect(url_for("admin.vehicule_form", vid=vid))


@bp.route("/vehicules/<int:vid>/qr.png")
@admin_required
def vehicule_qr_png(vid):
    v = query("SELECT * FROM vehicules WHERE id=%s", (vid,), one=True) or abort(404)
    return send_file(image_qr(qr_url(v), 14), mimetype="image/png",
                     download_name=f"QR_{v['plaque'].replace(' ', '_')}.png")


@bp.route("/vehicules/<int:vid>/imprimer")
@admin_required
def vehicule_imprimer(vid):
    v = vehicule_complet("v.id=%s", (vid,)) or abort(404)
    return render_template("admin/qr_imprimer.html", v=v, code=qr_token(v))


# ---------------------------------------------------------
#  Entreprises partenaires
# ---------------------------------------------------------
@bp.route("/entreprises", methods=["GET", "POST"])
@admin_required
def entreprises():
    if request.method == "POST":
        f = request.form
        eid = f.get("id", type=int)
        champs = (f.get("nom", "").strip(), f.get("telephone") or None, f.get("email") or None,
                  f.get("statut_partenariat", "en_attente"))
        if len(champs[0]) < 2:
            flash_err("Le nom de l'entreprise est obligatoire.")
        elif eid:
            execute("UPDATE entreprises SET nom=%s, telephone=%s, email=%s, statut_partenariat=%s WHERE id=%s", champs + (eid,))
            flash_ok("Entreprise modifiée.")
        else:
            execute("INSERT INTO entreprises (nom, telephone, email, statut_partenariat) VALUES (%s,%s,%s,%s)", champs)
            flash_ok("Entreprise ajoutée.")
        return redirect(url_for("admin.entreprises"))
    liste = query("""SELECT e.*, (SELECT COUNT(*) FROM chauffeurs WHERE entreprise_id = e.id) AS nb_chauffeurs,
                            (SELECT COUNT(*) FROM courses co JOIN chauffeurs ch ON ch.id = co.chauffeur_id
                             WHERE ch.entreprise_id = e.id) AS nb_courses
                     FROM entreprises e ORDER BY e.nom""")
    edition = query("SELECT * FROM entreprises WHERE id=%s", (request.args.get("modifier", type=int),), one=True)
    return render_template("admin/entreprises.html", entreprises=liste, edition=edition)


# ---------------------------------------------------------
#  Évaluations, objets perdus, administrateurs
# ---------------------------------------------------------
@bp.route("/evaluations")
@admin_required
def evaluations():
    seulement = request.args.get("signalements") == "1"
    liste = query("""SELECT e.*, co.heure_depart, cl.nom AS client_nom, ch.nom AS chauffeur_nom, v.plaque
                     FROM evaluations e JOIN courses co ON co.id = e.course_id
                     JOIN clients cl ON cl.id = co.client_id JOIN vehicules v ON v.id = co.vehicule_id
                     LEFT JOIN chauffeurs ch ON ch.id = co.chauffeur_id """ +
                  ("WHERE e.motif_signalement IS NOT NULL " if seulement else "") + "ORDER BY e.id DESC LIMIT 300")
    return render_template("admin/evaluations.html", evaluations=liste, seulement=seulement)


@bp.route("/objets", methods=["GET", "POST"])
@admin_required
def objets():
    if request.method == "POST":
        s = request.form.get("statut")
        if s in ("declare", "retrouve", "rendu", "clos"):
            execute("UPDATE objets_perdus SET statut=%s WHERE id=%s", (s, request.form.get("id", type=int)))
            flash_ok("Statut de l'objet mis à jour.")
        return redirect(url_for("admin.objets"))
    liste = query("""SELECT o.*, cl.nom AS client_nom, cl.telephone AS client_tel, ch.nom AS chauffeur_nom,
                            ch.telephone AS chauffeur_tel, v.plaque, co.heure_depart
                     FROM objets_perdus o JOIN courses co ON co.id = o.course_id
                     JOIN clients cl ON cl.id = o.client_id JOIN vehicules v ON v.id = co.vehicule_id
                     LEFT JOIN chauffeurs ch ON ch.id = co.chauffeur_id ORDER BY o.id DESC""")
    return render_template("admin/objets.html", objets=liste)


@bp.route("/admins", methods=["GET", "POST"])
@admin_required
def admins():
    if request.method == "POST":
        f = request.form
        email = f.get("email", "").strip().lower()
        if len(f.get("nom", "")) < 2 or "@" not in email or len(f.get("mot_de_passe", "")) < 8:
            flash_err("Nom, email valide et mot de passe de 8 caractères minimum.")
        elif query("SELECT id FROM admins WHERE email=%s", (email,), one=True):
            flash_err("Cet email est déjà administrateur.")
        else:
            execute("INSERT INTO admins (nom, email, mot_de_passe) VALUES (%s,%s,%s)",
                    (f["nom"].strip(), email, generate_password_hash(f["mot_de_passe"])))
            flash_ok("Administrateur ajouté.")
        return redirect(url_for("admin.admins"))
    return render_template("admin/admins.html", admins=query("SELECT id, nom, email, created_at FROM admins ORDER BY id"))


# ---------------------------------------------------------
#  Paramètres de l'administrateur connecté
# ---------------------------------------------------------
@bp.route("/parametres", methods=["GET", "POST"])
@admin_required
def parametres():
    a = query("SELECT * FROM admins WHERE id=%s", (session["user_id"],), one=True)
    if request.method == "POST":
        f = request.form
        nom, email = f.get("nom", "").strip(), f.get("email", "").strip().lower()
        if len(nom) < 2 or "@" not in email:
            flash_err("Nom et email valides obligatoires.")
            return redirect(url_for("admin.parametres"))
        if query("SELECT id FROM admins WHERE email=%s AND id<>%s", (email, a["id"]), one=True):
            flash_err("Cet email est déjà utilisé par un autre administrateur.")
            return redirect(url_for("admin.parametres"))
        if f.get("nouveau"):
            if not check_password_hash(a["mot_de_passe"], f.get("actuel", "")):
                flash_err("Mot de passe actuel incorrect.")
                return redirect(url_for("admin.parametres"))
            if len(f["nouveau"]) < 8 or f["nouveau"] != f.get("confirmation", ""):
                flash_err("Nouveau mot de passe : 8 caractères minimum, identique dans les deux champs.")
                return redirect(url_for("admin.parametres"))
            execute("UPDATE admins SET mot_de_passe=%s WHERE id=%s", (generate_password_hash(f["nouveau"]), a["id"]))
        fichier = request.files.get("photo")
        if fichier and fichier.filename:
            try:
                photo = enregistrer_photo(fichier, "admin")
            except ValueError as e:
                flash_err(str(e))
                return redirect(url_for("admin.parametres"))
            supprimer_photo(a.get("photo"))
            execute("UPDATE admins SET photo=%s WHERE id=%s", (photo, a["id"]))
            session["photo"] = photo
        execute("UPDATE admins SET nom=%s, email=%s WHERE id=%s", (nom, email, a["id"]))
        session["nom"] = nom
        flash_ok("Vos paramètres ont été enregistrés.")
        return redirect(url_for("admin.parametres"))
    return render_template("admin/parametres.html", a=a)
