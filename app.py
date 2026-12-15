# =========================================================
#  KendeSafe - Application principale
#  Lancer :  python app.py   puis ouvrir http://localhost:5000
# =========================================================
import os
from datetime import datetime

from flask import Flask, render_template, redirect, url_for, session, send_from_directory, abort, request

import config
from db import close_db, query, migrer
from helpers import csrf_token, check_csrf, verifier_qr, initiales, vehicule_complet, coords

from routes_client import bp as client_bp
from routes_chauffeur import bp as chauffeur_bp
from routes_admin import bp as admin_bp
from routes_api import bp as api_bp

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024   # photos : 4 Mo max
app.teardown_appcontext(close_db)

# Met à jour la base si elle vient d'une ancienne version (sans perte de données)
try:
    migrer()
except Exception as e:
    print("[KendeSafe] Migration impossible :", e)
app.before_request(check_csrf)
app.jinja_env.globals.update(initiales=initiales, coords=coords)  # utilisables aussi dans macros.html

app.register_blueprint(client_bp)
app.register_blueprint(chauffeur_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(api_bp)


# ---------------------------------------------------------
#  Variables et filtres disponibles dans tous les templates
# ---------------------------------------------------------
# ---------------------------------------------------------
#  Feuilles de style : une par espace, rangées avec les pages
#  (client/index.css, chauffeur/index.css, admin/index.css...)
#  Ce sont les MÊMES fichiers que ceux utilisés par Live Server.
# ---------------------------------------------------------
DOSSIER_PROJET = os.path.dirname(os.path.abspath(__file__))
ESPACES = {"accueil": "", "client": "client", "chauffeur": "chauffeur", "admin": "admin",
           "connexion": "connexion", "inscription": "inscription", "suivi": "suivi"}


@app.route("/css/<espace>/index.css")
def css_espace(espace):
    if espace not in ESPACES:
        abort(404)
    return send_from_directory(os.path.join(DOSSIER_PROJET, ESPACES[espace]), "index.css", max_age=0)


def espace_courant():
    """Retrouve l'espace de la page affichée, pour charger le bon index.css."""
    page = request.endpoint or ""
    if page.startswith("admin."):
        return "admin"
    if page.startswith("chauffeur."):
        return "chauffeur"
    if page in ("client.connexion", "client.inscription"):
        return page.split(".")[1]
    if page.startswith("client."):
        return "client"
    if page == "suivi_public":
        return "suivi"
    return "accueil"


@app.context_processor
def inject_globals():
    alertes_nouvelles = chauffeurs_attente = 0
    if session.get("role") == "admin":
        alertes_nouvelles = query("SELECT COUNT(*) AS n FROM alertes WHERE statut_traitement='nouvelle'", one=True)["n"]
        chauffeurs_attente = query("SELECT COUNT(*) AS n FROM chauffeurs WHERE statut_verification='en_attente'", one=True)["n"]
    return {"alertes_nouvelles": alertes_nouvelles, "chauffeurs_attente": chauffeurs_attente,
            "photo_utilisateur": session.get("photo"), "csrf_token": csrf_token, "config": config, "initiales": initiales, "coords": coords,
            "role": session.get("role"), "nom_utilisateur": session.get("nom"), "espace_css": espace_courant()}


MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


@app.template_filter("heure")
def f_heure(d):
    return d.strftime("%H:%M") if d else "—"


@app.template_filter("date")
def f_date(d):
    if not d:
        return "—"
    aujourd_hui = datetime.now().date()
    if d.date() == aujourd_hui:
        return "Aujourd'hui"
    if (aujourd_hui - d.date()).days == 1:
        return "Hier"
    return f"{d.day} {MOIS[d.month - 1]}"


@app.template_filter("dateheure")
def f_dateheure(d):
    return f"{f_date(d)} · {f_heure(d)}" if d else "—"


@app.template_filter("duree")
def f_duree(course):
    if not course.get("heure_arrivee"):
        return "—"
    minutes = int((course["heure_arrivee"] - course["heure_depart"]).total_seconds() // 60)
    return f"{minutes} min"


STATUTS = {
    "en_cours": ("En cours", "info"), "arrivee": ("Arrivé", "ok"), "mi_chemin": ("Mi-chemin", "warn"),
    "alerte": ("Alerte", "danger"), "annulee": ("Annulée", "muted"),
    "nouvelle": ("Nouvelle", "danger"), "traitee": ("Traitée", "ok"),
    "verifie": ("Vérifié", "ok"), "en_attente": ("En attente", "warn"), "suspendu": ("Suspendu", "danger"),
    "refuse": ("Refusé", "danger"),
    "actif": ("Actif", "ok"), "declare": ("Déclaré", "warn"), "retrouve": ("Retrouvé", "info"),
    "rendu": ("Rendu", "ok"), "clos": ("Clos", "muted"),
}
TYPES_ALERTE = {"sos": "SOS", "deviation": "Déviation de trajet", "arret": "Arrêt prolongé",
                "incident_chauffeur": "Incident signalé par le chauffeur",
                "vehicule_non_reconnu": "Véhicule non reconnu"}


@app.template_filter("statut")
def f_statut(s):
    label, ton = STATUTS.get(s, (s, "muted"))
    return f'<span class="badge badge-{ton}">{label}</span>'


@app.template_filter("type_alerte")
def f_type_alerte(t):
    return TYPES_ALERTE.get(t, t)


# ---------------------------------------------------------
#  Pages publiques
# ---------------------------------------------------------
@app.route("/")
def accueil():
    if session.get("role") == "client":
        return redirect(url_for("client.tableau"))
    if session.get("role") == "chauffeur":
        return redirect(url_for("chauffeur.tableau"))
    return render_template("public/index.html")


@app.route("/v/<token>")
def lien_qr(token):
    """Le QR contient cette URL : un scan avec l'appareil photo ouvre l'appli."""
    v = verifier_qr(token)
    if not v:
        return render_template("public/qr_invalide.html"), 404
    if session.get("role") != "client":
        return redirect(url_for("client.connexion", suivant=url_for("client.confirmer", t=token)))
    return redirect(url_for("client.confirmer", t=token))


@app.route("/suivi/<token>")
def suivi_public(token):
    """Page envoyée aux contacts de confiance : suivi en direct sans compte."""
    course = query("""SELECT co.*, cl.nom AS client_nom FROM courses co
                      JOIN clients cl ON cl.id = co.client_id WHERE co.token_suivi=%s""", (token,), one=True)
    if not course:
        abort(404)
    v = vehicule_complet("v.id=%s", (course["vehicule_id"],))
    return render_template("public/suivi.html", course=course, v=v)


@app.route("/sw.js")
def service_worker():
    return send_from_directory("static", "sw.js", mimetype="application/javascript")


@app.errorhandler(404)
def page_404(e):
    return render_template("public/erreur.html", code=404, message="Cette page n'existe pas."), 404


@app.errorhandler(400)
def page_400(e):
    return render_template("public/erreur.html", code=400, message=e.description), 400


if __name__ == "__main__":
    import os
    # host="0.0.0.0" : accessible depuis un téléphone sur le même Wi-Fi.
    # Sur téléphone, la caméra et le GPS exigent HTTPS :
    #   Windows :  set KS_HTTPS=1   puis   python app.py
    https = os.environ.get("KS_HTTPS") == "1"
    app.run(host="0.0.0.0", port=5000, debug=True, ssl_context="adhoc" if https else None)
