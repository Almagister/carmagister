/* Aplica la configuración (js/config.js) y abre el menú en pantallas chicas. */
(function () {
  var cfg = window.SITIO || {};
  if (cfg.marca) {
    document.querySelectorAll("[data-marca]").forEach(function (el) {
      el.textContent = cfg.marca;
    });
  }
  if (cfg.lema) {
    document.querySelectorAll("[data-lema]").forEach(function (el) {
      el.textContent = cfg.lema;
    });
  }
  if (cfg.redes) {
    document.querySelectorAll("[data-red]").forEach(function (el) {
      var url = cfg.redes[el.getAttribute("data-red")];
      if (url) el.setAttribute("href", url);
    });
  }
  document.querySelectorAll("[data-anio]").forEach(function (el) {
    el.textContent = String(new Date().getFullYear());
  });

  var boton = document.querySelector(".menu-boton");
  var nav = document.querySelector(".nav-principal");
  if (boton && nav) {
    boton.addEventListener("click", function () {
      var abierto = nav.classList.toggle("abierto");
      boton.setAttribute("aria-expanded", abierto ? "true" : "false");
      boton.textContent = abierto ? "Cerrar" : "Menú";
    });
    nav.querySelectorAll("a").forEach(function (enlace) {
      enlace.addEventListener("click", function () {
        nav.classList.remove("abierto");
        boton.setAttribute("aria-expanded", "false");
        boton.textContent = "Menú";
      });
    });
  }
})();
