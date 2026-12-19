import numpy as np
import pandas as pd
import pytest

from analisis import linea_base

ZONA = "America/Guayaquil"


def mon(destino, rtts, inicio="2026-12-02T10:00:00-05:00"):
    horas = pd.date_range(inicio, periods=len(rtts), freq="s").tz_convert(ZONA)
    return pd.DataFrame({"hora": horas, "bloque_id": "b1", "destino": destino, "tipo_destino": "externo",
                         "rtt_ms": rtts})


def test_destino_sin_sondas_no_aparece():
    m = mon("GW", [0.1, 0.2, np.nan])
    m["destino"] = pd.Categorical(m["destino"], categories=["GW", "DNS-A"])
    res = linea_base.resumen_destino(m)
    assert list(res["destino"]) == ["GW"]
    assert res.loc[0, "enviadas"] == 3 and res.loc[0, "recibidas"] == 2
    assert res.loc[0, "perdida_pct"] == pytest.approx(100 / 3)


def test_ipdv_es_p999_menos_min():
    rtts = list(np.linspace(1, 100, 1000))
    res = linea_base.resumen_destino(mon("1.1.1.1", rtts))
    assert res.loc[0, "ipdv"] == pytest.approx(np.quantile(rtts, 0.999) - 1)


def test_perfil_horario_por_hora_del_dia():
    m = pd.concat([mon("1.1.1.1", [10.0] * 5, "2026-12-02T10:00:00-05:00"),
                   mon("1.1.1.1", [20.0, np.nan], "2026-12-02T15:30:00-05:00")])
    p = linea_base.perfil_horario(m).set_index("hora")
    assert p.loc[10, "rtt_mediano"] == 10.0
    assert p.loc[15, "perdida_pct"] == 50.0


def test_goodput_solo_sesiones_de_las_10_y_las_17():
    ip = pd.DataFrame({
        "inicio": [pd.Timestamp(t).tz_convert(ZONA) for t in
                   ["2026-12-02T10:02:00-05:00", "2026-12-02T17:02:00-05:00", "2026-12-01T07:02:00-05:00"]],
        "servidor": "speedtest.masnet.ec", "protocolo": "TCP", "modo": "individual", "sentido": "bajada",
        "goodput_mbps": [100.0, 140.0, 999.0], "error": "",
    })
    g = linea_base.resumen_goodput(ip, pd.Timestamp("2026-12-01T00:00-05:00"), pd.Timestamp("2026-12-11T12:30-05:00"))
    fila = g[(g["modo"] == "individual") & (g["sentido"] == "bajada")].iloc[0]
    assert fila["n"] == 2 and fila["mediana"] == 120.0


def test_perfil_horario_no_convierte_un_cambio_de_nivel_entre_dias_en_patron_horario():
    # el 14/12 el RTT hacia el servidor iperf3 subió de forma persistente: un día a 10 ms y otro a 13 ms,
    # con distinta cantidad de sondas por hora, no deben dar una hora «más lenta» que otra
    m = pd.concat([mon("IPERF", [10.0] * 3, "2026-12-11T08:00:00-05:00"),
                   mon("IPERF", [10.0] * 5, "2026-12-11T15:00:00-05:00"),
                   mon("IPERF", [13.0] * 5, "2026-12-14T08:00:00-05:00"),
                   mon("IPERF", [13.0] * 3, "2026-12-14T15:00:00-05:00")])
    p = linea_base.perfil_horario(m).set_index("hora")
    assert p.loc[8, "rtt_mediano"] == p.loc[15, "rtt_mediano"] == 11.5


def test_perfil_horario_deja_sin_valor_una_hora_con_pocas_sondas():
    # el bloque del 17/12 terminó a las 12:00:01: dos sondas no describen la hora de las 12
    m = pd.concat([mon("IPERF", [10.0] * 50, "2026-12-17T11:00:00-05:00"),
                   mon("IPERF", [np.nan, np.nan], "2026-12-17T12:00:00-05:00")])
    p = linea_base.perfil_horario(m, minimo_sondas=10).set_index("hora")
    assert p.loc[11, "perdida_pct"] == 0.0
    assert np.isnan(p.loc[12, "perdida_pct"]) and np.isnan(p.loc[12, "rtt_mediano"])
