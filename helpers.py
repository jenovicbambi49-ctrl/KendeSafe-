# =========================================================
#  KendeSafe - Fonctions utilitaires
#  (connexion, sécurité CSRF, QR signés, calcul de distance)
# =========================================================
import hashlib
import hmac
import math
import os
import secrets
from functools import wraps

from PIL import Image, ImageOps

from flask import session, redirect, url_for, request, abort, flash, jsonify

import config
from db import query


# ---------------------------------------------------------
#  Connexion : un décorateur par espace
# ---------------------------------------------------------
def _role_required(role, login_endpoint):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") != role:
                if request.path.startswith("/api/"):
                    return jsonify(ok=False, erreur="Non connecté"), 401
                extra = {"role": "chauffeur"} if role == "chauffeur" else {}
                return redirect(url_for(login_endpoint, suivant=request.path, **extra))
            return view(*args, **kwargs)
        return wrapped
    return decorator


client_required = _role_required("client", "client.connexion")
chauffeur_required = _role_required("chauffeur", "client.connexion")
admin_required = _role_required("admin", "admin.connexion")


def current_client():
    if session.get("role") != "client":
        return None
    return query("SELECT * FROM clients WHERE id=%s", (session["user_id"],), one=True)


# ---------------------------------------------------------
#  Protection CSRF (formulaires et appels JavaScript)
# ---------------------------------------------------------
def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


def check_csrf():
    if request.method != "POST":
        return
    token = request.form.get("csrf") or request.headers.get("X-CSRF")
    if not token or token != session.get("csrf"):
        abort(400, "Jeton de sécurité invalide. Rechargez la page.")


# ---------------------------------------------------------
#  QR codes signés (anti-fraude)
#  Contenu du QR :  APP_URL/v/<id>.<version>.<signature>
#  Un faux autocollant ne peut pas produire une signature valide.
# ---------------------------------------------------------
def _signature(vehicule_id, version):
    msg = f"vehicule:{vehicule_id}:{version}".encode()
    return hmac.new(config.SECRET_KEY.encode(), msg, hashlib.sha256).hexdigest()[:16]


def qr_token(vehicule):
    return f"{vehicule['id']}.{vehicule['qr_version']}.{_signature(vehicule['id'], vehicule['qr_version'])}"


def qr_url(vehicule):
    return f"{config.APP_URL}/v/{qr_token(vehicule)}"


def verifier_qr(texte):
    """Accepte l'URL complète ou le code seul. Renvoie le véhicule ou None."""
    if not texte:
        return None
    token = texte.strip().rstrip("/").split("/")[-1]
    parts = token.split(".")
    if len(parts) != 3 or not parts[0].isdigit() or not parts[1].isdigit():
        return None
    vid, version, sig = int(parts[0]), int(parts[1]), parts[2]
    if not hmac.compare_digest(sig, _signature(vid, version)):
        return None
    v = vehicule_complet("v.id=%s", (vid,))
    if not v or v["qr_version"] != version or not v["actif"]:
        return None
    return v


def vehicule_complet(where, args):
    """Véhicule + chauffeur + entreprise en une requête."""
    return query(f"""
        SELECT v.*, c.id AS chauffeur_id, c.nom AS chauffeur_nom, c.photo AS chauffeur_photo,
               c.telephone AS chauffeur_tel, c.statut_verification, c.note_moyenne, c.nb_courses,
               e.nom AS entreprise_nom
        FROM vehicules v
        LEFT JOIN chauffeurs c ON c.id = v.chauffeur_id
        LEFT JOIN entreprises e ON e.id = c.entreprise_id
        WHERE {where}""", args, one=True)


def normaliser_plaque(p):
    return " ".join((p or "").upper().split())


# ---------------------------------------------------------
#  Distance entre deux points GPS (formule de Haversine), en km
# ---------------------------------------------------------
def distance_km(lat1, lng1, lat2, lng2):
    r = 6371.0
    p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
    dp = p2 - p1
    dl = math.radians(float(lng2) - float(lng1))
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def longueur_trajet(positions):
    total = 0.0
    for a, b in zip(positions, positions[1:]):
        total += distance_km(a["latitude"], a["longitude"], b["latitude"], b["longitude"])
    return round(total, 2)


def coords(positions):
    """Liste de positions -> [[lat, lng], ...] pour la carte (JavaScript)."""
    return [[float(p["latitude"]), float(p["longitude"])] for p in positions]


def initiales(nom):
    parts = (nom or "?").split()
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


def flash_ok(msg):
    flash(msg, "ok")


def flash_err(msg):
    flash(msg, "erreur")


# ---------------------------------------------------------
#  Photos de profil (obligatoires pour clients et chauffeurs)
#  La photo est vérifiée, recadrée en carré 512 x 512 et enregistrée en JPEG.
# ---------------------------------------------------------
DOSSIER_PHOTOS = os.path.join(os.path.dirname(__file__), "static", "uploads")


def enregistrer_photo(fichier, prefixe):
    """Renvoie le nom du fichier enregistré, ou lève ValueError avec un message clair."""
    if not fichier or not fichier.filename:
        raise ValueError("La photo est obligatoire.")
    try:
        img = Image.open(fichier.stream)
        img = ImageOps.exif_transpose(img).convert("RGB")
    except Exception:
        raise ValueError("Ce fichier n'est pas une image valide (JPG, PNG ou WEBP).")
    if min(img.size) < 120:
        raise ValueError("La photo est trop petite : on doit bien voir le visage.")
    img = ImageOps.fit(img, (512, 512))
    nom = f"{prefixe}_{secrets.token_hex(8)}.jpg"
    os.makedirs(DOSSIER_PHOTOS, exist_ok=True)
    img.save(os.path.join(DOSSIER_PHOTOS, nom), "JPEG", quality=85)
    return nom


def supprimer_photo(nom):
    """Supprime l'ancienne photo quand on la remplace."""
    if nom:
        chemin = os.path.join(DOSSIER_PHOTOS, os.path.basename(nom))
        if os.path.isfile(chemin):
            os.remove(chemin)
