# =========================================================
#  KendeSafe - Accès à la base MySQL (PyMySQL)
# =========================================================
import pymysql
from flask import g
import config


def get_db():
    """Une connexion par requête, fermée automatiquement à la fin."""
    if "db" not in g:
        g.db = pymysql.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            user=config.DB_USER,
            password=config.DB_PASSWORD,
            database=config.DB_NAME,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
        )
    return g.db


def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, args=None, one=False):
    """SELECT : renvoie une liste de dictionnaires (ou un seul avec one=True)."""
    with get_db().cursor() as cur:
        cur.execute(sql, args or ())
        rows = cur.fetchall()
    return (rows[0] if rows else None) if one else rows


def execute(sql, args=None):
    """INSERT / UPDATE / DELETE : renvoie l'id inséré."""
    with get_db().cursor() as cur:
        cur.execute(sql, args or ())
        return cur.lastrowid


def migrer():
    """Met à jour automatiquement une base créée avec une ancienne version
    (ajoute les nouvelles colonnes sans toucher aux données)."""
    conn = pymysql.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER,
                           password=config.DB_PASSWORD, database=config.DB_NAME,
                           charset="utf8mb4", autocommit=True)
    try:
        with conn.cursor() as cur:
            def colonne_existe(table, colonne):
                cur.execute("""SELECT COUNT(*) FROM information_schema.COLUMNS
                               WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME=%s""",
                            (config.DB_NAME, table, colonne))
                return cur.fetchone()[0] > 0

            if not colonne_existe("admins", "photo"):
                cur.execute("ALTER TABLE admins ADD COLUMN photo VARCHAR(255) NULL AFTER mot_de_passe")
            if not colonne_existe("chauffeurs", "motif_refus"):
                cur.execute("ALTER TABLE chauffeurs ADD COLUMN motif_refus VARCHAR(255) NULL AFTER statut_verification")
            cur.execute("""ALTER TABLE chauffeurs MODIFY statut_verification
                           ENUM('en_attente','verifie','refuse','suspendu') DEFAULT 'en_attente'""")
    finally:
        conn.close()
