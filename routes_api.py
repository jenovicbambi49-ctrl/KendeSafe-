# =========================================================
#  KendeSafe - API JSON (appelée par le JavaScript)
# =========================================================
from flask import Blueprint, request, jsonify, session, abort

from db import query, execute
from helpers import client_required, admin_required

bp = Blueprint("api", __name__, url_prefix="/api")

TYPES_CLIENT = ("sos", "deviation", "arret")


def course_client_active(course_id):
    c = query("SELECT * FROM courses WHERE id=%s AND client_id=%s", (course_id, session["user_id"]), one=True)
    if not c:
        abort(404)
    return c


def coord(v):
    try:
        f = float(v)
        return f if -180 <= f <= 180 else None
    except (TypeError, ValueError):
        return None


@bp.route("/course/<int:course_id>/position", methods=["POST"])
@client_required
def position(course_id):
    """Reçoit une ou plusieurs positions (file d'attente hors ligne)."""
    c = course_client_active(course_id)
    if c["statut"] not in ("en_cours", "alerte"):
        return jsonify(ok=False, fini=True)
    data = request.get_json(silent=True) or {}
    points = data.get("points") or [data]
    n = 0
    for p in points[:200]:
        lat, lng = coord(p.get("lat")), coord(p.get("lng"))
        if lat is not None and lng is not None:
            execute("INSERT INTO positions (course_id, latitude, longitude) VALUES (%s,%s,%s)", (course_id, lat, lng))
            n += 1
    return jsonify(ok=True, enregistrees=n)


@bp.route("/course/<int:course_id>/alerte", methods=["POST"])
@client_required
def alerte(course_id):
    c = course_client_active(course_id)
    data = request.get_json(silent=True) or {}
    type_ = data.get("type")
    if type_ not in TYPES_CLIENT:
        return jsonify(ok=False, erreur="Type d'alerte inconnu"), 400
    aid = execute("""INSERT INTO alertes (course_id, client_id, chauffeur_id, type, latitude, longitude, message)
                     VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                  (course_id, c["client_id"], c["chauffeur_id"], type_, coord(data.get("lat")),
                   coord(data.get("lng")), (data.get("message") or "")[:500] or None))
    execute("UPDATE courses SET statut='alerte' WHERE id=%s AND statut='en_cours'", (course_id,))
    contacts = query("SELECT nom, telephone FROM contacts_confiance WHERE client_id=%s", (c["client_id"],))
    # Ici on brancherait une passerelle SMS (ex. Africa's Talking) pour prévenir les contacts.
    return jsonify(ok=True, alerte_id=aid, contacts_prevenus=[x["nom"] for x in contacts])


@bp.route("/suivi/<token>")
def suivi(token):
    """Données publiques du lien de suivi partagé aux proches."""
    c = query("SELECT id, statut, heure_depart, heure_arrivee, dest_lat, dest_lng FROM courses WHERE token_suivi=%s",
              (token,), one=True)
    if not c:
        abort(404)
    pos = query("SELECT latitude, longitude, horodatage FROM positions WHERE course_id=%s ORDER BY id", (c["id"],))
    alertes = query("SELECT type, created_at FROM alertes WHERE course_id=%s ORDER BY id DESC", (c["id"],))
    return jsonify(
        statut=c["statut"],
        positions=[[float(p["latitude"]), float(p["longitude"])] for p in pos],
        derniere_maj=pos[-1]["horodatage"].strftime("%H:%M:%S") if pos else None,
        arrivee=c["heure_arrivee"].strftime("%H:%M") if c["heure_arrivee"] else None,
        alertes=[{"type": a["type"], "heure": a["created_at"].strftime("%H:%M")} for a in alertes],
    )


@bp.route("/admin/live")
@admin_required
def admin_live():
    """Pour le tableau de bord admin : courses en cours + alertes nouvelles."""
    courses = query("""
        SELECT co.id, co.statut, co.heure_depart, cl.nom AS client, v.plaque, ch.nom AS chauffeur,
               (SELECT latitude  FROM positions p WHERE p.course_id = co.id ORDER BY p.id DESC LIMIT 1) AS lat,
               (SELECT longitude FROM positions p WHERE p.course_id = co.id ORDER BY p.id DESC LIMIT 1) AS lng
        FROM courses co JOIN clients cl ON cl.id = co.client_id JOIN vehicules v ON v.id = co.vehicule_id
        LEFT JOIN chauffeurs ch ON ch.id = co.chauffeur_id
        WHERE co.statut IN ('en_cours','alerte')""")
    alertes = query("""SELECT a.id, a.type, a.created_at, a.latitude, a.longitude, cl.nom AS client
                       FROM alertes a LEFT JOIN clients cl ON cl.id = a.client_id
                       WHERE a.statut_traitement = 'nouvelle' ORDER BY a.id DESC LIMIT 20""")
    return jsonify(
        courses=[{**c, "heure_depart": c["heure_depart"].strftime("%H:%M"),
                  "lat": float(c["lat"]) if c["lat"] is not None else None,
                  "lng": float(c["lng"]) if c["lng"] is not None else None} for c in courses],
        alertes=[{**a, "created_at": a["created_at"].strftime("%H:%M"),
                  "latitude": float(a["latitude"]) if a["latitude"] is not None else None,
                  "longitude": float(a["longitude"]) if a["longitude"] is not None else None} for a in alertes],
    )
