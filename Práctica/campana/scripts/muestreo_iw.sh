#!/usr/bin/env bash
# Muestrea cada segundo los indicadores inalámbricos que expone el controlador (Tabla 7).
# Uso: muestreo_iw.sh INTERFAZ ARCHIVO
# Cada bloque empieza con «### <tiempo Unix>» y contiene link, station dump,
# survey dump, info y el estado del ahorro de energía. Se detiene con SIGTERM.
IF="$1"; OUT="$2"
# Punto decimal: con un idioma como es_ES, awk escribe «0,93» y sleep lo rechaza,
# así que el bucle no espera y muestrea cada ~0,09 s con la CPU ocupada.
export LC_ALL=C
trap 'exit 0' TERM INT
while true; do
  inicio=$(date +%s.%N)
  {
    printf '### %s\n' "$inicio"
    iw dev "$IF" link
    iw dev "$IF" station dump
    iw dev "$IF" survey dump
    iw dev "$IF" info
    iw dev "$IF" get power_save
  } >> "$OUT" 2>&1
  # periodo de 1 s, descontando lo que tardaron las consultas
  resto=$(awk -v a="$inicio" -v b="$(date +%s.%N)" 'BEGIN { r = 1 - (b - a); if (r < 0.05) r = 0.05; print r }')
  sleep "$resto" & wait $!
done
