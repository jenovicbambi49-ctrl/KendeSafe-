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
