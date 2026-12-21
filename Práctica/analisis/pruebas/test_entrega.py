"""Pruebas de la entrega de datos al Tema 2."""
import numpy as np
import pandas as pd
import pytest

import entrega_tema2 as entrega
from analisis.cargar import ZONA


def test_jitter_usa_solo_sondas_consecutivas_recibidas_del_mismo_bloque():
    h = pd.date_range("2026-12-02T10:00:00-05:00", periods=5, freq="s").tz_convert(ZONA)
    m = pd.DataFrame({"hora": list(h) + [h[-1] + pd.Timedelta("1s")], "bloque_id": ["b1"] * 5 + ["b2"],
                      "destino": "GW", "rtt_ms": [1.0, 3.0, np.nan, 9.0, 10.0, 50.0]})
    # |3-1| = 2 y |10-9| = 1; ni la sonda perdida ni el cambio de bloque cuentan
    assert entrega.jitter_consecutivo(m)["GW"] == 1.5


def test_aportes_restan_el_retardo_del_campus():
    r = pd.DataFrame({"rtt_medio": [0.37, 0.31, 0.36, 9.1, 13.2, 35.8], "enviadas": [10, 10, 10, 10, 10, 10]},
                     index=["GW", "DNS-B", "DNS-D", "1.1.1.1", "IPERF", "LMS"])
    a = entrega.aportes(r, wifi_mediano=12.2, wifi_min=7.4, wifi_max=25.8).set_index("segmento")["aporte_rtt_ms"]
    campus = (0.31 + 0.36) / 2
    assert a["campus (DNS-B y DNS-D)"] == pytest.approx(campus, abs=0.006)
    assert a["ruta externa hasta 1.1.1.1 (hasta el 14/12)"] == pytest.approx(9.1 - campus, abs=0.006)
    assert a["acceso inalámbrico (mediana de las visitas válidas)"] == 12.2


def test_capacidad_usa_las_pruebas_sin_error_de_las_10_y_las_17():
    t = [pd.Timestamp(x).tz_convert(ZONA) for x in ("2026-12-02T10:01:00-05:00", "2026-12-02T17:01:00-05:00",
                                                   "2026-12-01T07:01:00-05:00", "2026-12-03T10:01:00-05:00")]
    ip = pd.DataFrame({"inicio": t, "protocolo": "TCP", "modo": "individual", "sentido": "bajada",
                       "goodput_mbps": [100.0, 120.0, 900.0, np.nan], "error": ["", "", "", "sin salida"],
                       "eficiencia_tcp_pct": 99.9, "retardo_buffer_pct": 10.0, "rtt_base_ms": 11.0,
                       "jitter_ms": np.nan, "perdida_pct": np.nan})
    c = entrega.capacidad(ip, t[2], t[3])
    assert c["pruebas"].tolist() == [2] and c["goodput_mediana_mbps"].tolist() == [110.0]


def test_el_aporte_inalambrico_ya_no_es_provisional_por_el_control():
    r = pd.DataFrame({"rtt_medio": [0.37, 0.31, 0.36], "enviadas": [10, 10, 10]}, index=["GW", "DNS-B", "DNS-D"])
    a = entrega.aportes(r, wifi_mediano=10.2, wifi_min=4.6, wifi_max=25.8).set_index("segmento")
    texto = a.loc["acceso inalámbrico (mediana de las visitas válidas)", "calculo"]
    assert "provisional" not in texto and "prueba de control" in texto


def test_wifi_frente_a_cable_solo_conserva_la_puerta_de_enlace():
    cmp = pd.DataFrame({"destino": ["GW", "DNS-B", "IPERF"], "aporte_mediano": [10.2, 14.0, 30.0]})
    assert entrega.solo_puerta_de_enlace(cmp)["destino"].tolist() == ["GW"]


def test_control_une_las_dos_partes_con_su_modo():
    parte = pd.DataFrame({"destino": ["GW", "IPERF"], "rtt_portatil": [0.19, 13.0], "rtt_fijo": [0.12, 12.8],
                          "ipdv_portatil": [13.48, 22.9], "ipdv_fijo": [16.85, 23.2], "perdida_portatil": [0.0, 0.16],
                          "perdida_fijo": [0.0, 0.16], "sondas_portatil": [608, 608], "diferencia": [0.073, 0.2]})
    c = entrega.control({"cable": parte, "wifi": parte})
    assert c["parte"].tolist() == ["cable", "cable", "wifi", "wifi"]
    assert c["destino"].tolist() == ["GW", "SRV-IPERF3", "GW", "SRV-IPERF3"]
    assert c.loc[0, "ipdv_portatil_ms"] == 13.5
