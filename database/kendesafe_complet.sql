-- =========================================================
--  KendeSafe : base complete (11 tables + donnees de demonstration)
--  phpMyAdmin > onglet Importer > Choisir un fichier > Importer
--  Admin : admin@kendesafe.cd / admin123
--  Client : 0810000001 / client123   Chauffeur : 0990000001 / chauffeur123
-- =========================================================

/*M!999999\- enable the sandbox mode */ 

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `kendesafe` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci */;

USE `kendesafe`;
DROP TABLE IF EXISTS `admins`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `admins` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nom` varchar(100) NOT NULL,
  `email` varchar(150) NOT NULL,
  `mot_de_passe` varchar(255) NOT NULL,
  `photo` varchar(255) DEFAULT NULL,
  `created_at` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `email` (`email`)
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `admins` WRITE;
/*!40000 ALTER TABLE `admins` DISABLE KEYS */;
INSERT INTO `admins` VALUES
(1,'Administrateur','admin@kendesafe.cd','scrypt:32768:8:1$Fwq01LGEclYJ9JnU$dc6336e6fdc627a8145bee29376e637de4bf6ba8bf963d5e299ca43cd57f61ddf6167197130aae422d6667b8eae14f75a0b912efed1f07ce2763d57f6849e3b2','demo_0.jpg','2026-12-04 01:56:24');
/*!40000 ALTER TABLE `admins` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `alertes`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `alertes` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `course_id` int(11) DEFAULT NULL,
  `client_id` int(11) DEFAULT NULL,
  `chauffeur_id` int(11) DEFAULT NULL,
  `type` enum('sos','deviation','arret','incident_chauffeur','vehicule_non_reconnu') NOT NULL,
  `latitude` decimal(10,7) DEFAULT NULL,
  `longitude` decimal(10,7) DEFAULT NULL,
  `message` varchar(500) DEFAULT NULL,
  `statut_traitement` enum('nouvelle','en_cours','traitee') DEFAULT 'nouvelle',
  `traitee_par` int(11) DEFAULT NULL,
  `traitee_at` datetime DEFAULT NULL,
  `created_at` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `course_id` (`course_id`),
  KEY `client_id` (`client_id`),
  KEY `chauffeur_id` (`chauffeur_id`),
  KEY `traitee_par` (`traitee_par`),
  KEY `idx_statut_alerte` (`statut_traitement`),
  CONSTRAINT `alertes_ibfk_1` FOREIGN KEY (`course_id`) REFERENCES `courses` (`id`) ON DELETE SET NULL,
  CONSTRAINT `alertes_ibfk_2` FOREIGN KEY (`client_id`) REFERENCES `clients` (`id`) ON DELETE SET NULL,
  CONSTRAINT `alertes_ibfk_3` FOREIGN KEY (`chauffeur_id`) REFERENCES `chauffeurs` (`id`) ON DELETE SET NULL,
  CONSTRAINT `alertes_ibfk_4` FOREIGN KEY (`traitee_par`) REFERENCES `admins` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `alertes` WRITE;
/*!40000 ALTER TABLE `alertes` DISABLE KEYS */;
INSERT INTO `alertes` VALUES
(1,2,1,1,'arret',-4.3400000,15.3000000,'Arrêt prolongé de 6 minutes','traitee',1,'2026-12-04 01:56:25','2026-12-04 01:56:25');
/*!40000 ALTER TABLE `alertes` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `chauffeurs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `chauffeurs` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `entreprise_id` int(11) DEFAULT NULL,
  `nom` varchar(100) NOT NULL,
  `telephone` varchar(20) NOT NULL,
  `mot_de_passe` varchar(255) NOT NULL,
  `photo` varchar(255) DEFAULT NULL,
  `numero_permis` varchar(50) DEFAULT NULL,
  `statut_verification` enum('en_attente','verifie','refuse','suspendu') DEFAULT 'en_attente',
  `motif_refus` varchar(255) DEFAULT NULL,
  `note_moyenne` decimal(2,1) DEFAULT 0.0,
  `nb_courses` int(11) DEFAULT 0,
  `created_at` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `telephone` (`telephone`),
  KEY `entreprise_id` (`entreprise_id`),
  CONSTRAINT `chauffeurs_ibfk_1` FOREIGN KEY (`entreprise_id`) REFERENCES `entreprises` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `chauffeurs` WRITE;
/*!40000 ALTER TABLE `chauffeurs` DISABLE KEYS */;
INSERT INTO `chauffeurs` VALUES
(1,1,'Jean-Paul Mukendi','0990000001','scrypt:32768:8:1$C0sufnLm5fJVHCQr$89defc57612e845621df369415f28f399ed7ffeb33e5b3bc882a24bb86e82f5946257d34634106cec8fa4a4fccb778d35b6c3abc88e80cecac1a376754eecb57','demo_10.jpg','KN-2231-B','verifie',NULL,4.5,5,'2026-12-04 01:56:24'),
(2,1,'Merveille Kabongo','0990000002','scrypt:32768:8:1$tFhB6F7CeQEiaeE5$74ca12154d8cd20298a23cd5c0be81dfe26c154e4c72765a3fc348e983873be7f78fd4905283ba524cec81e302255fb2e7ae3eb95216110e3e0e582b82da0df7','demo_11.jpg','KN-4410-B','verifie',NULL,4.0,4,'2026-12-04 01:56:24'),
(3,2,'Patient Lumbu','0990000003','scrypt:32768:8:1$U5aqMffT1iQ1qjcT$6843b3b7155ca9d62d1904ba90acd76c06334c813b58b91c6aa115a745d2845478d21c326af135f1d5f836e6abe5543c70dcff1fac9ff03b66236f865f1f1cc6','demo_12.jpg','KN-7765-B','verifie',NULL,0.0,1,'2026-12-04 01:56:24'),
(4,3,'Christian Ngoy','0990000004','scrypt:32768:8:1$DMMrgx36Y6HxfpXA$33f00b8a1cec19a12bada2e6dd3b244b4396523635641f7fc29eda7133f0ca153c6da93e42688b6ff0ced81b031bd29679b5de9fc051245074b444e7b6b5ba3c','demo_13.jpg','KN-1209-B','verifie',NULL,3.7,4,'2026-12-04 01:56:24'),
(5,2,'Daniel Mbuyi','0990000005','scrypt:32768:8:1$FSRzl2UtFo3XBPaa$121fbd4c44d13ddf6ea6154fd43e729ef59db29361f709f12fbb4236d167af67dbef6f1e24581f0c469633a1baa0cae4bd3775614d0b78e8afd60f2f983ffb0f','demo_14.jpg','KN-9981-B','en_attente',NULL,0.0,0,'2026-12-04 01:56:25'),
(6,NULL,'Rachel Kapinga','0990000006','scrypt:32768:8:1$h15ZK2TJNrRbpcGG$5ae489adf5e806afc5258b30a6e6865d37ffd66b345c2d446f0c776f53bfa00938b4c71a747b8001618dfe4ce80245a41898b58eb72c75252cb84ede185d487f','demo_15.jpg','KN-3345-B','refuse','Photo floue : le visage doit être bien visible',0.0,0,'2026-12-04 01:56:25');
/*!40000 ALTER TABLE `chauffeurs` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `clients`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `clients` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nom` varchar(100) NOT NULL,
  `telephone` varchar(20) NOT NULL,
  `mot_de_passe` varchar(255) NOT NULL,
  `photo` varchar(255) DEFAULT NULL,
  `statut` enum('actif','suspendu') DEFAULT 'actif',
  `created_at` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `telephone` (`telephone`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `clients` WRITE;
/*!40000 ALTER TABLE `clients` DISABLE KEYS */;
INSERT INTO `clients` VALUES
(1,'Patrick Kalala','0810000001','scrypt:32768:8:1$nouAc7f2ASWEkqUE$f0a39895bbfeb5b9b4b01f800dbc75424360261ba1dac7a0fcb5d2b9327a5ae19283a664d874dd140bf1d9016e203b261c4d976ce505a22f88333049a0e8837c','demo_20.jpg','actif','2026-12-04 01:56:25'),
(2,'Grâce Mwamba','0810000002','scrypt:32768:8:1$iTidPNGkhvidLjjx$2b87e0a834df34608a048ac6abde844989d30fc6b842be947759645a485575d90baaab01b27c3b92ded50d8b7103d7687c6716cb3f0bccbe2f4652ff1178d48f','demo_21.jpg','actif','2026-12-04 01:56:25'),
(3,'Joël Tshibangu','0810000003','scrypt:32768:8:1$5vnAUw0fm37J5E1p$c48b6dad3188a62d3156e0126e496f87d11241be83c9126e18db14c1d38c14049d52d08c339a9f3b20e6f99b8c2bc28347a2be4ca61ed735690b347a95c217f0','demo_22.jpg','actif','2026-12-04 01:56:25');
/*!40000 ALTER TABLE `clients` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `contacts_confiance`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `contacts_confiance` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `client_id` int(11) NOT NULL,
  `nom` varchar(100) NOT NULL,
  `telephone` varchar(20) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `client_id` (`client_id`),
  CONSTRAINT `contacts_confiance_ibfk_1` FOREIGN KEY (`client_id`) REFERENCES `clients` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `contacts_confiance` WRITE;
/*!40000 ALTER TABLE `contacts_confiance` DISABLE KEYS */;
INSERT INTO `contacts_confiance` VALUES
(1,1,'Maman','0850000001'),
(2,1,'Grâce','0810000002');
/*!40000 ALTER TABLE `contacts_confiance` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `courses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `courses` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `client_id` int(11) NOT NULL,
  `chauffeur_id` int(11) DEFAULT NULL,
  `vehicule_id` int(11) NOT NULL,
  `code_confirmation` char(4) NOT NULL,
  `token_suivi` char(32) NOT NULL,
  `heure_depart` datetime NOT NULL,
  `depart_lat` decimal(10,7) DEFAULT NULL,
  `depart_lng` decimal(10,7) DEFAULT NULL,
  `depart_adresse` varchar(255) DEFAULT NULL,
  `destination_prevue` varchar(255) DEFAULT NULL,
  `dest_lat` decimal(10,7) DEFAULT NULL,
  `dest_lng` decimal(10,7) DEFAULT NULL,
  `heure_arrivee` datetime DEFAULT NULL,
  `arrivee_lat` decimal(10,7) DEFAULT NULL,
  `arrivee_lng` decimal(10,7) DEFAULT NULL,
  `distance_km` decimal(6,2) DEFAULT NULL,
  `statut` enum('en_cours','arrivee','mi_chemin','alerte','annulee') DEFAULT 'en_cours',
  `created_at` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `token_suivi` (`token_suivi`),
  KEY `client_id` (`client_id`),
  KEY `chauffeur_id` (`chauffeur_id`),
  KEY `vehicule_id` (`vehicule_id`),
  KEY `idx_statut` (`statut`),
  CONSTRAINT `courses_ibfk_1` FOREIGN KEY (`client_id`) REFERENCES `clients` (`id`) ON DELETE CASCADE,
  CONSTRAINT `courses_ibfk_2` FOREIGN KEY (`chauffeur_id`) REFERENCES `chauffeurs` (`id`) ON DELETE SET NULL,
  CONSTRAINT `courses_ibfk_3` FOREIGN KEY (`vehicule_id`) REFERENCES `vehicules` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `courses` WRITE;
/*!40000 ALTER TABLE `courses` DISABLE KEYS */;
INSERT INTO `courses` VALUES
(1,2,3,3,'2176','f6c4c353c268605bccb9a2f06811cc3a','2026-11-27 00:14:25',-4.3858000,15.4446000,'N\'djili, Aéroport','Kalamu, Rond-point Victoire',-4.3475000,15.3200000,'2026-11-27 00:43:25',-4.3475000,15.3200000,3.73,'mi_chemin','2026-12-04 01:56:25'),
(2,1,1,1,'0786','fbb582a446d91d229f58e6355cf348a0','2026-12-01 18:23:25',-4.3733000,15.3490000,'Limete, 17e rue','Gombe, Gare Centrale',-4.3001000,15.3185000,'2026-12-01 19:03:25',-4.3001000,15.3185000,3.48,'arrivee','2026-12-04 01:56:25'),
(3,3,1,1,'7843','883abd2f57ac1215d8f82142d7652fd3','2026-11-30 20:49:25',-4.3858000,15.4446000,'N\'djili, Aéroport','Kalamu, Rond-point Victoire',-4.3475000,15.3200000,'2026-11-30 21:05:25',-4.3475000,15.3200000,4.72,'arrivee','2026-12-04 01:56:25'),
(4,1,4,4,'3552','639146af13d323ac474a8e6d7fe416ee','2026-12-02 01:05:25',-4.3001000,15.3185000,'Gombe, Gare Centrale','Lemba, UNIKIN',-4.4183000,15.3058000,'2026-12-02 01:28:25',-4.4183000,15.3058000,11.52,'arrivee','2026-12-04 01:56:25'),
(5,3,1,1,'3583','9be0e24ca6e56d7e8af4b688fc89a4cd','2026-11-27 18:54:25',-4.3475000,15.3200000,'Kalamu, Rond-point Victoire','Lingwala, Stade des Martyrs',-4.3303000,15.3104000,'2026-11-27 19:25:25',-4.3303000,15.3104000,8.21,'arrivee','2026-12-04 01:56:25'),
(6,3,4,4,'0532','cb8ccf3fa13d3d87d26b279380011d6d','2026-11-30 19:38:25',-4.3858000,15.4446000,'N\'djili, Aéroport','Kalamu, Rond-point Victoire',-4.3475000,15.3200000,'2026-11-30 20:02:25',-4.3475000,15.3200000,6.00,'arrivee','2026-12-04 01:56:25'),
(7,3,2,2,'6262','c83bc99518b939ca43cb99346a9cd16d','2026-11-21 20:15:25',-4.3001000,15.3185000,'Gombe, Gare Centrale','Lemba, UNIKIN',-4.4183000,15.3058000,'2026-11-21 20:45:25',-4.4183000,15.3058000,10.68,'mi_chemin','2026-12-04 01:56:25'),
(8,1,1,1,'4272','3652c25e5ce7f15904692623421fe37e','2026-11-27 01:41:25',-4.3475000,15.3200000,'Kalamu, Rond-point Victoire','Lingwala, Stade des Martyrs',-4.3303000,15.3104000,'2026-11-27 01:58:25',-4.3303000,15.3104000,6.75,'arrivee','2026-12-04 01:56:25'),
(9,1,2,2,'4293','d0f330b7a89157248d65dd5c8d5d79d1','2026-11-21 18:23:25',-4.3733000,15.3490000,'Limete, 17e rue','Gombe, Gare Centrale',-4.3001000,15.3185000,'2026-11-21 19:02:25',-4.3001000,15.3185000,7.04,'arrivee','2026-12-04 01:56:25'),
(10,1,2,2,'6284','685ea986483333a3fbe38bf989bebb9c','2026-11-30 01:10:25',-4.3858000,15.4446000,'N\'djili, Aéroport','Kalamu, Rond-point Victoire',-4.3475000,15.3200000,'2026-11-30 01:36:25',-4.3475000,15.3200000,4.13,'arrivee','2026-12-04 01:56:25'),
(11,1,4,4,'3571','f8e92b26da94324f2a8a55bb2f90587f','2026-11-26 19:39:25',-4.3733000,15.3490000,'Limete, 17e rue','Gombe, Gare Centrale',-4.3001000,15.3185000,'2026-11-26 20:19:25',-4.3001000,15.3185000,11.26,'arrivee','2026-12-04 01:56:25'),
(12,3,4,4,'4912','4eb61bd90cc32d5a9f55e5c5d06e3e0d','2026-12-01 23:09:25',-4.3858000,15.4446000,'N\'djili, Aéroport','Kalamu, Rond-point Victoire',-4.3475000,15.3200000,'2026-12-01 23:26:25',-4.3475000,15.3200000,8.06,'arrivee','2026-12-04 01:56:25'),
(13,1,1,1,'8963','0d4912a43b9987bbcf47609af9ea1db1','2026-11-27 19:00:25',-4.3733000,15.3490000,'Limete, 17e rue','Gombe, Gare Centrale',-4.3001000,15.3185000,'2026-11-27 19:25:25',-4.3001000,15.3185000,4.01,'mi_chemin','2026-12-04 01:56:25'),
(14,1,2,2,'2854','21ebd2967f3f82cbfae7c66951ad1206','2026-11-28 20:13:25',-4.3733000,15.3490000,'Limete, 17e rue','Gombe, Gare Centrale',-4.3001000,15.3185000,'2026-11-28 20:37:25',-4.3001000,15.3185000,9.53,'arrivee','2026-12-04 01:56:25');
/*!40000 ALTER TABLE `courses` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `entreprises`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `entreprises` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nom` varchar(120) NOT NULL,
  `telephone` varchar(20) DEFAULT NULL,
  `email` varchar(150) DEFAULT NULL,
  `statut_partenariat` enum('actif','en_attente','suspendu') DEFAULT 'en_attente',
  `created_at` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `entreprises` WRITE;
/*!40000 ALTER TABLE `entreprises` DISABLE KEYS */;
INSERT INTO `entreprises` VALUES
(1,'Kin Express Taxi','0820000001','contact@kinexpress.cd','actif','2026-12-04 01:56:24'),
(2,'Mobilité Plus','0820000002','info@mobiliteplus.cd','actif','2026-12-04 01:56:24'),
(3,'Taxis Indépendants',NULL,NULL,'actif','2026-12-04 01:56:24'),
(4,'Rapide Transport','0820000004',NULL,'en_attente','2026-12-04 01:56:24');
/*!40000 ALTER TABLE `entreprises` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `evaluations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `evaluations` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `course_id` int(11) NOT NULL,
  `note` tinyint(4) NOT NULL,
  `tags` varchar(255) DEFAULT NULL,
  `commentaire` varchar(500) DEFAULT NULL,
  `motif_signalement` varchar(255) DEFAULT NULL,
  `created_at` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `course_id` (`course_id`),
  CONSTRAINT `evaluations_ibfk_1` FOREIGN KEY (`course_id`) REFERENCES `courses` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=10 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `evaluations` WRITE;
/*!40000 ALTER TABLE `evaluations` DISABLE KEYS */;
INSERT INTO `evaluations` VALUES
(1,2,5,'Conduite prudente,Ponctuel',NULL,NULL,'2026-12-04 01:56:25'),
(2,3,4,'Conduite prudente,Ponctuel',NULL,NULL,'2026-12-04 01:56:25'),
(3,5,5,'Conduite prudente,Ponctuel',NULL,NULL,'2026-12-04 01:56:25'),
(4,6,3,'Conduite prudente,Ponctuel',NULL,NULL,'2026-12-04 01:56:25'),
(5,8,4,'Conduite prudente,Ponctuel',NULL,NULL,'2026-12-04 01:56:25'),
(6,9,4,'Conduite prudente,Ponctuel',NULL,NULL,'2026-12-04 01:56:25'),
(7,11,4,'Conduite prudente,Ponctuel',NULL,NULL,'2026-12-04 01:56:25'),
(8,12,4,'Conduite prudente,Ponctuel',NULL,NULL,'2026-12-04 01:56:25'),
(9,14,4,'Conduite prudente,Ponctuel',NULL,NULL,'2026-12-04 01:56:25');
/*!40000 ALTER TABLE `evaluations` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `objets_perdus`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `objets_perdus` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `course_id` int(11) NOT NULL,
  `client_id` int(11) NOT NULL,
  `description` varchar(500) NOT NULL,
  `statut` enum('declare','retrouve','rendu','clos') DEFAULT 'declare',
  `created_at` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `course_id` (`course_id`),
  KEY `client_id` (`client_id`),
  CONSTRAINT `objets_perdus_ibfk_1` FOREIGN KEY (`course_id`) REFERENCES `courses` (`id`) ON DELETE CASCADE,
  CONSTRAINT `objets_perdus_ibfk_2` FOREIGN KEY (`client_id`) REFERENCES `clients` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `objets_perdus` WRITE;
/*!40000 ALTER TABLE `objets_perdus` DISABLE KEYS */;
INSERT INTO `objets_perdus` VALUES
(1,1,2,'Sac noir avec un ordinateur portable','declare','2026-12-04 01:56:25');
/*!40000 ALTER TABLE `objets_perdus` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `positions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `positions` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `course_id` int(11) NOT NULL,
  `latitude` decimal(10,7) NOT NULL,
  `longitude` decimal(10,7) NOT NULL,
  `horodatage` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  KEY `idx_course` (`course_id`),
  CONSTRAINT `positions_ibfk_1` FOREIGN KEY (`course_id`) REFERENCES `courses` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=169 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `positions` WRITE;
/*!40000 ALTER TABLE `positions` DISABLE KEYS */;
INSERT INTO `positions` VALUES
(1,1,-4.3865897,15.4434537,'2026-11-27 00:14:25'),
(2,1,-4.3809988,15.4341878,'2026-11-27 00:17:03'),
(3,1,-4.3787999,15.4216058,'2026-11-27 00:19:41'),
(4,1,-4.3737422,15.4100982,'2026-11-27 00:22:20'),
(5,1,-4.3706507,15.3985622,'2026-11-27 00:24:58'),
(6,1,-4.3700402,15.3868827,'2026-11-27 00:27:36'),
(7,1,-4.3629635,15.3775141,'2026-11-27 00:30:14'),
(8,1,-4.3616591,15.3648624,'2026-11-27 00:32:52'),
(9,1,-4.3595105,15.3549758,'2026-11-27 00:35:30'),
(10,1,-4.3545487,15.3414146,'2026-11-27 00:38:09'),
(11,1,-4.3518456,15.3311999,'2026-11-27 00:40:47'),
(12,1,-4.3481420,15.3180043,'2026-11-27 00:43:25'),
(13,2,-4.3721955,15.3496696,'2026-12-01 18:23:25'),
(14,2,-4.3675419,15.3462853,'2026-12-01 18:27:03'),
(15,2,-4.3613196,15.3430471,'2026-12-01 18:30:41'),
(16,2,-4.3547970,15.3417515,'2026-12-01 18:34:20'),
(17,2,-4.3485234,15.3393227,'2026-12-01 18:37:58'),
(18,2,-4.3389628,15.3347998,'2026-12-01 18:41:36'),
(19,2,-4.3341352,15.3328402,'2026-12-01 18:45:14'),
(20,2,-4.3278662,15.3307975,'2026-12-01 18:48:52'),
(21,2,-4.3194202,15.3263381,'2026-12-01 18:52:30'),
(22,2,-4.3130855,15.3242167,'2026-12-01 18:56:09'),
(23,2,-4.3085584,15.3201504,'2026-12-01 18:59:47'),
(24,2,-4.3018847,15.3179656,'2026-12-01 19:03:25'),
(25,3,-4.3859579,15.4437113,'2026-11-30 20:49:25'),
(26,3,-4.3834016,15.4324654,'2026-11-30 20:50:52'),
(27,3,-4.3807559,15.4202932,'2026-11-30 20:52:20'),
(28,3,-4.3763253,15.4111262,'2026-11-30 20:53:47'),
(29,3,-4.3735047,15.3999717,'2026-11-30 20:55:14'),
(30,3,-4.3703759,15.3895718,'2026-11-30 20:56:41'),
(31,3,-4.3648778,15.3752615,'2026-11-30 20:58:09'),
(32,3,-4.3598378,15.3658225,'2026-11-30 20:59:36'),
(33,3,-4.3576908,15.3524801,'2026-11-30 21:01:03'),
(34,3,-4.3530501,15.3425025,'2026-11-30 21:02:30'),
(35,3,-4.3516157,15.3297178,'2026-11-30 21:03:58'),
(36,3,-4.3493895,15.3195416,'2026-11-30 21:05:25'),
(37,4,-4.2996349,15.3177348,'2026-12-02 01:05:25'),
(38,4,-4.3113541,15.3187641,'2026-12-02 01:07:30'),
(39,4,-4.3208054,15.3167048,'2026-12-02 01:09:36'),
(40,4,-4.3326535,15.3149737,'2026-12-02 01:11:41'),
(41,4,-4.3438225,15.3152047,'2026-12-02 01:13:47'),
(42,4,-4.3521910,15.3116853,'2026-12-02 01:15:52'),
(43,4,-4.3637931,15.3120072,'2026-12-02 01:17:58'),
(44,4,-4.3735862,15.3113017,'2026-12-02 01:20:03'),
(45,4,-4.3853572,15.3086126,'2026-12-02 01:22:09'),
(46,4,-4.3987377,15.3079683,'2026-12-02 01:24:14'),
(47,4,-4.4063399,15.3088909,'2026-12-02 01:26:20'),
(48,4,-4.4192432,15.3057007,'2026-12-02 01:28:25'),
(49,5,-4.3466750,15.3204640,'2026-11-27 18:54:25'),
(50,5,-4.3460978,15.3185802,'2026-11-27 18:57:14'),
(51,5,-4.3451045,15.3167301,'2026-11-27 19:00:03'),
(52,5,-4.3419397,15.3192326,'2026-11-27 19:02:52'),
(53,5,-4.3423905,15.3148085,'2026-11-27 19:05:41'),
(54,5,-4.3394073,15.3173635,'2026-11-27 19:08:30'),
(55,5,-4.3364032,15.3164009,'2026-11-27 19:11:20'),
(56,5,-4.3371135,15.3136644,'2026-11-27 19:14:09'),
(57,5,-4.3340262,15.3148590,'2026-11-27 19:16:58'),
(58,5,-4.3350427,15.3132599,'2026-11-27 19:19:47'),
(59,5,-4.3301749,15.3097790,'2026-11-27 19:22:36'),
(60,5,-4.3319665,15.3123801,'2026-11-27 19:25:25'),
(61,6,-4.3841720,15.4435188,'2026-11-30 19:38:25'),
(62,6,-4.3826710,15.4351941,'2026-11-30 19:40:36'),
(63,6,-4.3781010,15.4230288,'2026-11-30 19:42:47'),
(64,6,-4.3741896,15.4105426,'2026-11-30 19:44:58'),
(65,6,-4.3737518,15.3975975,'2026-11-30 19:47:09'),
(66,6,-4.3675950,15.3866379,'2026-11-30 19:49:20'),
(67,6,-4.3648574,15.3746989,'2026-11-30 19:51:30'),
(68,6,-4.3627981,15.3665639,'2026-11-30 19:53:41'),
(69,6,-4.3590099,15.3551521,'2026-11-30 19:55:52'),
(70,6,-4.3534046,15.3414541,'2026-11-30 19:58:03'),
(71,6,-4.3501556,15.3330569,'2026-11-30 20:00:14'),
(72,6,-4.3479750,15.3201670,'2026-11-30 20:02:25'),
(73,7,-4.3016535,15.3176741,'2026-11-21 20:15:25'),
(74,7,-4.3094092,15.3182019,'2026-11-21 20:18:09'),
(75,7,-4.3210711,15.3151561,'2026-11-21 20:20:52'),
(76,7,-4.3331886,15.3143880,'2026-11-21 20:23:36'),
(77,7,-4.3420542,15.3151107,'2026-11-21 20:26:20'),
(78,7,-4.3541120,15.3139131,'2026-11-21 20:29:03'),
(79,7,-4.3644534,15.3132208,'2026-11-21 20:31:47'),
(80,7,-4.3770555,15.3114352,'2026-11-21 20:34:30'),
(81,7,-4.3877572,15.3075814,'2026-11-21 20:37:14'),
(82,7,-4.3950668,15.3061352,'2026-11-21 20:39:58'),
(83,7,-4.4061012,15.3067036,'2026-11-21 20:42:41'),
(84,7,-4.4184096,15.3067300,'2026-11-21 20:45:25'),
(85,8,-4.3474641,15.3202162,'2026-11-27 01:41:25'),
(86,8,-4.3458195,15.3183433,'2026-11-27 01:42:58'),
(87,8,-4.3447230,15.3185886,'2026-11-27 01:44:30'),
(88,8,-4.3409862,15.3177020,'2026-11-27 01:46:03'),
(89,8,-4.3406334,15.3148230,'2026-11-27 01:47:36'),
(90,8,-4.3399898,15.3154574,'2026-11-27 01:49:09'),
(91,8,-4.3394268,15.3137817,'2026-11-27 01:50:41'),
(92,8,-4.3348689,15.3141388,'2026-11-27 01:52:14'),
(93,8,-4.3333345,15.3129437,'2026-11-27 01:53:47'),
(94,8,-4.3335441,15.3110178,'2026-11-27 01:55:20'),
(95,8,-4.3306316,15.3106774,'2026-11-27 01:56:52'),
(96,8,-4.3305952,15.3097494,'2026-11-27 01:58:25'),
(97,9,-4.3715166,15.3484764,'2026-11-21 18:23:25'),
(98,9,-4.3676909,15.3479473,'2026-11-21 18:26:58'),
(99,9,-4.3601738,15.3429875,'2026-11-21 18:30:30'),
(100,9,-4.3517475,15.3404813,'2026-11-21 18:34:03'),
(101,9,-4.3473667,15.3360158,'2026-11-21 18:37:36'),
(102,9,-4.3405680,15.3333303,'2026-11-21 18:41:09'),
(103,9,-4.3324210,15.3307243,'2026-11-21 18:44:41'),
(104,9,-4.3254330,15.3280029,'2026-11-21 18:48:14'),
(105,9,-4.3197776,15.3287502,'2026-11-21 18:51:47'),
(106,9,-4.3136855,15.3221292,'2026-11-21 18:55:20'),
(107,9,-4.3082370,15.3212753,'2026-11-21 18:58:52'),
(108,9,-4.2986204,15.3172264,'2026-11-21 19:02:25'),
(109,10,-4.3865185,15.4460174,'2026-11-30 01:10:25'),
(110,10,-4.3826835,15.4327233,'2026-11-30 01:12:47'),
(111,10,-4.3784264,15.4205563,'2026-11-30 01:15:09'),
(112,10,-4.3765354,15.4108546,'2026-11-30 01:17:30'),
(113,10,-4.3719023,15.3994835,'2026-11-30 01:19:52'),
(114,10,-4.3679039,15.3888128,'2026-11-30 01:22:14'),
(115,10,-4.3667943,15.3759362,'2026-11-30 01:24:36'),
(116,10,-4.3623513,15.3640361,'2026-11-30 01:26:58'),
(117,10,-4.3588047,15.3528202,'2026-11-30 01:29:20'),
(118,10,-4.3526398,15.3426785,'2026-11-30 01:31:41'),
(119,10,-4.3528989,15.3295814,'2026-11-30 01:34:03'),
(120,10,-4.3482118,15.3216295,'2026-11-30 01:36:25'),
(121,11,-4.3746980,15.3495814,'2026-11-26 19:39:25'),
(122,11,-4.3667706,15.3455705,'2026-11-26 19:43:03'),
(123,11,-4.3609617,15.3448808,'2026-11-26 19:46:41'),
(124,11,-4.3538527,15.3426488,'2026-11-26 19:50:20'),
(125,11,-4.3458758,15.3365404,'2026-11-26 19:53:58'),
(126,11,-4.3398354,15.3363878,'2026-11-26 19:57:36'),
(127,11,-4.3323676,15.3331289,'2026-11-26 20:01:14'),
(128,11,-4.3255848,15.3300124,'2026-11-26 20:04:52'),
(129,11,-4.3182711,15.3286025,'2026-11-26 20:08:30'),
(130,11,-4.3129453,15.3231962,'2026-11-26 20:12:09'),
(131,11,-4.3066748,15.3227718,'2026-11-26 20:15:47'),
(132,11,-4.2986600,15.3178750,'2026-11-26 20:19:25'),
(133,12,-4.3862963,15.4459607,'2026-12-01 23:09:25'),
(134,12,-4.3818198,15.4316362,'2026-12-01 23:10:58'),
(135,12,-4.3788706,15.4205352,'2026-12-01 23:12:30'),
(136,12,-4.3737192,15.4098556,'2026-12-01 23:14:03'),
(137,12,-4.3708610,15.3991076,'2026-12-01 23:15:36'),
(138,12,-4.3701849,15.3866434,'2026-12-01 23:17:09'),
(139,12,-4.3647847,15.3775534,'2026-12-01 23:18:41'),
(140,12,-4.3596966,15.3652422,'2026-12-01 23:20:14'),
(141,12,-4.3561007,15.3529263,'2026-12-01 23:21:47'),
(142,12,-4.3557006,15.3425521,'2026-12-01 23:23:20'),
(143,12,-4.3499794,15.3308672,'2026-12-01 23:24:52'),
(144,12,-4.3461490,15.3185316,'2026-12-01 23:26:25'),
(145,13,-4.3715478,15.3486129,'2026-11-27 19:00:25'),
(146,13,-4.3677050,15.3471596,'2026-11-27 19:02:41'),
(147,13,-4.3586957,15.3448059,'2026-11-27 19:04:58'),
(148,13,-4.3552240,15.3392833,'2026-11-27 19:07:14'),
(149,13,-4.3449987,15.3370180,'2026-11-27 19:09:30'),
(150,13,-4.3412614,15.3369606,'2026-11-27 19:11:47'),
(151,13,-4.3316039,15.3331066,'2026-11-27 19:14:03'),
(152,13,-4.3271260,15.3280331,'2026-11-27 19:16:20'),
(153,13,-4.3185673,15.3270538,'2026-11-27 19:18:36'),
(154,13,-4.3118444,15.3231399,'2026-11-27 19:20:52'),
(155,13,-4.3051180,15.3194279,'2026-11-27 19:23:09'),
(156,13,-4.3002330,15.3182801,'2026-11-27 19:25:25'),
(157,14,-4.3732879,15.3500357,'2026-11-28 20:13:25'),
(158,14,-4.3682551,15.3447075,'2026-11-28 20:15:36'),
(159,14,-4.3584008,15.3438554,'2026-11-28 20:17:47'),
(160,14,-4.3544745,15.3394478,'2026-11-28 20:19:58'),
(161,14,-4.3464806,15.3390972,'2026-11-28 20:22:09'),
(162,14,-4.3399704,15.3331862,'2026-11-28 20:24:20'),
(163,14,-4.3315875,15.3329813,'2026-11-28 20:26:30'),
(164,14,-4.3285945,15.3290912,'2026-11-28 20:28:41'),
(165,14,-4.3216702,15.3259086,'2026-11-28 20:30:52'),
(166,14,-4.3127541,15.3242049,'2026-11-28 20:33:03'),
(167,14,-4.3059146,15.3214589,'2026-11-28 20:35:14'),
(168,14,-4.2996752,15.3173774,'2026-11-28 20:37:25');
/*!40000 ALTER TABLE `positions` ENABLE KEYS */;
UNLOCK TABLES;
DROP TABLE IF EXISTS `vehicules`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!40101 SET character_set_client = utf8mb4 */;
CREATE TABLE `vehicules` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `chauffeur_id` int(11) DEFAULT NULL,
  `plaque` varchar(20) NOT NULL,
  `marque` varchar(60) NOT NULL,
  `modele` varchar(60) NOT NULL,
  `couleur` varchar(40) NOT NULL,
  `qr_version` int(11) DEFAULT 1,
  `actif` tinyint(1) DEFAULT 1,
  `created_at` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `plaque` (`plaque`),
  KEY `chauffeur_id` (`chauffeur_id`),
  CONSTRAINT `vehicules_ibfk_1` FOREIGN KEY (`chauffeur_id`) REFERENCES `chauffeurs` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB AUTO_INCREMENT=7 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

LOCK TABLES `vehicules` WRITE;
/*!40000 ALTER TABLE `vehicules` DISABLE KEYS */;
INSERT INTO `vehicules` VALUES
(1,1,'1234 AB 01','Toyota','Ist','Bleue',1,1,'2026-12-04 01:56:24'),
(2,2,'5678 CD 01','Toyota','Vitz','Blanche',1,1,'2026-12-04 01:56:24'),
(3,3,'9012 EF 01','Nissan','Note','Grise',1,1,'2026-12-04 01:56:24'),
(4,4,'3456 GH 01','Toyota','Corolla','Jaune',1,1,'2026-12-04 01:56:24'),
(5,5,'7890 IJ 01','Honda','Fit','Rouge',1,1,'2026-12-04 01:56:25'),
(6,6,'2468 KL 01','Toyota','Raum','Grise',1,1,'2026-12-04 01:56:25');
/*!40000 ALTER TABLE `vehicules` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

