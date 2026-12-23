/* Presentación web de la tesis: navegación, animaciones (GSAP), notas e impresión. */
(function () {
  'use strict';

  const hayGSAP = typeof window.gsap !== 'undefined';
  const params = new URLSearchParams(location.search);
  const imprimir = params.has('imprimir');
  const body = document.body;
  const escenario = document.getElementById('escenario');
  const marco = escenario.parentElement;
  const diapos = Array.from(document.querySelectorAll('.diapo'));
  const total = diapos.length;
  const contador = document.getElementById('contador');
  const pie = document.getElementById('pie');
  const pieTexto = pie.firstElementChild;
  const progreso = document.getElementById('progreso');
  const btnAnt = document.getElementById('btnAnterior');
  const btnSig = document.getElementById('btnSiguiente');
  const capitulo = document.getElementById('capitulo');

  /* ---------- Cifras del análisis (js/cifras.js, generado) ---------- */
  const CIFRAS = window.CIFRAS || {};
  function cifra(nombre) { return nombre in CIFRAS ? CIFRAS[nombre] : '–'; }
  function valor(nombre) { return parseFloat(cifra(nombre).replace(/\s/g, '').replace('−', '-').replace(',', '.')) || 0; }
  function pct(nombre, tope) { return Math.max(0, Math.min(100, 100 * valor(nombre) / tope)); }
  document.querySelectorAll('[data-c]').forEach(function (el) {
    const v = cifra(el.dataset.c);
    if (el.dataset.in === 'contar') {
      el.dataset.hasta = valor(el.dataset.c);
      el.dataset.dec = (v.split(',')[1] || '').length;
    }
    el.textContent = (el.dataset.prefijo || '') + v + (el.dataset.sufijo || '');
  });
  /* data-ancho: barra desde cero · data-rango: barra entre dos cifras · data-pos: punto en un eje de −1 a 1 */
  document.querySelectorAll('[data-ancho]').forEach(function (el) { el.style.width = pct(el.dataset.ancho, Number(el.dataset.tope)) + '%'; });
  document.querySelectorAll('[data-rango]').forEach(function (el) {
    const r = el.dataset.rango.split(' '), tope = Number(el.dataset.tope), ini = pct(r[0], tope);
    el.style.left = ini + '%';
    el.style.width = (pct(r[1], tope) - ini) + '%';
  });
  document.querySelectorAll('[data-pos]').forEach(function (el) { el.style.left = 50 * (1 + valor(el.dataset.pos)) + '%'; });

  const PIE_GENERAL = 'Josué Gabriel Godoy Apolo · Desempeño extremo a extremo de la red de una IES';
  const PIES = {
    'campana': 'Campaña por cable, 01/12 al ' + cifra('FechaCorteCableCorta'),
    'retardo': 'Monitoreo por cable, 01/12 al ' + cifra('FechaCorteCableCorta') + ', sin las sondas a ±5 s de iperf3',
    'capacidad': cifra('GoodputPruebas') + ' sesiones con iperf3 (10 y 17 h) y ' + cifra('RutaSesiones') + ' con mtr, 01/12 al ' + cifra('FechaCorteCableCorta') + ' · medianas',
    'capturas': cifra('CapConexiones') + ' conexiones por cable y ' + cifra('CapConexionesWifi') + ' por Wi-Fi, 01/12 al ' + cifra('FechaCorteCorta') + ' · medianas por cable',
    'wifi': cifra('VisitasValidas') + ' visitas válidas y prueba de control del ' + cifra('ControlCableFecha') + ' · datos al ' + cifra('FechaCorteCorta'),
    'correlacion': cifra('CorrN') + ' visitas válidas al ' + cifra('FechaCorteCorta') + ' · Spearman, p ajustado con Holm sobre diez pares',
    'piloto-b': 'Piloto del componente B, 30/11/2026 · RSSI mediana en reposo, 2 min por espacio'
  };
  const SIN_PIE = ['portada', 'preguntas'];

  /* ---------- Matriz del estado del arte (Capítulo I) ---------- */
  const MATRIZ = [
    ['Zhang et al., 2002', 'nsnnnn'], ['Kotz y Essien, 2005', 'nmnnmn'], ['Luckie y Stasiewicz, 2010', 'smnnnn'],
    ['Sundaresan et al., 2013', 'snsnnn'], ['Sui et al., 2016', 'snnsmn'], ['Pei et al., 2016', 'nsmsmm'],
    ['Moreno-Arteaga et al., 2023', 'snnsmm'], ['Cari Quispe, 2025', 'nnnnsm'], ['Toledo y Ríos, 2026', 'smnnnn'],
    ['Este trabajo', 'eeeeee']
  ];
  const CLASE = { s: 'si', m: 'medio', n: 'no', e: 'este' };
  const matriz = document.getElementById('matriz');
  if (matriz) {
    matriz.innerHTML = MATRIZ.map(function (f) {
      const este = f[0] === 'Este trabajo';
      const estilo = este
        ? 'margin-top:8px; padding:9px 0; background:var(--naranja-claro); border-radius:12px;'
        : 'padding:6px 0; border-bottom:1px solid var(--lila-borde);';
      const nombre = este
        ? '<p class="palabra" style="justify-self:start; padding-left:16px; color:var(--naranja); font-size:28px;">Este trabajo</p>'
        : '<p class="clave" style="justify-self:start; color:var(--tinta);">' + f[0] + '</p>';
      const puntos = f[1].split('').map(function (c) { return '<span class="punto ' + CLASE[c] + '"></span>'; }).join('');
      return '<div data-in="fila" style="display:grid; grid-template-columns:420px repeat(6, 1fr); align-items:center; justify-items:center; ' + estilo + '">' + nombre + puntos + '</div>';
    }).join('');
  }

  /* ---------- Utilidades ---------- */
  function formato(v, dec) {
    let s = Number(v).toFixed(dec);
    let partes = s.split('.');
    let ent = partes[0];
    if (ent.length >= 5) ent = ent.replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
    return partes.length > 1 ? ent + ',' + partes[1] : ent;
  }
  function textoContado(el, v) {
    const dec = Number(el.dataset.dec || 0);
    return (el.dataset.prefijo || '') + formato(v, dec) + (el.dataset.sufijo || '');
  }
  function notasDe(d) { const a = d.querySelector('.notas'); return a ? a.textContent.trim() : ''; }

  /* ---------- Modo impresión: todas las diapositivas, sin animación ---------- */
  if (imprimir) {
    body.classList.add('imprimir');
    const ambiente = document.getElementById('ambiente');
    diapos.forEach(function (d, i) {
      const pagina = document.createElement('div');
      pagina.className = 'pagina';
      pagina.appendChild(ambiente.cloneNode(true));
      d.classList.add('activa');
      pagina.appendChild(d);
      if (SIN_PIE.indexOf(d.id) < 0) {
        const p = pie.cloneNode(true);
        p.removeAttribute('id');
        p.firstElementChild.textContent = PIES[d.id] || PIE_GENERAL;
        p.lastElementChild.textContent = (i + 1) + ' / ' + total;
        pagina.appendChild(p);
      }
      marco.appendChild(pagina);
    });
    return;
  }

  /* ---------- Escala del escenario ---------- */
  function ajustar() {
    const sinHud = body.classList.contains('sin-hud') || body.classList.contains('pantalla-completa');
    const alto = window.innerHeight - (sinHud ? 0 : 52);
    const s = Math.min(window.innerWidth / 1920, alto / 1080);
    escenario.style.transform = 'translate(-50%, -50%) scale(' + s + ')';
  }
  window.addEventListener('resize', ajustar);
  ajustar();

  /* ---------- Movimiento ---------- */
  let quieto = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (quieto) body.classList.add('quieto');
  let tlEntrada = null;
  let bucles = [];

  function detenerBucles() { bucles.forEach(function (t) { t.kill(); }); bucles = []; }

  function estadoFinal(d) {
    d.querySelectorAll('[data-in]').forEach(function (el) {
      if (hayGSAP) gsap.set(el, { clearProps: 'opacity,visibility,transform,strokeDasharray,strokeDashoffset' });
      if (el.dataset.in === 'contar') el.textContent = textoContado(el, Number(el.dataset.hasta));
      if (el.dataset.in === 'fila' && hayGSAP) gsap.set(el.querySelectorAll('.punto'), { clearProps: 'transform,opacity' });
    });
    d.querySelectorAll('.paquete').forEach(function (p) { if (hayGSAP) gsap.set(p, { autoAlpha: 0 }); });
  }

  function cascada(d) {
    const els = Array.from(d.querySelectorAll('[data-in]'));
    const paso = Math.min(0.085, 1.5 / Math.max(els.length, 1));
    const tl = gsap.timeline();
    els.forEach(function (el, i) {
      const t = 0.05 + i * paso;
      const tipo = el.dataset.in;
      if (tipo === 'izq' || tipo === 'der') {
        tl.fromTo(el, { autoAlpha: 0, x: tipo === 'izq' ? -60 : 60 }, { autoAlpha: 1, x: 0, duration: 0.6, ease: 'power3.out' }, t);
      } else if (tipo === 'pop') {
        tl.fromTo(el, { autoAlpha: 0, scale: 0.6 }, { autoAlpha: 1, scale: 1, duration: 0.55, ease: 'back.out(1.8)' }, t);
      } else if (tipo === 'caer') {
        tl.fromTo(el, { autoAlpha: 0, y: -70 }, { autoAlpha: 1, y: 0, duration: 0.8, ease: 'bounce.out' }, t + 0.2);
      } else if (tipo === 'barra') {
        tl.fromTo(el, { scaleX: 0, transformOrigin: 'left center' }, { scaleX: 1, duration: 0.85, ease: 'power2.out' }, t + 0.1);
      } else if (tipo === 'dibujar') {
        if (el.getAttribute('stroke-dasharray')) {
          tl.fromTo(el, { autoAlpha: 0, scaleY: 0, transformOrigin: '50% 0%' }, { autoAlpha: 1, scaleY: 1, duration: 0.7, ease: 'power2.out' }, t);
        } else {
          const largo = el.getTotalLength ? el.getTotalLength() : 200;
          tl.fromTo(el, { strokeDasharray: largo + ' ' + largo, strokeDashoffset: largo }, { strokeDashoffset: 0, duration: 0.6, ease: 'power2.inOut' }, t);
        }
      } else if (tipo === 'contar') {
        const obj = { v: 0 };
        const hasta = Number(el.dataset.hasta);
        el.textContent = textoContado(el, 0);
        tl.to(obj, { v: hasta, duration: 1.2, ease: 'power2.out', onUpdate: function () { el.textContent = textoContado(el, obj.v); } }, t + 0.15);
      } else if (tipo === 'fila') {
        tl.fromTo(el, { autoAlpha: 0, x: -24 }, { autoAlpha: 1, x: 0, duration: 0.45, ease: 'power2.out' }, t);
        tl.fromTo(el.querySelectorAll('.punto'), { scale: 0 }, { scale: 1, duration: 0.35, ease: 'back.out(2)', stagger: 0.05 }, t + 0.1);
      } else {
        tl.fromTo(el, { autoAlpha: 0, y: 32 }, { autoAlpha: 1, y: 0, duration: 0.6, ease: 'power3.out' }, t);
      }
    });
    return tl;
  }

  function iniciarBucles(d) {
    if (!hayGSAP || quieto) return;
    d.querySelectorAll('.paquete').forEach(function (p) {
      const r = (p.dataset.ruta || '0,0,60,0').split(',').map(Number);
      const tl = gsap.timeline({ repeat: -1, repeatDelay: 0.6, delay: 1.2 + Number(p.dataset.retraso || 0) });
      tl.fromTo(p, { x: r[0], y: r[1], autoAlpha: 0 }, { x: r[0] + (r[2] - r[0]) * 0.15, autoAlpha: 1, duration: 0.25, ease: 'none' })
        .to(p, { x: r[0] + (r[2] - r[0]) * 0.85, duration: 0.9, ease: 'none' })
        .to(p, { x: r[2], autoAlpha: 0, duration: 0.25, ease: 'none' });
      bucles.push(tl);
    });
  }

  /* ---------- Navegación ---------- */
  let actual = Math.min(Math.max((Number(params.get('d') || params.get('slide')) || 1) - 1, 0), total - 1);
  let ocupado = false;

  function actualizarInterfaz() {
    const d = diapos[actual];
    contador.textContent = (actual + 1) + ' / ' + total;
    pie.style.display = SIN_PIE.indexOf(d.id) >= 0 ? 'none' : 'flex';
    pieTexto.textContent = PIES[d.id] || PIE_GENERAL;
    progreso.style.width = ((actual + 1) / total * 100) + '%';
    btnAnt.disabled = actual === 0;
    btnSig.disabled = actual === total - 1;
    try { history.replaceState(null, '', '?d=' + (actual + 1)); } catch (e) { /* file:// puede negarlo */ }
    actualizarPresentador();
  }

  function mostrar(d, conCascada) {
    diapos.forEach(function (x) { if (x !== d) x.classList.remove('activa'); });
    d.classList.add('activa');
    if (!hayGSAP) return;
    if (tlEntrada) { tlEntrada.kill(); tlEntrada = null; }
    detenerBucles();
    estadoFinal(d);
    gsap.set(d, { autoAlpha: 1, x: 0 });
    if (conCascada && !quieto) tlEntrada = cascada(d);
    iniciarBucles(d);
  }

  function irA(i) {
    if (i < 0 || i >= total || i === actual || ocupado) return;
    const sale = diapos[actual];
    const entra = diapos[i];
    const avanza = i > actual;
    actual = i;
    actualizarInterfaz();
    if (!hayGSAP || quieto) { mostrar(entra, false); return; }
    ocupado = true;
    if (tlEntrada) { tlEntrada.kill(); tlEntrada = null; }
    detenerBucles();
    const conCapitulo = avanza && entra.dataset.cap;
    const tl = gsap.timeline({ onComplete: function () { ocupado = false; } });
    tl.to(sale, { autoAlpha: 0, x: avanza ? -70 : 70, duration: 0.35, ease: 'power2.in' });
    tl.add(function () { sale.classList.remove('activa'); gsap.set(sale, { clearProps: 'opacity,visibility,transform' }); });
    if (conCapitulo) {
      document.getElementById('capNum').textContent = entra.dataset.cap;
      document.getElementById('capNombre').textContent = entra.dataset.capNombre;
      document.getElementById('capDesc').textContent = entra.dataset.capDesc || '';
      tl.set(capitulo, { visibility: 'visible', clipPath: 'inset(0% 100% 0% 0%)' });
      tl.to(capitulo, { clipPath: 'inset(0% 0% 0% 0%)', duration: 0.55, ease: 'power3.inOut' });
      tl.fromTo('#capNum', { y: 50, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, ease: 'power3.out' }, '-=0.2');
      tl.fromTo('#capNombre', { y: 40, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, ease: 'power3.out' }, '-=0.35');
      tl.fromTo('#capDesc', { y: 30, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.5, ease: 'power3.out' }, '-=0.35');
      tl.fromTo('#capRaya', { scaleX: 0 }, { scaleX: 1, duration: 0.5, ease: 'power2.out' }, '-=0.3');
      tl.add(function () { mostrar(entra, false); gsap.set(entra, { autoAlpha: 0 }); }, '+=0.55');
      tl.to(capitulo, { clipPath: 'inset(0% 0% 0% 100%)', duration: 0.55, ease: 'power3.inOut' });
      tl.set(capitulo, { visibility: 'hidden' });
      tl.add(function () { gsap.set(entra, { autoAlpha: 1 }); tlEntrada = cascada(entra); }, '-=0.45');
    } else {
      tl.add(function () {
        mostrar(entra, false);
        gsap.fromTo(entra, { autoAlpha: 0, x: avanza ? 70 : -70 }, { autoAlpha: 1, x: 0, duration: 0.4, ease: 'power2.out' });
        if (avanza) tlEntrada = cascada(entra);
      });
    }
  }
  function siguiente() { irA(actual + 1); }
  function anterior() { irA(actual - 1); }

  btnSig.addEventListener('click', siguiente);
  btnAnt.addEventListener('click', anterior);

  /* ---------- Teclado y gestos ---------- */
  document.addEventListener('keydown', function (e) {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    const k = e.key;
    if (k === 'ArrowRight' || k === 'PageDown' || k === ' ' || k === 'Enter') { if (k === ' ' && e.target.tagName === 'BUTTON') return; e.preventDefault(); siguiente(); }
    else if (k === 'ArrowLeft' || k === 'PageUp' || k === 'Backspace') { e.preventDefault(); anterior(); }
    else if (k === 'Home') irA(0);
    else if (k === 'End') irA(total - 1);
    else if (k === 'f' || k === 'F') pantallaCompleta();
    else if (k === 'p' || k === 'P') alternarPresentador();
    else if (k === 'm' || k === 'M') alternarMovimiento();
    else if (k === 'h' || k === 'H') { body.classList.toggle('sin-hud'); ajustar(); }
    else if (k === '?') alternarAyuda();
    else if (k === 'Escape') { body.classList.remove('con-ayuda', 'con-presentador'); marcarBotones(); }
  });
  let toqueX = null;
  escenario.addEventListener('touchstart', function (e) { toqueX = e.touches[0].clientX; }, { passive: true });
  escenario.addEventListener('touchend', function (e) {
    if (toqueX === null) return;
    const dx = e.changedTouches[0].clientX - toqueX;
    if (Math.abs(dx) > 50) { if (dx < 0) siguiente(); else anterior(); }
    toqueX = null;
  });

  /* ---------- Barra superior ---------- */
  const btnPresentador = document.getElementById('btnPresentador');
  const btnMovimiento = document.getElementById('btnMovimiento');
  const btnAyuda = document.getElementById('btnAyuda');
  function marcarBotones() {
    btnPresentador.setAttribute('aria-pressed', String(body.classList.contains('con-presentador')));
    btnMovimiento.setAttribute('aria-pressed', String(quieto));
    btnAyuda.setAttribute('aria-pressed', String(body.classList.contains('con-ayuda')));
  }
  function alternarPresentador() { body.classList.toggle('con-presentador'); marcarBotones(); actualizarPresentador(); }
  function alternarAyuda() { body.classList.toggle('con-ayuda'); marcarBotones(); }
  function alternarMovimiento() {
    quieto = !quieto;
    body.classList.toggle('quieto', quieto);
    if (quieto) { if (tlEntrada) tlEntrada.progress(1); detenerBucles(); estadoFinal(diapos[actual]); }
    else iniciarBucles(diapos[actual]);
    marcarBotones();
  }
  function pantallaCompleta() {
    if (!document.fullscreenElement) { document.documentElement.requestFullscreen && document.documentElement.requestFullscreen().catch(function () {}); }
    else { document.exitFullscreen && document.exitFullscreen(); }
  }
  document.addEventListener('fullscreenchange', function () { body.classList.toggle('pantalla-completa', Boolean(document.fullscreenElement)); setTimeout(ajustar, 50); setTimeout(ajustar, 400); });
  btnPresentador.addEventListener('click', alternarPresentador);
  btnMovimiento.addEventListener('click', alternarMovimiento);
  btnAyuda.addEventListener('click', alternarAyuda);
  document.getElementById('btnPantalla').addEventListener('click', pantallaCompleta);

  /* ---------- Notas y cronómetro ---------- */
  let inicio = Date.now();
  const reloj = document.getElementById('reloj');
  function actualizarPresentador() {
    if (!body.classList.contains('con-presentador')) return;
    const d = diapos[actual];
    document.getElementById('presActual').textContent = (actual + 1) + ' / ' + total + ' · ' + (d.dataset.titulo || '');
    document.getElementById('presNotas').textContent = notasDe(d);
    const s = diapos[actual + 1];
    document.getElementById('presSiguiente').textContent = s ? (actual + 2) + ' · ' + (s.dataset.titulo || '') : 'Fin de la presentación';
  }
  setInterval(function () {
    const seg = Math.floor((Date.now() - inicio) / 1000);
    reloj.textContent = String(Math.floor(seg / 60)).padStart(2, '0') + ':' + String(seg % 60).padStart(2, '0');
  }, 500);
  document.getElementById('btnReloj').addEventListener('click', function () { inicio = Date.now(); });
  document.getElementById('btnPresAnt').addEventListener('click', anterior);
  document.getElementById('btnPresSig').addEventListener('click', siguiente);

  /* ---------- Arranque ---------- */
  marcarBotones();
  actualizarInterfaz();
  mostrar(diapos[actual], true);
})();
