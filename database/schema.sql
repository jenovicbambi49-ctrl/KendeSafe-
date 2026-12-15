-- =========================================================
--  KendeSafe - Base de données MySQL
--  Import possible dans phpMyAdmin (onglet Importer)
--  ou en ligne de commande :  mysql -u root -p < schema.sql
-- =========================================================

CREATE DATABASE IF NOT EXISTS kendesafe
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE kendesafe;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS objets_perdus, evaluations, alertes, positions, courses,
  vehicules, chauffeurs, entreprises, contacts_confiance, clients, admins;
SET FOREIGN_KEY_CHECKS = 1;

-- ---------- Administrateurs ----------
CREATE TABLE admins (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  nom           VARCHAR(100) NOT NULL,
  email         VARCHAR(150) NOT NULL UNIQUE,
  mot_de_passe  VARCHAR(255) NOT NULL,
  photo         VARCHAR(255) NULL,
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------- Clients (passagers) ----------
CREATE TABLE clients (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  nom           VARCHAR(100) NOT NULL,
  telephone     VARCHAR(20)  NOT NULL UNIQUE,
  mot_de_passe  VARCHAR(255) NOT NULL,
  photo         VARCHAR(255) NULL,
  statut        ENUM('actif','suspendu') DEFAULT 'actif',
  created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------- Contacts de confiance (3 max par client) ----------
CREATE TABLE contacts_confiance (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  client_id  INT NOT NULL,
  nom        VARCHAR(100) NOT NULL,
  telephone  VARCHAR(20)  NOT NULL,
  FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------- Entreprises de transport partenaires ----------
CREATE TABLE entreprises (
  id                  INT AUTO_INCREMENT PRIMARY KEY,
  nom                 VARCHAR(120) NOT NULL,
  telephone           VARCHAR(20)  NULL,
  email               VARCHAR(150) NULL,
  statut_partenariat  ENUM('actif','en_attente','suspendu') DEFAULT 'en_attente',
  created_at          DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------- Chauffeurs ----------
CREATE TABLE chauffeurs (
  id                   INT AUTO_INCREMENT PRIMARY KEY,
  entreprise_id        INT NULL,
  nom                  VARCHAR(100) NOT NULL,
  telephone            VARCHAR(20)  NOT NULL UNIQUE,
  mot_de_passe         VARCHAR(255) NOT NULL,
  photo                VARCHAR(255) NULL,
  numero_permis        VARCHAR(50)  NULL,
  statut_verification  ENUM('en_attente','verifie','refuse','suspendu') DEFAULT 'en_attente',
  motif_refus          VARCHAR(255) NULL,      -- rempli quand l'admin refuse le dossier
  note_moyenne         DECIMAL(2,1) DEFAULT 0.0,
  nb_courses           INT DEFAULT 0,
  created_at           DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (entreprise_id) REFERENCES entreprises(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ---------- Véhicules (1 QR code signé par véhicule) ----------
CREATE TABLE vehicules (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  chauffeur_id INT NULL,
  plaque       VARCHAR(20) NOT NULL UNIQUE,
  marque       VARCHAR(60) NOT NULL,
  modele       VARCHAR(60) NOT NULL,
  couleur      VARCHAR(40) NOT NULL,
  qr_version   INT DEFAULT 1,          -- +1 pour révoquer l'ancien QR
  actif        TINYINT(1) DEFAULT 1,
  created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (chauffeur_id) REFERENCES chauffeurs(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- ---------- Courses (double scan départ / arrivée) ----------
CREATE TABLE courses (
  id                  INT AUTO_INCREMENT PRIMARY KEY,
  client_id           INT NOT NULL,
  chauffeur_id        INT NULL,
  vehicule_id         INT NOT NULL,
  code_confirmation   CHAR(4) NOT NULL,
  token_suivi         CHAR(32) NOT NULL UNIQUE,   -- lien partagé aux proches
  heure_depart        DATETIME NOT NULL,
  depart_lat          DECIMAL(10,7) NULL,
  depart_lng          DECIMAL(10,7) NULL,
  depart_adresse      VARCHAR(255) NULL,
  destination_prevue  VARCHAR(255) NULL,
  dest_lat            DECIMAL(10,7) NULL,
  dest_lng            DECIMAL(10,7) NULL,
  heure_arrivee       DATETIME NULL,
  arrivee_lat         DECIMAL(10,7) NULL,
  arrivee_lng         DECIMAL(10,7) NULL,
  distance_km         DECIMAL(6,2) NULL,
  statut              ENUM('en_cours','arrivee','mi_chemin','alerte','annulee') DEFAULT 'en_cours',
  created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (client_id)    REFERENCES clients(id)    ON DELETE CASCADE,
  FOREIGN KEY (chauffeur_id) REFERENCES chauffeurs(id) ON DELETE SET NULL,
  FOREIGN KEY (vehicule_id)  REFERENCES vehicules(id)  ON DELETE CASCADE,
  INDEX idx_statut (statut)
) ENGINE=InnoDB;

-- ---------- Positions GPS pendant la course ----------
CREATE TABLE positions (
  id          BIGINT AUTO_INCREMENT PRIMARY KEY,
  course_id   INT NOT NULL,
  latitude    DECIMAL(10,7) NOT NULL,
  longitude   DECIMAL(10,7) NOT NULL,
  horodatage  DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  INDEX idx_course (course_id)
) ENGINE=InnoDB;

-- ---------- Alertes (SOS, déviation, arrêt, incident chauffeur...) ----------
CREATE TABLE alertes (
  id                 INT AUTO_INCREMENT PRIMARY KEY,
  course_id          INT NULL,
  client_id          INT NULL,
  chauffeur_id       INT NULL,
  type               ENUM('sos','deviation','arret','incident_chauffeur','vehicule_non_reconnu') NOT NULL,
  latitude           DECIMAL(10,7) NULL,
  longitude          DECIMAL(10,7) NULL,
  message            VARCHAR(500) NULL,
  statut_traitement  ENUM('nouvelle','en_cours','traitee') DEFAULT 'nouvelle',
  traitee_par        INT NULL,
  traitee_at         DATETIME NULL,
  created_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (course_id)    REFERENCES courses(id)    ON DELETE SET NULL,
  FOREIGN KEY (client_id)    REFERENCES clients(id)    ON DELETE SET NULL,
  FOREIGN KEY (chauffeur_id) REFERENCES chauffeurs(id) ON DELETE SET NULL,
  FOREIGN KEY (traitee_par)  REFERENCES admins(id)     ON DELETE SET NULL,
  INDEX idx_statut_alerte (statut_traitement)
) ENGINE=InnoDB;

-- ---------- Évaluations (1 par course) ----------
CREATE TABLE evaluations (
  id                 INT AUTO_INCREMENT PRIMARY KEY,
  course_id          INT NOT NULL UNIQUE,
  note               TINYINT NOT NULL,
  tags               VARCHAR(255) NULL,
  commentaire        VARCHAR(500) NULL,
  motif_signalement  VARCHAR(255) NULL,
  created_at         DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ---------- Objets perdus ----------
CREATE TABLE objets_perdus (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  course_id    INT NOT NULL,
  client_id    INT NOT NULL,
  description  VARCHAR(500) NOT NULL,
  statut       ENUM('declare','retrouve','rendu','clos') DEFAULT 'declare',
  created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
  FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
) ENGINE=InnoDB;
