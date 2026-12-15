/* =========================================================
   KendeSafe - JavaScript de l'espace : Administration
   ========================================================= */

/* =========================================================
   KendeSafe - JavaScript de l'application
   Chaque page appelle UNE fonction : KendeSafe.pageXxx(...)
   ========================================================= */
var KendeSafe = (function () {
  "use strict";

  var KINSHASA = [-4.3219, 15.3119];   // centre de Kinshasa (Wikipédia)

  /* Lieux connus de Kinshasa (coordonnées vérifiées) : proposés avant la recherche */
  var LIEUX = [
    { nom: "Université de Kinshasa (UNIKIN)", detail: "Lemba", pos: [-4.4183, 15.3058] },
    { nom: "Gare Centrale (Kin Est)", detail: "Gombe, bd du 30 Juin", pos: [-4.3001, 15.3185] },
    { nom: "Stade des Martyrs", detail: "Lingwala", pos: [-4.3303, 15.3104] },
    { nom: "Commune de Kalamu", detail: "Rond-point Victoire, Matonge", pos: [-4.3475, 15.3200] },
    { nom: "Aéroport international de N'djili", detail: "N'djili", pos: [-4.3858, 15.4446] },
    { nom: "Limete, 17e rue", detail: "Limete", pos: [-4.3733, 15.3490] }
  ];

  /* Recherche d'adresses limitée à Kinshasa (OpenStreetMap via Photon) */
  var PHOTON = "https://photon.komoot.io/api/?lang=fr&limit=6&bbox=15.05,-4.65,15.75,-4.15&lat=-4.33&lon=15.31&q=";
  /* Itinéraire réel par les routes (OSRM, données OpenStreetMap) */
  var OSRM = "https://router.project-osrm.org/route/v1/driving/";

  /* ---------- Outils ---------- */

  // Envoie des données JSON au serveur (avec le jeton de sécurité)
  function envoyer(url, donnees) {
    return fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRF": window.KS.csrf },
      body: JSON.stringify(donnees || {})
    }).then(function (r) {
      if (!r.ok) { throw new Error("HTTP " + r.status); }
      return r.json();
    });
  }

  // Petit message en haut de l'écran
  function toast(texte, type) {
    var div = document.createElement("div");
    div.className = "flash flash-" + (type || "ok") + " toast";
    div.textContent = texte;
    document.body.appendChild(div);
    setTimeout(function () { div.remove(); }, 4000);
  }

  // Distance en mètres entre deux points GPS (Haversine)
  function distanceM(a, b) {
    var R = 6371000, rad = Math.PI / 180;
    var dLat = (b[0] - a[0]) * rad, dLng = (b[1] - a[1]) * rad;
    var h = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(a[0] * rad) * Math.cos(b[0] * rad) * Math.sin(dLng / 2) * Math.sin(dLng / 2);
    return 2 * R * Math.asin(Math.sqrt(h));
  }

  // Position actuelle (une seule fois)
  function position(succes, echec) {
    if (!navigator.geolocation) { if (echec) { echec(); } return; }
    navigator.geolocation.getCurrentPosition(function (p) {
      succes([p.coords.latitude, p.coords.longitude]);
    }, function () { if (echec) { echec(); } }, { enableHighAccuracy: true, timeout: 12000, maximumAge: 30000 });
  }

  // Remplit tous les champs cachés lat / lng de la page
  function remplirPosition(apres) {
    position(function (pos) {
      document.querySelectorAll("input[name=lat]").forEach(function (i) { i.value = pos[0].toFixed(7); });
      document.querySelectorAll("input[name=lng]").forEach(function (i) { i.value = pos[1].toFixed(7); });
      if (apres) { apres(pos); }
    }, function () { if (apres) { apres(null); } });
  }

  /* ---------- Comportements présents sur plusieurs pages ---------- */

  // Œil dans le champ (icône Flaticon) : un clic affiche le mot de passe, un autre le masque
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-voir]");
    if (!b) { return; }
    var champ = document.getElementById(b.getAttribute("data-voir"));
    var icone = b.querySelector("i");
    var afficher = champ.type === "password";
    champ.type = afficher ? "text" : "password";
    icone.className = afficher ? "fi fi-rr-eye-crossed" : "fi fi-rr-eye";
    b.setAttribute("aria-label", afficher ? "Masquer le mot de passe" : "Afficher le mot de passe");
    b.setAttribute("title", afficher ? "Masquer le mot de passe" : "Afficher le mot de passe");
    champ.focus();
  });

  // Aperçu de la photo choisie
  document.addEventListener("change", function (e) {
    if (!e.target.matches(".photo-input") || !e.target.files[0]) { return; }
    var lecteur = new FileReader();
    lecteur.onload = function () {
      var apercu = document.getElementById("photo-apercu");
      apercu.innerHTML = "";
      var img = document.createElement("img");
      img.src = lecteur.result;
      img.alt = "Aperçu de la photo";
      apercu.appendChild(img);
    };
    lecteur.readAsDataURL(e.target.files[0]);
  });

  /* ---------- Itinéraire réel (OSRM) et distance à l'itinéraire ---------- */

  // Calcule l'itinéraire par les routes : appelle fini({points, km, minutes}) ou fini(null)
  function itineraire(a, b, fini) {
    fetch(OSRM + a[1] + "," + a[0] + ";" + b[1] + "," + b[0] + "?overview=full&geometries=geojson")
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (!d.routes || !d.routes[0]) { fini(null); return; }
        var r = d.routes[0];
        fini({
          points: r.geometry.coordinates.map(function (c) { return [c[1], c[0]]; }),
          km: r.distance / 1000,
          minutes: Math.round(r.duration / 60)
        });
      }).catch(function () { fini(null); });
  }

  // Distance (m) entre un point et le tracé de l'itinéraire
  function distanceAuTrace(p, trace) {
    var min = Infinity;
    var kx = 111320 * Math.cos(p[0] * Math.PI / 180), ky = 110540;
    for (var i = 0; i < trace.length - 1; i++) {
      var ax = (trace[i][1] - p[1]) * kx, ay = (trace[i][0] - p[0]) * ky;
      var bx = (trace[i + 1][1] - p[1]) * kx, by = (trace[i + 1][0] - p[0]) * ky;
      var dx = bx - ax, dy = by - ay, l = dx * dx + dy * dy;
      var t = l ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / l)) : 0;
      var x = ax + t * dx, y = ay + t * dy;
      min = Math.min(min, Math.sqrt(x * x + y * y));
    }
    return min;
  }

  function dessinerItineraire(carte, points) {
    return L.polyline(points, { color: "#4DA3FF", weight: 5, opacity: 0.8, dashArray: "8 10" }).addTo(carte);
  }

  /* ---------- Cartes (Leaflet + OpenStreetMap) ---------- */

  function creerCarte(id, centre) {
    var carte = L.map(id, { zoomControl: false, attributionControl: true }).setView(centre || KINSHASA, 14);
    L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap &copy; CARTO"
    }).addTo(carte);
    L.control.zoom({ position: "bottomright" }).addTo(carte);
    return carte;
  }

  function marqueur(classe) {
    return L.divIcon({ className: "", html: '<div class="marqueur ' + classe + '"></div>', iconSize: [22, 22], iconAnchor: [11, 11] });
  }

  function carteTrajet(id, points, destination) {
    if (!window.L || !document.getElementById(id)) { return; }
    var carte = creerCarte(id, points.length ? points[0] : KINSHASA);
    if (destination && points.length) {
      L.marker(destination, { icon: marqueur("marqueur-arrivee") }).addTo(carte);
      itineraire(points[0], destination, function (it) { if (it) { dessinerItineraire(carte, it.points).bringToBack(); } });
    }
    if (points.length) {
      var ligne = L.polyline(points, { color: "#22E1B0", weight: 6, opacity: 0.95 }).addTo(carte);
      L.marker(points[0], { icon: marqueur("marqueur-depart") }).addTo(carte);
      L.marker(points[points.length - 1], { icon: marqueur("marqueur-arrivee") }).addTo(carte);
      carte.fitBounds(ligne.getBounds(), { padding: [40, 40] });
    }
    return carte;
  }

  /* ---------- Page : fiche + démarrage de course ---------- */

  function pageDepart() {
    var etat = document.getElementById("gps-etat");
    var form = document.getElementById("form-depart");
    var depart = null;

    // 1. Position réelle du téléphone + adresse lisible (OpenStreetMap)
    remplirPosition(function (pos) {
      if (!etat) { return; }
      if (!pos) { etat.textContent = "Position indisponible : activez le GPS pour un suivi précis."; return; }
      depart = pos;
      etat.textContent = "Position trouvée ✓";
      fetch("https://nominatim.openstreetmap.org/reverse?format=json&zoom=17&accept-language=fr&lat=" + pos[0] + "&lon=" + pos[1])
        .then(function (r) { return r.json(); })
        .then(function (d) {
          var a = d.address || {};
          var texte = [a.road, a.suburb || a.city_district || a.neighbourhood || a.quarter].filter(Boolean).join(", ");
          if (texte && form) { form.adresse.value = texte; etat.textContent = "Départ : " + texte; }
          calculer();
        }).catch(function () {});
    });

    if (!form) { return; }
    var champ = form.destination;
    var liste = document.getElementById("suggestions");
    var info = document.getElementById("itineraire-info");
    var minuteur = null;

    function choisir(nom, pos) {
      champ.value = nom;
      form.dest_lat.value = pos[0].toFixed(7);
      form.dest_lng.value = pos[1].toFixed(7);
      liste.classList.add("cache");
      calculer();
    }

    // 2. Itinéraire réel : distance et durée estimées
    function calculer() {
      if (!depart || !form.dest_lat.value) { return; }
      var dest = [parseFloat(form.dest_lat.value), parseFloat(form.dest_lng.value)];
      itineraire(depart, dest, function (it) {
        if (!it) { info.classList.add("cache"); return; }
        info.classList.remove("cache");
        info.querySelector("span").textContent = "Itinéraire : " + it.km.toFixed(1) + " km · environ " + it.minutes +
          " min hors embouteillages";
      });
    }

    function afficher(elements, titre) {
      liste.innerHTML = "";
      if (titre) {
        var t = document.createElement("li");
        t.className = "titre-liste";
        t.textContent = titre;
        liste.appendChild(t);
      }
      elements.forEach(function (el) {
        var li = document.createElement("li");
        li.innerHTML = "<span>📍</span><span><strong></strong><small></small></span>";
        li.querySelector("strong").textContent = el.nom;
        li.querySelector("small").textContent = el.detail || "";
        li.addEventListener("mousedown", function (e) { e.preventDefault(); choisir(el.nom, el.pos); });
        liste.appendChild(li);
      });
      liste.classList.toggle("cache", !elements.length);
    }

    // 3. Suggestions : lieux connus, puis recherche dans OpenStreetMap (Kinshasa uniquement)
    champ.addEventListener("focus", function () { if (!champ.value) { afficher(LIEUX, "Lieux fréquents à Kinshasa"); } });
    champ.addEventListener("blur", function () { setTimeout(function () { liste.classList.add("cache"); }, 150); });
    champ.addEventListener("input", function () {
      form.dest_lat.value = "";
      form.dest_lng.value = "";
      info.classList.add("cache");
      clearTimeout(minuteur);
      var q = champ.value.trim();
      if (q.length < 3) { afficher(q ? [] : LIEUX, "Lieux fréquents à Kinshasa"); return; }
      minuteur = setTimeout(function () {
        fetch(PHOTON + encodeURIComponent(q))
          .then(function (r) { return r.json(); })
          .then(function (d) {
            var res = (d.features || []).map(function (f) {
              var p = f.properties;
              return {
                nom: p.name || [p.street, p.housenumber].filter(Boolean).join(" "),
                detail: [p.street && p.name ? p.street : "", p.district || p.locality, p.city].filter(Boolean).join(", "),
                pos: [f.geometry.coordinates[1], f.geometry.coordinates[0]]
              };
            }).filter(function (x) { return x.nom; });
            afficher(res, res.length ? "Résultats à Kinshasa" : "");
          }).catch(function () {});
      }, 350);
    });

    // 4. Choisir la destination en touchant la carte
    var modal = document.getElementById("modal-carte");
    var miniCarte = null, repere = null, choix = null;
    document.getElementById("btn-carte").addEventListener("click", function () {
      modal.classList.remove("cache");
      if (!miniCarte) {
        miniCarte = creerCarte("mini-carte", depart || KINSHASA);
        miniCarte.setZoom(13);
        miniCarte.on("click", function (e) {
          choix = [e.latlng.lat, e.latlng.lng];
          if (repere) { repere.setLatLng(choix); } else { repere = L.marker(choix, { icon: marqueur("marqueur-arrivee") }).addTo(miniCarte); }
          document.getElementById("carte-choix").textContent = "Point choisi ✓";
        });
      }
      setTimeout(function () { miniCarte.invalidateSize(); }, 100);
    });
    document.getElementById("btn-carte-annuler").addEventListener("click", function () { modal.classList.add("cache"); });
    document.getElementById("btn-carte-valider").addEventListener("click", function () {
      if (!choix) { return; }
      modal.classList.add("cache");
      choisir("Point choisi sur la carte", choix);
      fetch("https://nominatim.openstreetmap.org/reverse?format=json&zoom=17&accept-language=fr&lat=" + choix[0] + "&lon=" + choix[1])
        .then(function (r) { return r.json(); })
        .then(function (d) {
          var a = d.address || {};
          var texte = [a.road, a.suburb || a.city_district || a.neighbourhood].filter(Boolean).join(", ");
          if (texte) { champ.value = texte; }
        }).catch(function () {});
    });

    // 5. Texte tapé sans choisir de suggestion : on cherche ses coordonnées à l'envoi
    form.addEventListener("submit", function (e) {
      var dest = champ.value.trim();
      if (!dest || form.dest_lat.value || form.dataset.envoi) { return; }
      e.preventDefault();
      form.dataset.envoi = "1";
      var fini = false;
      var envoyerForm = function () { if (!fini) { fini = true; form.submit(); } };
      setTimeout(envoyerForm, 3500);
      fetch(PHOTON.replace("limit=6", "limit=1") + encodeURIComponent(dest))
        .then(function (r) { return r.json(); })
        .then(function (d) {
          var f = d.features && d.features[0];
          if (f) { form.dest_lat.value = f.geometry.coordinates[1]; form.dest_lng.value = f.geometry.coordinates[0]; }
        }).catch(function () {}).then(envoyerForm);
    });
  }

  /* ---------- Page : scanner QR ---------- */

  function pageScanner(opts) {
    var message = document.getElementById("scanner-message");
    var lecteur = null;

    function aller(texte) {
      var base = opts.mode === "arrivee" ? opts.urlArrivee : opts.urlDepart;
      window.location.href = base + "?t=" + encodeURIComponent(texte.trim());
    }

    document.getElementById("form-code").addEventListener("submit", function (e) {
      e.preventDefault();
      aller(document.getElementById("code-manuel").value);
    });

    if (!window.Html5Qrcode) {
      message.textContent = "Scanner indisponible. Saisissez le code imprimé sous le QR.";
      return;
    }
    lecteur = new Html5Qrcode("lecteur-qr");
    lecteur.start({ facingMode: "environment" }, { fps: 10, qrbox: 230 }, function (texte) {
      if (navigator.vibrate) { navigator.vibrate(80); }
      lecteur.stop().catch(function () {}).then(function () { aller(texte); });
    }).then(function () {
      message.classList.add("cache");
    }).catch(function () {
      message.textContent = "Caméra inaccessible. Autorisez la caméra ou saisissez le code ci-dessous.";
    });
  }

  /* ---------- Page : course en cours ---------- */

  function pageCourse(o) {
    var base = "/api/course/" + o.courseId;
    var points = o.positions.slice();
    var carte = creerCarte("map", points.length ? points[points.length - 1] : KINSHASA);
    var ligne = L.polyline(points, { color: "#22E1B0", weight: 6 }).addTo(carte);
    var voiture = L.marker(points.length ? points[points.length - 1] : KINSHASA, { icon: marqueur("marqueur-voiture") }).addTo(carte);
    if (points.length) { L.marker(points[0], { icon: marqueur("marqueur-depart") }).addTo(carte); }
    if (o.destination) {
      L.marker(o.destination, { icon: marqueur("marqueur-arrivee") }).addTo(carte);
      if (points.length) { carte.fitBounds(L.latLngBounds([points[points.length - 1], o.destination]), { padding: [50, 50] }); }
    }

    var trace = null;                        // itinéraire prévu (points)
    var horsTrace = 0;                       // positions successives loin de l'itinéraire
    if (o.destination && points.length) {
      itineraire(points[0], o.destination, function (it) {
        if (!it) { return; }
        trace = it.points;
        dessinerItineraire(carte, trace).bringToBack();
        var arrivee = new Date(Date.now() + it.minutes * 60000);
        var chip = document.getElementById("chip-eta");
        if (chip) {
          chip.textContent = it.km.toFixed(1) + " km · arrivée estimée " +
            arrivee.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
          chip.classList.remove("cache");
        }
      });
    }

    var derniere = null;                     // dernière position connue
    var FILE = "ks_file_" + o.courseId;      // positions en attente (hors ligne)
    var pointImmobile = null, depuis = Date.now();
    var distMin = null, alerteOuverte = false;

    /* 1. Suivre la position du téléphone */
    if (navigator.geolocation) {
      navigator.geolocation.watchPosition(function (p) {
        derniere = [p.coords.latitude, p.coords.longitude];
        voiture.setLatLng(derniere);
        verifierSecurite(derniere);
      }, function () {}, { enableHighAccuracy: true, maximumAge: 5000 });
    }

    /* 2. Envoyer la position toutes les X secondes (file d'attente si pas de réseau) */
    function lireFile() {
      try { return JSON.parse(localStorage.getItem(FILE) || "[]"); } catch (e) { return []; }
    }
    function ecrireFile(f) {
      try { localStorage.setItem(FILE, JSON.stringify(f.slice(-200))); } catch (e) {}
    }
    setInterval(function () {
      if (!derniere) { return; }
      var file = lireFile();
      file.push({ lat: derniere[0], lng: derniere[1] });
      envoyer(base + "/position", { points: file }).then(function (r) {
        ecrireFile([]);
        if (r.fini) { window.location.href = "/app/courses/" + o.courseId; return; }
        file.forEach(function (pt) { points.push([pt.lat, pt.lng]); });
        ligne.setLatLngs(points);
        document.getElementById("chip-maj").textContent = "À jour · " + new Date().toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
      }).catch(function () {
        ecrireFile(file);
        document.getElementById("chip-maj").textContent = "Hors ligne · " + file.length + " pt en attente";
      });
    }, o.intervalle * 1000);

    /* 3. Détection : arrêt prolongé et éloignement de la destination */
    function verifierSecurite(pos) {
      if (alerteOuverte) { return; }
      if (!pointImmobile || distanceM(pointImmobile, pos) > 60) {
        pointImmobile = pos;
        depuis = Date.now();
      } else if (Date.now() - depuis > o.arretMin * 60000) {
        demander("arret", "Le véhicule est arrêté depuis plus de " + o.arretMin + " minutes.");
        depuis = Date.now();
        return;
      }
      if (trace) {
        // Détour réel : le véhicule s'éloigne de l'itinéraire calculé sur les routes
        horsTrace = distanceAuTrace(pos, trace) > o.deviationM ? horsTrace + 1 : 0;
        if (horsTrace >= 3) {
          demander("deviation", "Le véhicule s'est écarté de l'itinéraire prévu de plus de " + o.deviationM + " m.");
          horsTrace = 0;
          itineraire(pos, o.destination, function (it) { if (it) { trace = it.points; } });   // nouvel itinéraire
        }
      } else if (o.destination) {
        var d = distanceM(pos, o.destination);
        if (distMin === null || d < distMin) { distMin = d; }
        if (d - distMin > o.deviationM) {
          demander("deviation", "Le véhicule s'est écarté du trajet prévu.");
          distMin = d;
        }
      }
    }

    /* 4. Fenêtre "Tout va bien ?" avec compte à rebours */
    var modal = document.getElementById("modal-alerte");
    var minuteur = null, typeEnCours = null;

    function demander(type, texte) {
      alerteOuverte = true;
      typeEnCours = type;
      document.getElementById("modal-texte").textContent = texte;
      modal.classList.remove("cache");
      if (navigator.vibrate) { navigator.vibrate([300, 150, 300]); }
      var reste = o.reponseS;
      var affichage = document.getElementById("compte-rebours");
      affichage.textContent = "0:" + ("0" + reste).slice(-2);
      minuteur = setInterval(function () {
        reste -= 1;
        affichage.textContent = "0:" + ("0" + Math.max(reste, 0)).slice(-2);
        if (reste <= 0) { alerter(type, "Pas de réponse du client"); }
      }, 1000);
    }

    function fermer() {
      clearInterval(minuteur);
      modal.classList.add("cache");
      alerteOuverte = false;
    }

    function alerter(type, message) {
      fermer();
      envoyer(base + "/alerte", { type: type, lat: derniere && derniere[0], lng: derniere && derniere[1], message: message })
        .then(function (r) {
          toast("Alerte envoyée" + (r.contacts_prevenus.length ? " à " + r.contacts_prevenus.join(", ") : "") + " et au centre de sécurité.", "erreur");
        }).catch(function () {
          toast("Réseau indisponible : appelez directement un proche.", "erreur");
        });
    }

    document.getElementById("btn-ok").addEventListener("click", function () {
      fermer();
      toast("D'accord, la surveillance continue.");
    });
    document.getElementById("btn-alerter").addEventListener("click", function () {
      alerter(typeEnCours, "Le client a confirmé un problème");
    });

    /* 5. Bouton SOS : maintenir 3 secondes */
    var sos = document.getElementById("btn-sos");
    var remplissage = sos.querySelector(".remplissage");
    var debut = null, anim = null;

    function commencer(e) {
      e.preventDefault();
      if (sos.classList.contains("envoye")) { return; }
      debut = Date.now();
      anim = setInterval(function () {
        var p = Math.min((Date.now() - debut) / 3000, 1);
        remplissage.style.width = (p * 100) + "%";
        if (p >= 1) {
          arreter();
          sos.classList.add("envoye");
          document.getElementById("sos-texte").textContent = "SOS envoyé";
          if (navigator.vibrate) { navigator.vibrate([500, 200, 500]); }
          alerter("sos", "SOS déclenché par le client");
        }
      }, 50);
    }
    function arreter() {
      clearInterval(anim);
      if (!sos.classList.contains("envoye")) { remplissage.style.width = "0"; }
    }
    sos.addEventListener("pointerdown", commencer);
    sos.addEventListener("pointerup", arreter);
    sos.addEventListener("pointerleave", arreter);
    sos.addEventListener("contextmenu", function (e) { e.preventDefault(); });

    /* 6. Partager le lien de suivi */
    document.getElementById("btn-partager").addEventListener("click", function () {
      var texte = "Je suis en course avec KendeSafe. Suis mon trajet en direct :";
      if (navigator.share) {
        navigator.share({ title: "Mon trajet KendeSafe", text: texte, url: o.lienSuivi }).catch(function () {});
      } else if (navigator.clipboard) {
        navigator.clipboard.writeText(texte + " " + o.lienSuivi).then(function () { toast("Lien copié : collez-le dans WhatsApp ou SMS."); });
      } else {
        window.prompt("Copiez ce lien :", o.lienSuivi);
      }
    });
    if (o.partager) { toast("Course démarrée. Vos proches peuvent suivre le trajet."); }
  }

  /* ---------- Page publique : suivi par les proches ---------- */

  function pageSuivi(url, destination) {
    var carte = creerCarte("map");
    var itineraireDessine = false;
    var ligne = L.polyline([], { color: "#22E1B0", weight: 6 }).addTo(carte);
    var voiture = L.marker(KINSHASA, { icon: marqueur("marqueur-voiture") }).addTo(carte);
    var premier = true;
    var NOMS = { sos: "SOS déclenché", deviation: "Détour détecté", arret: "Arrêt prolongé" };

    function actualiser() {
      fetch(url).then(function (r) { return r.json(); }).then(function (d) {
        if (d.positions.length) {
          ligne.setLatLngs(d.positions);
          voiture.setLatLng(d.positions[d.positions.length - 1]);
          if (destination && !itineraireDessine) {
            itineraireDessine = true;
            L.marker(destination, { icon: marqueur("marqueur-arrivee") }).addTo(carte);
            itineraire(d.positions[0], destination, function (it) { if (it) { dessinerItineraire(carte, it.points).bringToBack(); } });
          }
          if (premier) { carte.fitBounds(ligne.getBounds(), { padding: [50, 50], maxZoom: 16 }); premier = false; }
        }
        document.getElementById("suivi-maj").textContent = d.arrivee ? "Arrivé à " + d.arrivee :
          (d.derniere_maj ? "Mis à jour à " + d.derniere_maj : "En attente du GPS");
        var boite = document.getElementById("suivi-alerte");
        if (d.alertes.length) {
          boite.classList.remove("cache");
          document.getElementById("suivi-alerte-texte").textContent =
            (NOMS[d.alertes[0].type] || "Alerte") + " à " + d.alertes[0].heure + ". L'équipe KendeSafe est prévenue.";
        }
        var etiquettes = { en_cours: ["En cours", "info"], alerte: ["Alerte", "danger"], arrivee: ["Arrivé", "ok"], mi_chemin: ["Descendu à mi-chemin", "warn"] };
        var e = etiquettes[d.statut] || [d.statut, "muted"];
        document.getElementById("suivi-statut").innerHTML = '<span class="badge badge-' + e[1] + '">' + e[0] + "</span>";
      }).catch(function () {});
    }
    actualiser();
    setInterval(actualiser, 10000);
  }

  return {
    toast: toast,
    remplirPosition: function () { remplirPosition(); },
    carteTrajet: carteTrajet,
    creerCarte: creerCarte,
    marqueur: marqueur,
    itineraire: itineraire,
    dessinerItineraire: dessinerItineraire,
    pageDepart: pageDepart,
    pageScanner: pageScanner,
    pageCourse: pageCourse,
    pageSuivi: pageSuivi
  };
})();


/* =========================================================
   KendeSafe - Mode DÉMO (version design, sans serveur)
   Simule la course en cours, le suivi et la carte de l'admin.
   ========================================================= */
var KendeDemo = (function () {
  "use strict";

  /* Page "course en cours" : voiture qui avance, SOS, alerte de démo */
  function pageCourse(o) {
    var points = o.positions;
    var carte = KendeSafe.carteTrajet("map", points);
    if (!carte) { return; }
    if (o.destination) {
      L.marker(o.destination, { icon: KendeSafe.marqueur("marqueur-arrivee") }).addTo(carte);
      carte.fitBounds(L.latLngBounds(points.concat([o.destination])), { padding: [50, 50] });
    }
    var voiture = L.marker(points[points.length - 1], { icon: KendeSafe.marqueur("marqueur-voiture") }).addTo(carte);

    // La voiture avance vers la destination
    var etape = 0;
    setInterval(function () {
      if (!o.destination || etape >= 20) { return; }
      etape += 1;
      var depart = points[points.length - 1];
      var t = etape / 20;
      voiture.setLatLng([depart[0] + (o.destination[0] - depart[0]) * t, depart[1] + (o.destination[1] - depart[1]) * t]);
      document.getElementById("chip-maj").textContent = "À jour · " + new Date().toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
    }, 3000);

    // Bouton SOS : maintenir 3 secondes
    var sos = document.getElementById("btn-sos");
    var remplissage = sos.querySelector(".remplissage");
    var debut = null, anim = null;
    sos.addEventListener("pointerdown", function (e) {
      e.preventDefault();
      if (sos.classList.contains("envoye")) { return; }
      debut = Date.now();
      anim = setInterval(function () {
        var p = Math.min((Date.now() - debut) / 3000, 1);
        remplissage.style.width = (p * 100) + "%";
        if (p >= 1) {
          clearInterval(anim);
          sos.classList.add("envoye");
          document.getElementById("sos-texte").textContent = "SOS envoyé";
          KendeSafe.toast("SOS envoyé à vos proches et au centre de sécurité (démo).", "erreur");
        }
      }, 50);
    });
    ["pointerup", "pointerleave"].forEach(function (ev) {
      sos.addEventListener(ev, function () {
        clearInterval(anim);
        if (!sos.classList.contains("envoye")) { remplissage.style.width = "0"; }
      });
    });

    // Partager
    document.getElementById("btn-partager").addEventListener("click", function () {
      KendeSafe.toast("Lien de suivi copié : collez-le dans WhatsApp ou SMS (démo).");
    });

    // Fenêtre "Tout va bien ?" : s'ouvre après 12 secondes pour la démo
    var modal = document.getElementById("modal-alerte");
    var minuteur = null;
    function fermer() { clearInterval(minuteur); modal.classList.add("cache"); }
    setTimeout(function () {
      modal.classList.remove("cache");
      var reste = 30;
      minuteur = setInterval(function () {
        reste -= 1;
        document.getElementById("compte-rebours").textContent = "0:" + ("0" + reste).slice(-2);
        if (reste <= 0) { fermer(); KendeSafe.toast("Alerte envoyée automatiquement (démo).", "erreur"); }
      }, 1000);
    }, 12000);
    document.getElementById("btn-ok").addEventListener("click", function () { fermer(); KendeSafe.toast("D'accord, la surveillance continue."); });
    document.getElementById("btn-alerter").addEventListener("click", function () { fermer(); KendeSafe.toast("Alerte envoyée à vos proches (démo).", "erreur"); });
  }

  /* Page de suivi des proches */
  function pageSuivi(points, destination) {
    var carte = KendeSafe.carteTrajet("map", points, destination);
    if (carte) {
      L.marker(points[points.length - 1], { icon: KendeSafe.marqueur("marqueur-voiture") }).addTo(carte);
    }
    document.getElementById("suivi-maj").textContent = "Mis à jour à " + new Date().toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
  }

  /* Tableau de bord admin : courses en direct (exemples) */
  function carteLive(id) {
    if (!window.L) { return; }
    var carte = KendeSafe.creerCarte(id);
    var exemples = [
      { pos: [-4.3590, 15.3150], texte: "#15 · 1234 AB 01 · SOS", alerte: true },
      { pos: [-4.3300, 15.2950], texte: "#16 · 5678 CD 01 · en cours" },
      { pos: [-4.3700, 15.3380], texte: "#17 · 9012 EF 01 · en cours" }
    ];
    exemples.forEach(function (e) {
      L.marker(e.pos, { icon: KendeSafe.marqueur(e.alerte ? "marqueur-alerte" : "marqueur-voiture") }).addTo(carte).bindPopup(e.texte);
    });
    carte.fitBounds(exemples.map(function (e) { return e.pos; }), { padding: [50, 50] });
    document.getElementById("live-maj").textContent = "démo";
  }

  return { pageCourse: pageCourse, pageSuivi: pageSuivi, carteLive: carteLive };
})();


/* =========================================================
   KendeSafe - JavaScript de l'espace administrateur
   ========================================================= */
var KendeAdmin = (function () {
  "use strict";

  /* Menu latéral sur téléphone */
  var bouton = document.getElementById("btn-menu");
  var menu = document.getElementById("admin-sidebar");
  var fond = document.getElementById("admin-fond");
  function basculer(ouvrir) {
    menu.classList.toggle("ouvert", ouvrir);
    fond.classList.toggle("cache", !ouvrir);
  }
  if (bouton) {
    bouton.addEventListener("click", function () { basculer(!menu.classList.contains("ouvert")); });
    fond.addEventListener("click", function () { basculer(false); });
  }

  /* Confirmation avant une action sensible (data-confirmer="...") */
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-confirmer]");
    if (b && !window.confirm(b.getAttribute("data-confirmer"))) { e.preventDefault(); }
  });

  /* Carte des courses en direct + alertes (tableau de bord) */
  function carteLive(id, urlApi, urlCourses) {
    if (!window.L) { return; }
    var carte = KendeSafe.creerCarte(id);
    var calque = L.layerGroup().addTo(carte);
    var premier = true;

    function actualiser() {
      fetch(urlApi).then(function (r) { return r.json(); }).then(function (d) {
        calque.clearLayers();
        var limites = [];
        d.courses.forEach(function (c) {
          if (c.lat === null) { return; }
          var m = L.marker([c.lat, c.lng], { icon: KendeSafe.marqueur(c.statut === "alerte" ? "marqueur-alerte" : "marqueur-voiture") });
          m.bindPopup("<strong>#" + c.id + " · " + c.plaque + "</strong><br>" + c.client + " avec " + (c.chauffeur || "?") +
                      "<br>Départ " + c.heure_depart + '<br><a href="' + urlCourses + "/" + c.id + '">Ouvrir la course</a>');
          calque.addLayer(m);
          limites.push([c.lat, c.lng]);
        });
        d.alertes.forEach(function (a) {
          if (a.latitude === null) { return; }
          calque.addLayer(L.marker([a.latitude, a.longitude], { icon: KendeSafe.marqueur("marqueur-alerte") })
            .bindPopup("<strong>Alerte " + a.type + "</strong><br>" + (a.client || "") + " · " + a.created_at));
          limites.push([a.latitude, a.longitude]);
        });
        if (premier && limites.length) { carte.fitBounds(limites, { padding: [40, 40], maxZoom: 15 }); premier = false; }
        document.getElementById("kpi-en-cours").textContent = d.courses.length;
        document.getElementById("kpi-alertes").textContent = d.alertes.length;
        document.getElementById("live-maj").textContent = "mis à jour à " + new Date().toLocaleTimeString("fr-FR");
      }).catch(function () {});
    }
    actualiser();
    setInterval(actualiser, 10000);
  }

  /* Page alertes : recharge si une nouvelle alerte arrive */
  function rechargerSiNouvelle(nbActuel) {
    setInterval(function () {
      fetch("/api/admin/live").then(function (r) { return r.json(); }).then(function (d) {
        if (d.alertes.length > nbActuel) { window.location.reload(); }
      }).catch(function () {});
    }, 15000);
  }

  return { carteLive: carteLive, rechargerSiNouvelle: rechargerSiNouvelle };
})();
