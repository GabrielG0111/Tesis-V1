# Configuración de la campaña. Copie este archivo como config.sh y complételo:
#   cp config.ejemplo.sh config.sh
# config.sh no se versiona, porque contiene los destinos y servicios reales.

# Interfaces del equipo de medición (vea «ip -br link»)
IF_WIFI="wlp2s0"
IF_CABLE="enp1s0"

# Destinos de referencia (Capítulo II, Sección 2.6.2)
DEST_INTERNO="10.0.0.10"           # equipo del laboratorio con «iperf3 -s», con autorización de su responsable
DEST_PUBLICO="iperf.ejemplo.net"   # servidor público principal
DEST_PUBLICO_RESERVA=""            # servidor público de reserva (opcional)
PUERTO_IPERF=5201

# Servicios para dig + curl: institucionales y externos (URL completas, https)
SERVICIOS=(
  "https://portal.ejemplo.edu.ec/"
  "https://aula.ejemplo.edu.ec/"
  "https://biblioteca.ejemplo.edu.ec/"
  "https://correo.ejemplo.edu.ec/"
  "https://www.ejemplo-externo.com/"
)

# Resolutor DNS: vacío = el que entrega DHCP en la interfaz de la sesión (resolvectl).
# No use 127.0.0.53: es la caché local del sistema, no el resolutor institucional.
RESOLUTOR=""

# Parámetros de la Tabla 10 (no cambiarlos durante la campaña)
FPING_SONDAS=1000
FPING_PERIODO_MS=60
TCP_REPETICIONES=3
TCP_DURACION=10
TCP_OMITIR=2
TCP_PAUSA=5
UDP_TASA="5M"
UDP_LONGITUD=1200
UDP_DURACION=60
CURL_REPETICIONES=5
MTR_CICLOS=30
CAPTURA_SNAPLEN=512

# Duraciones de los modos del piloto (segundos)
DUR_VERIFICAR=120
DUR_ESTABILIDAD=120
