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
