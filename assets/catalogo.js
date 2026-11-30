/* Catálogo web de mallas-mimo. Sin bundler: fetch del índice y render en el DOM. */
(function () {
  "use strict";

  var INDICE = "catalogo/indice.json";
  var estado = { datos: null, q: "", universidad: "", carrera: "", orden: "universidad" };
  var $ = function (sel) { return document.querySelector(sel); };
  var num = new Intl.NumberFormat("es-CL");

  function esc(v) {
    return String(v == null ? "" : v)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function normaliza(v) {
    return String(v || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  }

  function sct(m) {
    return m.sctTotal != null ? m.sctTotal : (m.sctTotalEstimado || 0);
  }

  function nombreUniversidad(id) {
    var u = (estado.datos.universidades || []).filter(function (x) { return x.id === id; })[0];
    return u ? u.nombre : id;
  }

  function visibles() {
    var q = normaliza(estado.q);
    var lista = (estado.datos.mallas || []).filter(function (m) {
      if (estado.universidad && m.universidadId !== estado.universidad) return false;
      if (estado.carrera && m.carrera !== estado.carrera) return false;
      if (!q) return true;
      return normaliza([m.carrera, m.universidad, m.anio, m.id].join(" ")).indexOf(q) !== -1;
    });
    var orden = estado.orden;
    lista.sort(function (a, b) {
      if (orden === "carrera") return a.carrera.localeCompare(b.carrera, "es") || a.universidad.localeCompare(b.universidad, "es");
      if (orden === "cursos") return b.cursos - a.cursos || a.carrera.localeCompare(b.carrera, "es");
      if (orden === "semestres") return a.semestres - b.semestres || a.carrera.localeCompare(b.carrera, "es");
      if (orden === "anio") return (b.anio || 0) - (a.anio || 0) || a.carrera.localeCompare(b.carrera, "es");
      return a.universidad.localeCompare(b.universidad, "es") || a.carrera.localeCompare(b.carrera, "es");
    });
    return lista;
  }

  function tarjeta(m) {
    var estimado = !m.creditosOficiales;
    var referencia = m.completa === false;
    var sctTxt = num.format(sct(m)) + " SCT" + (estimado ? " (est.)" : "");
    return '<article class="malla">' +
      '<div class="malla__top"><div><h2>' + esc(m.carrera) + '</h2>' +
      '<p class="malla__uni">' + esc(m.universidad) + '</p></div>' +
      '<span class="pill' + (referencia ? ' pill--ref' : '') + '">' + (referencia ? "Referencia" : esc(m.anio || ("v" + (m.planVersion || "?")))) + '</span></div>' +
      '<ul class="malla__meta">' +
      '<li><b>' + esc(m.semestres) + '</b> semestres</li>' +
      '<li><b>' + esc(m.cursos) + '</b> cursos</li>' +
      '<li><b>' + esc(sctTxt) + '</b></li>' +
      '</ul>' +
      '<p class="malla__fuente">Fuente: ' + esc(m.fuente && m.fuente.url ? m.fuente.url.replace(/^https?:\/\//, "").split("/")[0] : "oficial") + (referencia ? " · malla de referencia" : (estimado ? " · créditos estimados" : " · créditos oficiales")) + '</p>' +
      '<div class="malla__acciones">' +
      '<a class="boton principal" href="' + esc(m.archivo) + '" download>JSON</a>' +
      '<a class="boton" href="' + esc(m.csv) + '" download>CSV</a>' +
      '<a class="boton" href="' + esc(m.xlsx) + '" download>Excel</a>' +
      (m.fuente && m.fuente.url ? '<a class="boton" href="' + esc(m.fuente.url) + '" target="_blank" rel="noopener">Fuente</a>' : "") +
      '</div></article>';
  }

  function pintar() {
    var lista = visibles();
    $("#lista").innerHTML = lista.map(tarjeta).join("");
    $("#vacio").hidden = !(estado.datos && lista.length === 0);
    $("#contador").textContent = estado.datos
      ? lista.length + " de " + estado.datos.total + " mallas · " + num.format(lista.reduce(function (n, m) { return n + m.cursos; }, 0)) + " cursos"
      : "";
    $("#lista").setAttribute("aria-busy", "false");
  }

  function carrerasDeLaUniversidad() {
    var cuenta = {};
    (estado.datos.mallas || []).forEach(function (m) {
      if (estado.universidad && m.universidadId !== estado.universidad) return;
      cuenta[m.carrera] = (cuenta[m.carrera] || 0) + 1;
    });
    return Object.keys(cuenta).sort(function (a, b) { return a.localeCompare(b, "es"); }).map(function (nombre) {
      return { nombre: nombre, mallas: cuenta[nombre] };
    });
  }

  function opciones() {
    var us = (estado.datos.universidades || []).slice().sort(function (a, b) { return a.nombre.localeCompare(b.nombre, "es"); });
    $("#universidad").innerHTML = '<option value="">Todas</option>' + us.map(function (u) {
      return '<option value="' + esc(u.id) + '">' + esc(u.nombre) + " (" + u.mallas + ")</option>";
    }).join("");
    $("#universidad").value = estado.universidad;
    var cs = carrerasDeLaUniversidad();
    if (estado.carrera && !cs.some(function (c) { return c.nombre === estado.carrera; })) estado.carrera = "";
    $("#carrera").innerHTML = '<option value="">Todas</option>' + cs.map(function (c) {
      return '<option value="' + esc(c.nombre) + '">' + esc(c.nombre) + " (" + c.mallas + ")</option>";
    }).join("");
    $("#carrera").value = estado.carrera;
  }

  function cifras() {
    $("#cifra-mallas").textContent = num.format(estado.datos.total);
    $("#cifra-universidades").textContent = num.format((estado.datos.universidades || []).length);
    $("#cifra-cursos").textContent = num.format((estado.datos.mallas || []).reduce(function (n, m) { return n + m.cursos; }, 0));
  }

  function fallo(msg) {
    $("#error").hidden = false;
    $("#error-texto").textContent = msg || "Revisa tu conexión y vuelve a intentarlo.";
    $("#contador").textContent = "Sin catálogo";
    $("#lista").innerHTML = "";
    $("#lista").setAttribute("aria-busy", "false");
  }

  function cargar() {
    $("#error").hidden = true;
    $("#lista").setAttribute("aria-busy", "true");
    $("#contador").textContent = "Cargando catálogo…";
    var ctrl = window.AbortController ? new AbortController() : null;
    var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, 12000);
    fetch(INDICE, { cache: "no-store", signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .then(function (d) {
        if (!d || d.schema !== "mallas-cl/indice" || !Array.isArray(d.mallas)) throw new Error("Índice inválido");
        estado.datos = d;
        opciones();
        cifras();
        pintar();
      })
      .catch(function (e) {
        var offline = typeof navigator !== "undefined" && navigator.onLine === false;
        fallo(offline ? "Parece que no hay conexión. Cuando vuelvas a estar en línea, reintenta." : "El catálogo no respondió (" + (e && e.message ? e.message : "sin detalle") + ").");
      })
      .then(function () { clearTimeout(timer); });
  }

  function limpiar() {
    estado.q = "";
    estado.universidad = "";
    estado.carrera = "";
    $("#buscar").value = "";
    $("#universidad").value = "";
    $("#carrera").value = "";
    pintar();
  }

  function enlazar() {
    $("#buscar").addEventListener("input", function (e) {
      estado.q = e.target.value;
      pintar();
    });
    $("#universidad").addEventListener("change", function (e) {
      estado.universidad = e.target.value;
      opciones();
      pintar();
    });
    $("#carrera").addEventListener("change", function (e) {
      estado.carrera = e.target.value;
      pintar();
    });
    $("#orden").addEventListener("change", function (e) {
      estado.orden = e.target.value;
      pintar();
    });
    $("#limpiar").addEventListener("click", limpiar);
    $("#reintentar").addEventListener("click", cargar);
  }

  document.addEventListener("DOMContentLoaded", function () {
    enlazar();
    cargar();
  });
})();
