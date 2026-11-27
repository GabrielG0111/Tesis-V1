#!/usr/bin/env bash
# Componente B en el equipo fijo (Capítulo II): Wi-Fi con un adaptador USB en el
# mismo equipo que mide por cable. Este script prepara la red y el kit; después
# miden solos los temporizadores, con "medir.py --interfaz wifi" y
# "monitor.py --interfaz wifi", y guardan en ~/TFG/datos_wifi/.
#
# Uso (paso a paso en GUIA_WIFI_FIJO.md). Ejecútelo desde la carpeta del repositorio:
#   wifi_fijo.sh revisar      solo mira (no cambia nada): adaptador, conexión, rutas y kit
#   wifi_fijo.sh configurar   ajusta la conexión Wi-Fi para que no afecte al cable (pide la contraseña)
#   wifi_fijo.sh verificar    2 min de lecturas de iw: completa la Tabla 7
#   wifi_fijo.sh probar       5 min de prueba por Wi-Fi: comprueba que nada sale por el cable
#   wifi_fijo.sh instalar     copia la v1.6 a ~/TFG y activa los temporizadores Wi-Fi
#   wifi_fijo.sh estado       temporizadores y últimas mediciones por Wi-Fi
set -uo pipefail

AQUI=$(cd "$(dirname "$0")" && pwd)
TFG=${TFG:-$HOME/TFG}
DATOS_W="$TFG/datos_wifi"
UNIDADES=${UNIDADES:-$HOME/.config/systemd/user}
TABLA=200                       # tabla de rutas propia del Wi-Fi
LECTURA_S=${LECTURA_S:-120}     # duración de verificar (segundos)
SUDO=${SUDO-sudo}
# Huella de medir.py y monitor.py v1.5 (los que mide el equipo fijo desde el 26/11/2026)
SHA_V15_MEDIR=eaca2a04bb2f681c263c2069f0189bbf2dcdaaf6a30573f8435b4f7be3ac9df3
SHA_V15_MONITOR=76b3ceafbec145dd70a0801f80cd11cd0258db3d29742589ef66808eae146b71

msg()   { printf '\033[1;34m%s\033[0m\n' "$*"; }
bien()  { printf '  \033[1;32m✔\033[0m %s\n' "$*"; }
mal()   { printf '  \033[1;31m✘ %s\033[0m\n' "$*"; }
aviso() { printf '  \033[1;33m! %s\033[0m\n' "$*"; }
error() { printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2; exit 1; }

buscar() {  # buscar ARCHIVO: junto a este script o en el kit de campaña del repositorio
  local f
  for f in "$AQUI/$1" "$AQUI/../campana/scripts/$1"; do
    [ -f "$f" ] && { echo "$f"; return 0; }
  done
  return 1
}

interfaz_wifi() {
  if [ -n "${IF:-}" ]; then echo "$IF"; return 0; fi
  local d
  for d in /sys/class/net/*/wireless; do
    [ -e "$d" ] && { basename "$(dirname "$d")"; return 0; }
  done
  return 1
}

jcampo() {  # primer objeto de una lista JSON (salida de ip -j): valor de la clave $1
  python3 -c 'import json, sys
try:
    print(json.load(sys.stdin)[0].get(sys.argv[1]) or "")
except Exception:
    print("")' "$1"
}

direcciones() {  # direcciones IPv4 de una interfaz, como "IP/prefijo", una por línea
  ip -j -4 addr show dev "$1" 2>/dev/null | python3 -c 'import json, sys
try:
    for i in json.load(sys.stdin):
        for a in i.get("addr_info", []):
            print(a["local"] + "/" + str(a["prefixlen"]))
except Exception:
    pass'
}

interfaz_cable() {  # la de la ruta por defecto de la tabla principal que no es el Wi-Fi
  ip -j route show default 2>/dev/null | python3 -c 'import json, sys
try:
    print(next((r["dev"] for r in json.load(sys.stdin) if r.get("dev") != sys.argv[1]), ""))
except Exception:
    print("")' "$IFW"
}

bytes_de() {  # bytes recibidos + enviados por una interfaz desde que arrancó el equipo
  local d=/sys/class/net/$1/statistics
  echo $(( $(cat "$d/rx_bytes" 2>/dev/null || echo 0) + $(cat "$d/tx_bytes" 2>/dev/null || echo 0) ))
}

mb() { awk -v b="$1" 'BEGIN { printf "%.2f", b / 1e6 }'; }

rp_estricto() {  # filtro de ruta inversa estricto en el Wi-Fi: descartaría las respuestas (vale el mayor)
  local a i
  a=$(cat /proc/sys/net/ipv4/conf/all/rp_filter 2>/dev/null || echo 0)
  i=$(cat "/proc/sys/net/ipv4/conf/$IFW/rp_filter" 2>/dev/null || echo 0)
  [ "$((a > i ? a : i))" = 1 ]
}

en_franja() {  # ¿dentro de un bloque de medición (lunes a viernes, 07-12 o 14-19)?
  local h d
  h=$(date +%H | sed 's/^0//'); d=$(date +%u)
  [ "$d" -le 5 ] && { { [ "$h" -ge 7 ] && [ "$h" -lt 12 ]; } || { [ "$h" -ge 14 ] && [ "$h" -lt 19 ]; }; }
}

sesion_cable_en_curso() {  # el bloqueo de medir.py por cable está tomado
  [ -f "$TFG/datos/.bloqueo" ] && ! flock -n "$TFG/datos/.bloqueo" true
}

ejecutar_python() {  # dumpcap necesita el grupo wireshark; si la terminal aún no lo tiene, se usa sg
  if id -nG | grep -qw wireshark || ! getent group wireshark | grep -qw "$USER"; then
    python3 "$@"
  else
    local args; printf -v args '%q ' "$@"
    sg wireshark -c "python3 $args"
  fi
}

# ---------------------------------------------------------------- estado de la red
leer_red() {  # deja en variables el estado del Wi-Fi y de las rutas
  CONECTADO=0; CONFIGURADO=0; SSID=""; BSSID=""; SENAL=""; CON=""; WDIR=""; WIP=""
  GW_WIFI=""; DEV_NORMAL=""; DEV_ATADO=""; DEV_ORIGEN=""; CABLE=""; WIFI_EN_PRINCIPAL=0; REGLAS=0
  IFW=$(interfaz_wifi) || { IFW=""; return 1; }
  local link
  link=$(iw dev "$IFW" link 2>/dev/null)
  if grep -q "Connected to" <<<"$link"; then
    CONECTADO=1
    SSID=$(sed -n 's/^\s*SSID: //p' <<<"$link")
    BSSID=$(sed -n 's/^Connected to \([0-9a-fA-F:]*\).*/\1/p' <<<"$link")
    SENAL=$(sed -n 's/^\s*signal: //p' <<<"$link")
  fi
  CON=$(nmcli -g GENERAL.CONNECTION device show "$IFW" 2>/dev/null | head -n 1)
  WDIR=$(direcciones "$IFW" | head -n 1)
  WIP=${WDIR%/*}
  CABLE=$(interfaz_cable)
  DEV_NORMAL=$(ip -j route get 1.1.1.1 2>/dev/null | jcampo dev)
  DEV_ATADO=$(ip -j route get 1.1.1.1 oif "$IFW" 2>/dev/null | jcampo dev)
  GW_WIFI=$(ip -j route get 1.1.1.1 oif "$IFW" 2>/dev/null | jcampo gateway)
  [ -n "$WIP" ] && DEV_ORIGEN=$(ip -j route get 1.1.1.1 from "$WIP" 2>/dev/null | jcampo dev)
  ip -j route show default 2>/dev/null | grep -q "\"dev\":\"$IFW\"" && WIFI_EN_PRINCIPAL=1
  ip rule show 2>/dev/null | grep -q "lookup $TABLA" && REGLAS=1
  if [ $CONECTADO = 1 ] && [ $WIFI_EN_PRINCIPAL = 0 ] && [ $REGLAS = 1 ] && [ "$DEV_NORMAL" != "$IFW" ] \
     && [ "$DEV_ATADO" = "$IFW" ] && [ -n "$GW_WIFI" ] && [ "$DEV_ORIGEN" = "$IFW" ]; then
    CONFIGURADO=1
  fi
  return 0
}

informe_rutas() {  # lo que se comprueba en revisar y después de configurar
  if [ -n "$CABLE" ] && [ "$DEV_NORMAL" = "$CABLE" ]; then
    bien "el tráfico normal (componente A) sale por el cable ($CABLE)"
  elif [ "$DEV_NORMAL" = "$IFW" ]; then
    mal "¡el tráfico normal sale por el Wi-Fi! El componente A estaría midiendo el Wi-Fi. Ejecute ya: wifi_fijo.sh configurar"
  else
    aviso "no encuentro la ruta por cable (salida normal: ${DEV_NORMAL:-ninguna}). ¿Está conectado el cable?"
  fi
  if [ $WIFI_EN_PRINCIPAL = 1 ]; then
    aviso "el Wi-Fi tiene ruta por defecto en la tabla principal: si se cae el cable, el componente A saldría por Wi-Fi (configurar lo corrige)"
  fi
  if [ "$DEV_ATADO" = "$IFW" ] && [ -n "$GW_WIFI" ]; then
    bien "las pruebas atadas al Wi-Fi salen por $IFW (gateway $GW_WIFI)"
  else
    mal "las pruebas atadas al Wi-Fi no tienen ruta por $IFW"
  fi
  if [ $REGLAS = 1 ] && [ "$DEV_ORIGEN" = "$IFW" ]; then
    bien "las consultas DNS con la IP del Wi-Fi ($WIP) salen por $IFW"
  else
    aviso "falta la regla de origen: las consultas DNS de la sesión Wi-Fi saldrían por el cable (configurar la pone)"
  fi
  local dns6
  [ -n "$(resolvectl dns "$IFW" 2>/dev/null | cut -d: -f2- | tr -d ' ')" ] \
    && aviso "el sistema usa los DNS del Wi-Fi para todo el equipo (configurar lo quita)"
  dns6=$(ip -6 addr show dev "$IFW" scope global 2>/dev/null)
  [ -n "$dns6" ] && aviso "el Wi-Fi tiene IPv6: el cable podría usarlo para algunas páginas (configurar lo desactiva en el Wi-Fi)"
  if [ "$(cat /proc/sys/net/ipv4/ip_forward 2>/dev/null)" = 0 ]; then
    bien "el equipo no reenvía paquetes entre el cable y el Wi-Fi (ip_forward = 0)"
  else
    mal "el equipo reenvía paquetes entre redes (ip_forward = 1): conectado a dos redes así, haría de puente. Avise a Claude o a TI antes de seguir"
  fi
  if rp_estricto; then
    mal "filtro de ruta inversa estricto en $IFW: descartaría las respuestas que llegan por el Wi-Fi (configurar lo pasa a flexible)"
  fi
  if iw dev "$IFW" get power_save 2>/dev/null | grep -q "off"; then
    bien "ahorro de energía del Wi-Fi desactivado (criterio CV-1)"
  else
    aviso "el ahorro de energía del Wi-Fi está activo (configurar lo desactiva)"
  fi
}

# ---------------------------------------------------------------- revisar
revisar() {
  msg "1. Adaptador Wi-Fi"
  if ! leer_red; then
    mal "no encuentro una interfaz Wi-Fi. Compruebe que el adaptador está conectado (lsusb lo debe mostrar)."
    echo "    Si lsusb lo muestra pero aquí no aparece, Ubuntu no tiene su controlador."
    return 1
  fi
  local drv dir usb=""
  drv=$(basename "$(readlink -f "/sys/class/net/$IFW/device/driver" 2>/dev/null)" 2>/dev/null)
  dir=$(readlink -f "/sys/class/net/$IFW/device/.." 2>/dev/null)
  if [ -n "$dir" ] && [ -f "$dir/idVendor" ]; then
    usb="USB $(cat "$dir/idVendor"):$(cat "$dir/idProduct") $(cat "$dir/manufacturer" 2>/dev/null) $(cat "$dir/product" 2>/dev/null)"
  fi
  bien "interfaz $IFW · controlador ${drv:-?} · ${usb:-no es USB}"
  case "$drv" in
    mt76*|mt79*|mt7601u|ath9k_htc|rt2800usb|rtw88_*|rtw89_*|iwlwifi|ath1*k*)
      bien "el controlador viene con Linux (verificar dirá qué indicadores entrega)" ;;
    8812au|88XXau|8821cu|8188eu|88x2bu|rtl88*|8814au)
      aviso "controlador externo (no viene con Linux): suele no informar el ruido ni la ocupación del canal" ;;
  esac

  msg "2. Conexión"
  if [ $CONECTADO = 1 ]; then
    bien "conectado a «$SSID» (punto de acceso $BSSID, señal $SENAL), conexión «$CON», IP ${WDIR:-sin IPv4}"
  else
    aviso "el adaptador no está conectado a ninguna red Wi-Fi."
    echo "    Conéctelo desde el icono de red (mejor entre las 12:05 y las 13:55) y ejecute enseguida: wifi_fijo.sh configurar"
  fi

  if [ $CONECTADO = 1 ]; then
    msg "3. Rutas: el cable sigue siendo el camino normal"
    informe_rutas
  fi

  msg "4. Herramientas"
  if iperf3 --help 2>&1 | grep -q -- "--bind-dev"; then bien "iperf3 admite --bind-dev"; else mal "este iperf3 no admite --bind-dev"; fi
  if fping -h 2>&1 | grep -q -- "-I"; then bien "fping admite -I"; else mal "este fping no admite -I"; fi
  command -v iw >/dev/null && bien "iw instalado" || mal "falta iw: sudo apt install -y iw"
  python3 -c 'import tomllib' 2>/dev/null && bien "Python 3.11 o posterior" || mal "Python anterior a 3.11"

  msg "5. Kit en $TFG"
  local v
  v=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' "$TFG/medir.py" 2>/dev/null)
  [ -n "$v" ] && bien "medir.py instalado: versión $v" || aviso "no encuentro $TFG/medir.py"
  [ -f "$TFG/configuracion.toml" ] && bien "configuracion.toml presente" || mal "falta $TFG/configuracion.toml"
  systemctl --user is-active --quiet tfg-medicion.timer && bien "temporizadores del cable activos" \
    || aviso "el temporizador tfg-medicion (cable) no está activo"
  local inst=0
  systemctl --user is-enabled --quiet tfg-medicion-wifi.timer 2>/dev/null && inst=1
  [ $inst = 1 ] && bien "temporizadores Wi-Fi instalados" || echo "  · temporizadores Wi-Fi: todavía no instalados"

  echo
  if [ $CONECTADO = 0 ]; then msg "Siguiente paso: conectar el Wi-Fi y ejecutar  wifi_fijo.sh configurar"
  elif [ $CONFIGURADO = 0 ]; then msg "Siguiente paso: wifi_fijo.sh configurar"
  elif ! ls "$DATOS_W"/verificacion/*/verificacion.csv >/dev/null 2>&1; then msg "Siguiente paso: wifi_fijo.sh verificar"
  elif [ ! -f "$DATOS_W/.prueba_ok" ]; then msg "Siguiente paso: wifi_fijo.sh probar"
  elif [ $inst = 0 ]; then msg "Siguiente paso: wifi_fijo.sh instalar"
  else msg "Todo listo: el equipo mide por cable y por Wi-Fi. Para ver cómo va: wifi_fijo.sh estado"
  fi
}

# ---------------------------------------------------------------- configurar
configurar() {
  leer_red || error "No encuentro una interfaz Wi-Fi."
  [ $CONECTADO = 1 ] || error "Conecte primero el Wi-Fi desde el icono de red (la red que usan los estudiantes)."
  [ -n "$CON" ] || error "NetworkManager no tiene una conexión activa en $IFW."
  [ -n "$WDIR" ] || error "$IFW no tiene dirección IPv4 todavía. Espere unos segundos y repita."
  [ -n "$CABLE" ] || [ "$DEV_NORMAL" != "$IFW" ] || error "No veo la ruta por cable. Compruebe el cable antes de seguir."

  # Regla de origen: la subred del Wi-Fi, salvo que se solape con la del cable;
  # en ese caso, solo la IP del Wi-Fi (si el DHCP la cambia, hay que repetir configurar).
  local red origen solapa
  red=$(python3 -c 'import ipaddress, sys; print(ipaddress.ip_interface(sys.argv[1]).network)' "$WDIR")
  solapa=$(python3 -c 'import ipaddress, sys
w = ipaddress.ip_interface(sys.argv[1]).network
print("si" if any(w.overlaps(ipaddress.ip_interface(c).network) for c in sys.argv[2:]) else "no")' \
    "$WDIR" $(direcciones "${CABLE:-lo}"))
  origen=$red
  if [ "$solapa" = si ]; then
    origen="$WIP/32"
    aviso "la red Wi-Fi ($red) se solapa con la del cable: la regla usa solo la IP $WIP"
  fi
  local reglas="priority 100 from $origen table $TABLA, priority 101 oif $IFW table $TABLA"

  msg "Configurando la conexión «$CON» ($IFW). Pide la contraseña del equipo."
  echo "  - rutas del Wi-Fi en una tabla aparte ($TABLA): el tráfico normal sigue por el cable"
  echo "  - reglas: lo que sale con la IP del Wi-Fi o atado a $IFW usa esa tabla"
  echo "  - sin DNS del Wi-Fi para el resto del equipo, sin IPv6 en el Wi-Fi"
  echo "  - ahorro de energía desactivado y reconexión automática"
  $SUDO nmcli connection modify "$CON" \
    ipv4.route-table $TABLA ipv4.routing-rules "$reglas" ipv4.ignore-auto-dns yes \
    ipv6.method disabled 802-11-wireless.powersave 2 connection.autoconnect yes \
    || error "No se pudo guardar la configuración."
  # Aplicar ya, sin desconectar: solo los ajustes de IP (el ahorro de energía se aplica con iw).
  if ! $SUDO nmcli device modify "$IFW" ipv4.route-table $TABLA ipv4.routing-rules "$reglas" \
         ipv4.ignore-auto-dns yes ipv6.method disabled >/dev/null; then
    aviso "no se pudo aplicar en caliente; se reconecta el Wi-Fi"
    nmcli connection up "$CON" >/dev/null || error "Desconecte y vuelva a conectar el Wi-Fi desde el icono de red y ejecute: wifi_fijo.sh revisar"
  fi
  $SUDO iw dev "$IFW" set power_save off 2>/dev/null
  if rp_estricto; then  # las respuestas llegan por el Wi-Fi pero la ruta principal hacia Internet es el cable
    echo "net.ipv4.conf.$IFW.rp_filter = 2" | $SUDO tee /etc/sysctl.d/60-tfg-wifi.conf >/dev/null
    $SUDO sysctl -q -w "net.ipv4.conf.$IFW.rp_filter=2"
  fi
  sleep 4
  leer_red
  echo
  msg "Comprobación"
  informe_rutas
  echo
  if [ $CONFIGURADO = 1 ]; then
    msg "Listo. Siguiente paso: wifi_fijo.sh verificar"
  else
    error "La configuración no quedó bien. Copie esta salida y pásesela a Claude."
  fi
}

# ---------------------------------------------------------------- verificar
verificar() {
  leer_red || error "No encuentro una interfaz Wi-Fi."
  [ $CONECTADO = 1 ] || error "El Wi-Fi no está conectado."
  local m p dir
  m=$(buscar muestreo_iw.sh) || error "No encuentro muestreo_iw.sh: ejecute el script desde la carpeta del repositorio."
  p=$(buscar procesar.py) || error "No encuentro procesar.py: ejecute el script desde la carpeta del repositorio."
  dir="$DATOS_W/verificacion/$(date +%Y%m%d-%H%M)"
  mkdir -p "$dir"
  {
    echo "interfaz=$IFW"
    echo "controlador=$(basename "$(readlink -f "/sys/class/net/$IFW/device/driver")" 2>/dev/null)"
    local u; u=$(readlink -f "/sys/class/net/$IFW/device/..")
    [ -f "$u/idVendor" ] && echo "usb=$(cat "$u/idVendor"):$(cat "$u/idProduct") $(cat "$u/manufacturer" 2>/dev/null) $(cat "$u/product" 2>/dev/null)"
    echo "ssid=$SSID"; echo "bssid=$BSSID"
    echo "kernel=$(uname -r)"
    echo "sistema=$(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-}")"
    echo "equipo=$(cat /sys/class/dmi/id/sys_vendor /sys/class/dmi/id/product_name 2>/dev/null | tr '\n' ' ')"
  } > "$dir/adaptador.txt"
  cat "$dir/adaptador.txt"
  msg "Leyendo los indicadores de iw durante $LECTURA_S s"
  echo "  (con un ping suave al gateway del Wi-Fi, 5 por segundo, para que se muevan los contadores de tramas)"
  bash "$m" "$IFW" "$dir/iw.log" & local pid=$!
  local pid_ping=""
  if [ -n "$GW_WIFI" ]; then
    ping -q -I "$IFW" -i 0.2 -w "$LECTURA_S" "$GW_WIFI" > "$dir/ping.txt" 2>&1 & pid_ping=$!
  fi
  local i
  for ((i = LECTURA_S; i > 0; i -= 10)); do
    printf '\r  quedan %3d s ' "$i"; sleep $((i < 10 ? i : 10))
  done
  printf '\r                \r'
  kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
  [ -n "$pid_ping" ] && { kill "$pid_ping" 2>/dev/null; wait "$pid_ping" 2>/dev/null; }
  python3 "$p" verificar "$dir" || error "No se pudo procesar la lectura."
  echo
  msg "Guardado en $dir (verificacion.csv y adaptador.txt): con eso se completa la Tabla 7."
  msg "Siguiente paso: wifi_fijo.sh probar"
}

# ---------------------------------------------------------------- probar
probar() {
  leer_red || error "No encuentro una interfaz Wi-Fi."
  [ $CONFIGURADO = 1 ] || error "Falta configurar el Wi-Fi. Ejecute: wifi_fijo.sh revisar"
  [ -f "$TFG/configuracion.toml" ] || error "Falta $TFG/configuracion.toml."
  [ -f "$AQUI/medir.py" ] && grep -q '^VERSION = "1.6"' "$AQUI/medir.py" \
    || error "Ejecute el script desde la carpeta del repositorio actualizado (necesita medir.py 1.6)."
  if en_franja && [ -z "${FORZAR:-}" ]; then
    error "Son las $(date +%H:%M): el equipo está midiendo. Haga la prueba entre las 12:05 y las 13:55 o después de las 19:05."
  fi
  sesion_cable_en_curso && error "Hay una sesión por cable en curso. Espere a que termine (unos minutos)."
  systemctl --user is-active --quiet tfg-respaldo.service 2>/dev/null \
    && error "La copia a Google Drive está en curso y movería el contador del cable. Espere a que termine."

  local dir ok=1 w0 c0 w1 c1 dw dc
  dir="$DATOS_W/pruebas/$(date +%Y%m%d-%H%M)"
  mkdir -p "$dir"
  msg "Prueba por Wi-Fi (unos 5 min). Los datos van a $dir, aparte de los reales."

  msg "1/4 Monitoreo de 1 minuto por $IFW"
  w0=$(bytes_de "$IFW"); c0=$(bytes_de "$CABLE")
  python3 "$AQUI/monitor.py" --interfaz "$IFW" --duracion-min 1 --config "$TFG/configuracion.toml" \
    --datos "$dir" > "$dir/monitor.log" 2>&1
  tail -n 12 "$dir/monitor.log"

  msg "2/4 Sesión completa por $IFW, sin iperf3 (unos 3 min)"
  ejecutar_python "$AQUI/medir.py" --interfaz "$IFW" --sin-iperf3 --nota prueba \
    --config "$TFG/configuracion.toml" --datos "$dir" 2>&1 | tee "$dir/medir.log" | grep -E "^\[|ERROR|AVISO"
  w1=$(bytes_de "$IFW"); c1=$(bytes_de "$CABLE")
  dw=$((w1 - w0)); dc=$((c1 - c0))
  echo "  por el Wi-Fi pasaron $(mb $dw) MB; por el cable, $(mb $dc) MB"
  if [ $dw -gt 500000 ] && [ $dc -lt $((dw / 4 + 300000)) ]; then
    bien "las pruebas salieron por el Wi-Fi"
  else
    mal "por el cable pasó demasiado tráfico durante la prueba: puede que algo salga por el cable"; ok=0
  fi

  msg "3/4 iperf3 de 3 s por $IFW"
  local srv puerto rc=1
  srv=$(sed -n 's/^servidor_tcp *= *"\(.*\)"/\1/p' "$TFG/configuracion.toml" | head -n 1)
  w0=$(bytes_de "$IFW"); c0=$(bytes_de "$CABLE")
  for puerto in 5201 5202 5203 5204 5205; do
    iperf3 -c "$srv" -p "$puerto" --bind-dev "$IFW" -t 3 -R --connect-timeout 5000 > "$dir/iperf3.txt" 2>&1 && { rc=0; break; }
    sleep 3
  done
  w1=$(bytes_de "$IFW"); c1=$(bytes_de "$CABLE")
  dw=$((w1 - w0)); dc=$((c1 - c0))
  if [ $rc = 0 ]; then
    echo "  $(grep -E "receiver" "$dir/iperf3.txt" | tail -n 1 | awk '{print $7, $8}') · por el Wi-Fi $(mb $dw) MB, por el cable $(mb $dc) MB"
    if [ $dw -gt 250000 ] && [ $dc -lt $((dw / 10 + 300000)) ]; then bien "iperf3 salió por el Wi-Fi"
    else mal "iperf3 parece no haber salido por el Wi-Fi"; ok=0; fi
  else
    aviso "el servidor $srv no respondió en los puertos 5201-5205 (puede estar ocupado). Repita probar más tarde."; ok=0
  fi

  msg "4/4 ¿La red Wi-Fi pide iniciar sesión en una página?"
  local r
  r=$(curl --interface "if!$IFW" -s -o /dev/null -m 10 -w '%{http_code} %{redirect_url}' http://connectivity-check.ubuntu.com/ 2>/dev/null)
  case "$r" in
    204*) bien "no: hay salida directa a Internet" ;;
    3*) aviso "sí (redirige a ${r#* }): las mediciones fallarán cuando caduque ese inicio de sesión. Avise a Claude"; ok=0 ;;
    *) aviso "no se pudo comprobar (respuesta: ${r:-ninguna})" ;;
  esac

  echo
  python3 - "$dir" <<'EOF'
import csv, sys
from pathlib import Path
d = Path(sys.argv[1])
def filas(n):
    p = d / n
    return list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() else []
w = filas("monitoreo_wifi.csv")
if w:
    f = w[-1]
    print(f"Wi-Fi: RSSI {f['rssi_mediana_dbm']} dBm · SNR {f['snr_db'] or '—'} dB · MCS {f['mcs_moda'] or '—'} · "
          f"reintentos {f['reintentos_pct'] or '—'} % · ocupación {f['ocupacion_canal_pct'] or '—'} % · "
          f"ahorro de energía {f['ahorro_energia'] or '—'}")
for f in filas("monitoreo_bloques.csv"):
    print(f"  {f['destino'][:32]:<32} pérdida {float(f['perdida_pct'] or 0):5.1f} %  media {f['rtt_media_ms'] or '—'} ms")
s = filas("sesiones.csv")
if s:
    print("Sesión:", "sin advertencias" if not s[-1]["advertencias"] else s[-1]["advertencias"])
    if s[-1]["pasos_con_error"]:
        print("Pasos con error:", s[-1]["pasos_con_error"])
EOF
  echo
  if [ $ok = 1 ]; then
    date -Iseconds > "$DATOS_W/.prueba_ok"
    msg "Prueba superada. Siguiente paso: wifi_fijo.sh instalar"
  else
    error "La prueba no salió bien. Copie esta salida y pásesela a Claude."
  fi
}

# ---------------------------------------------------------------- instalar
instalar() {
  leer_red || error "No encuentro una interfaz Wi-Fi."
  [ $CONFIGURADO = 1 ] || error "Falta configurar el Wi-Fi. Ejecute: wifi_fijo.sh revisar"
  [ -f "$DATOS_W/.prueba_ok" ] || [ -n "${FORZAR:-}" ] || error "Primero ejecute: wifi_fijo.sh probar"
  [ -d "$AQUI/systemd" ] && grep -q '^VERSION = "1.6"' "$AQUI/medir.py" \
    || error "Ejecute el script desde la carpeta del repositorio actualizado."
  sesion_cable_en_curso && error "Hay una sesión por cable en curso. Espere a que termine (unos minutos)."
  [ "$(cat /proc/sys/net/ipv4/ip_forward 2>/dev/null)" = 0 ] || [ -n "${FORZAR:-}" ] \
    || error "El equipo reenvía paquetes entre redes (ip_forward = 1). Conectado al cable y al Wi-Fi haría de puente: consúltelo con TI o con Claude antes de instalar."

  local f sha esperado cambios=()
  for f in medir.py monitor.py; do
    [ -f "$TFG/$f" ] || continue
    sha=$(sha256sum "$TFG/$f" | cut -d' ' -f1)
    [ $f = medir.py ] && esperado=$SHA_V15_MEDIR || esperado=$SHA_V15_MONITOR
    if [ "$sha" != "$esperado" ] && ! cmp -s "$TFG/$f" "$AQUI/$f"; then cambios+=("$f"); fi
  done
  if [ ${#cambios[@]} -gt 0 ]; then
    aviso "estos archivos de $TFG tienen cambios que no están en el repositorio: ${cambios[*]}"
    echo "    Si los cambió Claude en este equipo, conviene subirlos antes. Se guardará una copia igualmente."
    read -r -p "  ¿Reemplazarlos por la versión 1.6? (s/N) " r
    [[ "$r" =~ ^[sS] ]] || error "Cancelado. No se cambió nada."
  fi

  local resp="$TFG/respaldos/kit-$(date +%Y%m%d-%H%M)"
  mkdir -p "$resp"
  for f in medir.py monitor.py wifi_fijo.sh; do [ -f "$TFG/$f" ] && cp -p "$TFG/$f" "$resp/"; done
  for f in medir.py monitor.py wifi_fijo.sh LEEME_WIFI.txt; do  # copia y renombra: nunca queda un archivo a medias
    cp "$AQUI/$f" "$TFG/.$f.nuevo" && mv -f "$TFG/.$f.nuevo" "$TFG/$f" || error "No se pudo copiar $f."
  done
  chmod +x "$TFG/wifi_fijo.sh"
  bien "kit 1.6 copiado a $TFG (la versión anterior quedó en $resp)"

  mkdir -p "$UNIDADES"
  cp "$AQUI"/systemd/tfg-*wifi*.service "$AQUI"/systemd/tfg-*wifi*.timer "$UNIDADES"/ || error "No se pudieron copiar los temporizadores."
  systemctl --user daemon-reload
  systemctl --user enable --now tfg-medicion-wifi.timer tfg-monitoreo-wifi.timer tfg-monitoreo-wifi-reanudar.timer \
    || error "No se pudieron activar los temporizadores."
  bien "temporizadores Wi-Fi activados"
  if en_franja; then  # dentro de un bloque: el monitoreo Wi-Fi empieza ya hasta el final del bloque
    systemctl --user start --no-block tfg-monitoreo-wifi-reanudar.service
    bien "estamos dentro de un bloque: el monitoreo Wi-Fi empieza ahora hasta el final del bloque"
  fi
  echo
  echo "Programación de lunes a viernes:"
  echo "  cable: sesión a las en punto (07:00-12:00 y 14:00-19:00), iperf3 a las 07, 10, 14 y 17 h"
  echo "  Wi-Fi: sesión a la media hora (07:30-11:30 y 14:30-18:30), iperf3 a las 07:30, 10:30, 14:30 y 17:30"
  echo "  los dos: monitoreo continuo de 07:00 a 12:00 y de 14:00 a 19:00"
  echo
  systemctl --user list-timers 'tfg-*' --no-pager
  echo
  msg "Listo. Los datos Wi-Fi quedan en $DATOS_W y se copian a Google Drive con los del cable."
}

# ---------------------------------------------------------------- estado
estado() {
  systemctl --user list-timers 'tfg-*' --no-pager
  echo
  if [ -f "$DATOS_W/sesiones.csv" ]; then
    msg "Últimas sesiones por Wi-Fi"
    python3 - "$DATOS_W" <<'EOF'
import csv, sys
from pathlib import Path
d = Path(sys.argv[1])
for f in list(csv.DictReader(open(d / "sesiones.csv", encoding="utf-8")))[-5:]:
    print(f"  {f['sesion_id']}  {f['nota']:<10} {f['advertencias'] or 'sin advertencias'}"
          + (f"  | errores: {f['pasos_con_error'][:80]}" if f["pasos_con_error"] else ""))
p = d / "monitoreo_wifi.csv"
if p.exists():
    f = list(csv.DictReader(open(p, encoding="utf-8")))[-1]
    print(f"Último intervalo Wi-Fi ({f['inicio_intervalo']}): RSSI {f['rssi_mediana_dbm']} dBm · "
          f"reintentos {f['reintentos_pct'] or '—'} % · ocupación {f['ocupacion_canal_pct'] or '—'} % · "
          f"ahorro {f['ahorro_energia'] or '—'} {f['error']}")
EOF
  else
    echo "Todavía no hay sesiones por Wi-Fi en $DATOS_W."
  fi
  echo
  journalctl --user -u tfg-medicion-wifi.service -u tfg-monitoreo-wifi.service -n 8 --no-pager 2>/dev/null
}

case "${1:-}" in
  revisar)    revisar ;;
  configurar) configurar ;;
  verificar)  verificar ;;
  probar)     probar ;;
  instalar)   instalar ;;
  estado)     estado ;;
  *) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
