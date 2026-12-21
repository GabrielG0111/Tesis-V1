import math

import numpy as np
import pandas as pd
import pytest

from analisis import capturas

CLI, SRV = "192.0.2.10", "198.51.100.5"


def paquete(t, de_cliente, seq=1, ack=1, largo=0, flags="A", hs="", sni="", **marcas):
    """Un paquete TCP ya leído de tshark, con los campos vacíos que no se indican."""
    f = {c: "" for c in capturas.CAMPOS}
    f.update({"frame.time_epoch": str(1000 + t / 1000), "tcp.stream": "0",
              "ip.src": CLI if de_cliente else SRV, "ip.dst": SRV if de_cliente else CLI,
              "tcp.srcport": "50000" if de_cliente else "443", "tcp.dstport": "443" if de_cliente else "50000",
              "tcp.seq": str(seq), "tcp.ack": str(ack), "tcp.len": str(largo), "tcp.flags.str": f"·······{flags}",
              "tls.handshake.type": hs, "tls.handshake.extensions_server_name": sni, "sesion_id": "20261201-100000"})
    f.update({f"tcp.analysis.{k}": v for k, v in marcas.items()})
    return f


def conexion(acuse_parcial_ms=None, extra=()):
    """SYN en 0, SYN-ACK en 50, ClientHello de dos segmentos en 52 y ServerHello en 110 ms."""
    p = [paquete(0, True, 0, 0, flags="··S·"), paquete(50, False, 0, 1, flags="A··S·"), paquete(50.1, True),
         paquete(52, True, 1, 1, 1400), paquete(52, True, 1401, 1, 174, hs="1", sni="lms.ejemplo")]
    if acuse_parcial_ms is not None:
        p.append(paquete(52 + acuse_parcial_ms, False, 1, 1401))
    p += [paquete(102, False, 1, 1575), paquete(110, False, 1, 1575, 2800, hs="2"), *extra]
    return pd.DataFrame(p)


def test_fases_de_una_conexion():
    c = capturas.conexiones(conexion()).iloc[0]
    assert c.host == "lms.ejemplo" and c.ip == SRV
    assert c.rtt_ms == pytest.approx(50, abs=0.01)
    assert c.hello_ms == pytest.approx(58, abs=0.01)          # ClientHello → ServerHello
    assert c.servidor_tls_ms == pytest.approx(8, abs=0.01)    # lo que excede una ida y vuelta
    assert c.confirmacion_ms == pytest.approx(50, abs=0.01)   # acuse del ClientHello completo
    assert math.isnan(c.acuse_parcial_ms) and not c.acuse_anticipado


def test_acuse_anticipado_es_el_que_llega_antes_de_media_ida_y_vuelta():
    c = capturas.conexiones(conexion(0.1)).iloc[0]
    assert c.acuse_parcial_ms == pytest.approx(0.1, abs=0.01) and c.acuse_anticipado
    # Un acuse parcial que tarda una ida y vuelta procede del servidor
    assert not capturas.conexiones(conexion(49.9)).iloc[0].acuse_anticipado


def test_rtt_usa_el_ultimo_syn_y_cuenta_la_repeticion():
    d = conexion()
    syn = paquete(-1000, True, 0, 0, flags="··S·")
    c = capturas.conexiones(pd.concat([pd.DataFrame([syn]), d], ignore_index=True)).iloc[0]
    assert c.rtt_ms == pytest.approx(50, abs=0.01) and c.syn_repetidos == 1


def test_cuenta_segmentos_y_no_tramas():
    # La tarjeta entrega varios segmentos en una sola trama: 2800 B son dos segmentos de 1400 B
    extra = [paquete(111, False, 2801, 1575, 1400, retransmission="1"),
             paquete(112, False, 4201, 1575, 2800, retransmission="1", spurious_retransmission="1"),
             paquete(113, False, 7001, 1575, 1000, out_of_order="1")]
    d = conexion(extra=extra)
    d.loc[1, "tcp.options.mss_val"] = "1400"
    c = capturas.conexiones(d).iloc[0]
    assert c.segmentos_srv == 2 + 1 + 2 + 1
    assert c.retransmitidos_srv == 1      # sin contar los dos redundantes
    assert c.redundantes_srv == 2 and c.desordenados_srv == 1


def test_sin_saludo_tls_no_hay_conexion():
    d = pd.DataFrame([paquete(0, True, 0, 0, flags="··S·"), paquete(50, False, 0, 1, flags="A··S·")])
    assert capturas.conexiones(d).empty


def test_servicio_por_nombre_y_direccion():
    tabla = {"sga.ejemplo|" + SRV: "SGA-I", "sga.ejemplo": "SGA-P", "lms.ejemplo": "LMS"}
    assert capturas.servicio("sga.ejemplo", SRV, tabla) == "SGA-I"
    assert capturas.servicio("sga.ejemplo", "203.0.113.9", tabla) == "SGA-P"
    with pytest.raises(KeyError, match="servicios"):
        capturas.servicio("otro.ejemplo", SRV, tabla)


def _web(n):
    return pd.DataFrame({"sesion_id": "s1", "servicio": "LMS", "codigo_http": "200", "hora": range(n),
                         "t_dns_ms": 2.0, "t_tcp_ms": 50.2, "t_tls_ms": 70.0, "t_espera_ms": 150.0,
                         "t_transferencia_ms": 100.0, "t_total_ms": 372.2, "bytes": 1000})


def _con(n):
    return pd.DataFrame({"sesion_id": "s1", "servicio": "LMS", "inicio": range(n), "rtt_ms": 50.0,
                         "servidor_tls_ms": 8.0})


def test_unir_web_empareja_en_orden_y_descarta_sesiones_desiguales():
    m = capturas.unir_web(_web(3), _con(3))
    assert len(m) == 3 and (m["rtt_ms"] == 50).all()
    assert capturas.unir_web(_web(3), _con(2)).empty


def test_atribucion_suma_el_total():
    m = capturas.atribuir(capturas.unir_web(_web(1), _con(1))).iloc[0]
    assert m.red_ms == pytest.approx(150)            # tres idas y vueltas: TCP, TLS y petición
    assert m.servidor_ms == pytest.approx(8 + 100)   # exceso en el saludo y en la espera
    assert m.transferencia_ms == pytest.approx(100)
    assert m.red_ms + m.servidor_ms + m.transferencia_ms + m.cliente_ms == pytest.approx(372.2)
    assert m.vueltas == pytest.approx(2)


def test_ventana_de_iperf3_frente_al_producto_por_retardo():
    ip = pd.DataFrame({"protocolo": ["TCP", "TCP", "UDP"], "modo": ["individual"] * 3,
                       "sentido": ["subida", "bajada", "subida"], "error": ["", "", ""],
                       "goodput_mbps": [80.0, 100.0, 1.0], "rtt_base_ms": [10.0, 10.0, 10.0],
                       "cwnd_max_kb": [300.0, np.nan, np.nan], "ventana_max_sistema_kb": [4096.0, 32768.0, np.nan]})
    v = capturas.ventana_subida(ip)
    assert v["pruebas"] == 1
    assert v["bdp_kb"] == pytest.approx(80e6 * 0.010 / 8 / 1000)
    assert v["cwnd_kb"] == 300 and v["razon"] == pytest.approx(300 / v["bdp_kb"])


def test_servicio_de_cada_prueba_web():
    tabla = {"sga.ejemplo|" + SRV: "SGA-I", "sga.ejemplo": "SGA-P", "lms.ejemplo": "LMS"}
    web = pd.DataFrame({"url": ["https://sga.ejemplo/login", "https://sga.ejemplo/login", "https://lms.ejemplo/x"],
                        "ip_forzada": [SRV, None, None], "ip_remota": ["", "203.0.113.9", "203.0.113.7"]})
    assert capturas.servicio_web(web, tabla).tolist() == ["SGA-I", "SGA-P", "LMS"]
