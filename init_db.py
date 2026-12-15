# =========================================================
#  KendeSafe - Création de la base + données de démonstration
#  Lancer une seule fois :   python init_db.py
#  ATTENTION : supprime et recrée toutes les tables.
# =========================================================
import random
import secrets
from datetime import datetime, timedelta

import os

import pymysql
from PIL import Image, ImageDraw, ImageFont
from werkzeug.security import generate_password_hash

import config

UPLOADS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "uploads")
COULEURS = [(15, 123, 108), (77, 120, 200), (190, 90, 40), (120, 80, 170), (40, 140, 90), (170, 60, 90)]


def photo_demo(nom, numero):
    """Photo de démonstration (initiales) pour que les comptes de démo soient complets."""
    os.makedirs(UPLOADS, exist_ok=True)
    img = Image.new("RGB", (512, 512), COULEURS[numero % len(COULEURS)])
    d = ImageDraw.Draw(img)
    initiales = "".join(m[0] for m in nom.split()[:2]).upper()
    try:
        police = ImageFont.load_default(size=200)
    except TypeError:
        police = ImageFont.load_default()
    d.text((256, 256), initiales, fill="white", font=police, anchor="mm")
    fichier = f"demo_{numero}.jpg"
    img.save(os.path.join(UPLOADS, fichier), "JPEG", quality=85)
    return fichier


def run_schema(cur):
    with open("database/schema.sql", encoding="utf-8") as f:
        lines = [l for l in f if not l.strip().startswith("--")]
    for stmt in "".join(lines).split(";"):
        if stmt.strip():
            cur.execute(stmt)


def main():
    conn = pymysql.connect(host=config.DB_HOST, port=config.DB_PORT,
                           user=config.DB_USER, password=config.DB_PASSWORD,
                           charset="utf8mb4", autocommit=True)
    cur = conn.cursor()
    run_schema(cur)
    cur.execute("USE " + config.DB_NAME)
    h = generate_password_hash

    # --- Administrateur ---
    cur.execute("INSERT INTO admins (nom, email, mot_de_passe, photo) VALUES (%s,%s,%s,%s)",
                ("Administrateur", "admin@kendesafe.cd", h("admin123"), photo_demo("Administrateur", 0)))

    # --- Entreprises partenaires (noms fictifs) ---
    entreprises = [("Kin Express Taxi", "0820000001", "contact@kinexpress.cd", "actif"),
                   ("Mobilité Plus", "0820000002", "info@mobiliteplus.cd", "actif"),
                   ("Taxis Indépendants", None, None, "actif"),
                   ("Rapide Transport", "0820000004", None, "en_attente")]
    for e in entreprises:
        cur.execute("INSERT INTO entreprises (nom, telephone, email, statut_partenariat) VALUES (%s,%s,%s,%s)", e)

    # --- Chauffeurs + véhicules ---
    chauffeurs = [
        (1, "Jean-Paul Mukendi", "0990000001", "KN-2231-B", "verifie", ("1234 AB 01", "Toyota", "Ist", "Bleue")),
        (1, "Merveille Kabongo", "0990000002", "KN-4410-B", "verifie", ("5678 CD 01", "Toyota", "Vitz", "Blanche")),
        (2, "Patient Lumbu", "0990000003", "KN-7765-B", "verifie", ("9012 EF 01", "Nissan", "Note", "Grise")),
        (3, "Christian Ngoy", "0990000004", "KN-1209-B", "verifie", ("3456 GH 01", "Toyota", "Corolla", "Jaune")),
        (2, "Daniel Mbuyi", "0990000005", "KN-9981-B", "en_attente", ("7890 IJ 01", "Honda", "Fit", "Rouge")),
        (None, "Rachel Kapinga", "0990000006", "KN-3345-B", "en_attente", ("2468 KL 01", "Toyota", "Raum", "Grise")),
    ]
    for i, (ent, nom, tel, permis, statut, v) in enumerate(chauffeurs):
        cur.execute("""INSERT INTO chauffeurs (entreprise_id, nom, telephone, mot_de_passe, photo, numero_permis, statut_verification)
                       VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                    (ent, nom, tel, h("chauffeur123"), photo_demo(nom, 10 + i), permis, statut))
        cid = cur.lastrowid
        cur.execute("INSERT INTO vehicules (chauffeur_id, plaque, marque, modele, couleur) VALUES (%s,%s,%s,%s,%s)",
                    (cid,) + v)

    # --- Clients ---
    clients = [("Patrick Kalala", "0810000001"), ("Grâce Mwamba", "0810000002"), ("Joël Tshibangu", "0810000003")]
    for i, (nom, tel) in enumerate(clients):
        cur.execute("INSERT INTO clients (nom, telephone, mot_de_passe, photo) VALUES (%s,%s,%s,%s)",
                    (nom, tel, h("client123"), photo_demo(nom, 20 + i)))
    cur.execute("INSERT INTO contacts_confiance (client_id, nom, telephone) VALUES (1,'Maman','0850000001'),(1,'Grâce','0810000002')")

    # --- Courses terminées (trajets autour de Kinshasa) ---
    # Lieux réels de Kinshasa (coordonnées vérifiées : Wikipédia, latitude.to)
    trajets = [
        ("Gombe, Gare Centrale", (-4.3001, 15.3185), "Lemba, UNIKIN", (-4.4183, 15.3058)),
        ("Kalamu, Rond-point Victoire", (-4.3475, 15.3200), "Lingwala, Stade des Martyrs", (-4.3303, 15.3104)),
        ("Limete, 17e rue", (-4.3733, 15.3490), "Gombe, Gare Centrale", (-4.3001, 15.3185)),
        ("N'djili, Aéroport", (-4.3858, 15.4446), "Kalamu, Rond-point Victoire", (-4.3475, 15.3200)),
    ]
    now = datetime.now()
    for i in range(14):
        client_id = random.choice([1, 1, 2, 3])
        veh = random.randint(1, 4)
        dep_nom, dep, dest_nom, dest = random.choice(trajets)
        start = now - timedelta(days=random.randint(0, 12), hours=random.randint(0, 10), minutes=random.randint(0, 59))
        duree = random.randint(14, 40)
        statut = "arrivee" if i % 6 else "mi_chemin"
        cur.execute("""INSERT INTO courses (client_id, chauffeur_id, vehicule_id, code_confirmation, token_suivi,
                       heure_depart, depart_lat, depart_lng, depart_adresse, destination_prevue, dest_lat, dest_lng,
                       heure_arrivee, arrivee_lat, arrivee_lng, distance_km, statut)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (client_id, veh, veh, f"{random.randint(0, 9999):04d}", secrets.token_hex(16),
                     start, dep[0], dep[1], dep_nom, dest_nom, dest[0], dest[1],
                     start + timedelta(minutes=duree), dest[0], dest[1], round(random.uniform(3, 12), 2), statut))
        course_id = cur.lastrowid
        for k in range(12):
            t = k / 11
            cur.execute("INSERT INTO positions (course_id, latitude, longitude, horodatage) VALUES (%s,%s,%s,%s)",
                        (course_id, dep[0] + (dest[0] - dep[0]) * t + random.uniform(-0.002, 0.002),
                         dep[1] + (dest[1] - dep[1]) * t + random.uniform(-0.002, 0.002),
                         start + timedelta(minutes=duree * t)))
        if i % 3:
            cur.execute("INSERT INTO evaluations (course_id, note, tags) VALUES (%s,%s,%s)",
                        (course_id, random.choice([4, 5, 5, 3]), "Conduite prudente,Ponctuel"))

    cur.execute("UPDATE chauffeurs c SET nb_courses = (SELECT COUNT(*) FROM courses WHERE chauffeur_id = c.id)")
    cur.execute("""UPDATE chauffeurs c SET note_moyenne = COALESCE((SELECT ROUND(AVG(e.note),1) FROM evaluations e
                   JOIN courses co ON co.id = e.course_id WHERE co.chauffeur_id = c.id), 0)""")

    # --- Une alerte déjà traitée et un objet perdu, pour la démo ---
    cur.execute("""INSERT INTO alertes (course_id, client_id, chauffeur_id, type, latitude, longitude, message, statut_traitement, traitee_par, traitee_at)
                   VALUES (2, (SELECT client_id FROM courses WHERE id=2), (SELECT chauffeur_id FROM courses WHERE id=2),
                   'arret', -4.34, 15.30, 'Arrêt prolongé de 6 minutes', 'traitee', 1, NOW())""")
    cur.execute("""UPDATE chauffeurs SET statut_verification='refuse',
                   motif_refus='Photo floue : le visage doit être bien visible' WHERE nom='Rachel Kapinga'""")
    cur.execute("INSERT INTO objets_perdus (course_id, client_id, description) VALUES (1, (SELECT client_id FROM courses WHERE id=1), 'Sac noir avec un ordinateur portable')")

    conn.close()
    print("Base 'kendesafe' créée avec les données de démonstration.")
    print("  Admin     : admin@kendesafe.cd / admin123")
    print("  Client    : 0810000001 / client123")
    print("  Chauffeur : 0990000001 / chauffeur123")


if __name__ == "__main__":
    main()
