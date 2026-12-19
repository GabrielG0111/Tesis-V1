import numpy as np
import pytest
import pandas as pd

from analisis import cortes

ZONA = "America/Guayaquil"


def serie(rtts, inicio="2026-12-02T10:00:00-05:00", destino="1.1.1.1"):
    horas = pd.date_range(inicio, periods=len(rtts), freq="s").tz_convert(ZONA)
    return pd.DataFrame({"hora": horas, "destino": destino, "rtt_ms": rtts})


N = np.nan


def test_racha_de_3_cuenta_y_de_2_no():
    r = cortes.rachas_perdidas(serie([1, N, N, 1, N, N, N, 1]))
    assert len(r) == 1
    assert r.iloc[0]["sondas"] == 3
    assert r.iloc[0]["duracion_s"] == 3


def test_racha_que_termina_en_fin_de_archivo():
    r = cortes.rachas_perdidas(serie([1, 1, N, N, N, N]))
    assert len(r) == 1 and r.iloc[0]["sondas"] == 4


def test_racha_no_une_bloques():
    manana = serie([1, N, N, N], "2026-12-02T11:59:56-05:00")
    tarde = serie([N, N, N, 1], "2026-12-02T14:00:00-05:00")
    r = cortes.rachas_perdidas(pd.concat([manana, tarde]))
    assert len(r) == 2


def test_evento_sga_y_externos():
    m = pd.concat([serie([1, N, N, N, N, 1], destino="SGA-I"),
                   serie([1, 1, N, N, N, N], destino="1.1.1.1"),
                   serie([1] * 6, destino="GW")])
    ev = cortes.eventos(m)
    assert len(ev) == 1
    assert ev.iloc[0]["alcance"] == "SGA y externos"
    assert ev.iloc[0]["destinos"] == "1.1.1.1, SGA-I"


def test_evento_con_gw():
    m = pd.concat([serie([N, N, N], destino="GW"), serie([N, N, N], destino="DNS-B")])
    ev = cortes.eventos(m)
    assert ev.iloc[0]["alcance"] == "incluye GW"


def test_minuto_atipico_detectado():
    rng = np.random.default_rng(1)
    partes = []
    for dia in ("2026-12-02", "2026-12-07", "2026-12-08"):
        rtts = 10 + rng.normal(0, 0.5, 3600)
        if dia == "2026-12-07":
            rtts[600:660] = 100.0      # el minuto 10:10 de ese día
        partes.append(serie(list(rtts), f"{dia}T10:00:00-05:00"))
    at = cortes.minutos_atipicos(pd.concat(partes))
    assert len(at) == 1
    assert at.iloc[0]["minuto"] == pd.Timestamp("2026-12-07T10:10:00-05:00")
    assert at.iloc[0]["z"] > 3.5


def test_minuto_con_desvio_menor_a_1_ms_no_es_atipico():
    rng = np.random.default_rng(2)
    partes = []
    for dia in ("2026-12-02", "2026-12-07"):
        rtts = 0.12 + rng.normal(0, 0.005, 3600)
        if dia == "2026-12-07":
            rtts[600:660] = 0.6        # z muy alto, pero solo medio milisegundo más
        partes.append(serie(list(rtts), f"{dia}T10:00:00-05:00", destino="GW"))
    assert cortes.minutos_atipicos(pd.concat(partes)).empty


def test_episodios_pico_resume_la_peor_hora_de_cada_dia():
    normal = pd.concat([serie([7.0] * 60, "2026-12-02T08:00:00-05:00", "1.1.1.1"),
                        serie([0.3] * 60, "2026-12-02T08:00:00-05:00", "DNS-B"),
                        serie([71.0] * 60, "2026-12-16T11:00:00-05:00", "1.1.1.1-R2")])
    malo = pd.concat([serie([16.0] * 50 + [N] * 10, "2026-12-11T08:00:00-05:00", "1.1.1.1"),
                      serie([0.3] * 60, "2026-12-11T08:00:00-05:00", "DNS-B"),
                      serie([82.0] * 60, "2026-12-17T11:00:00-05:00", "1.1.1.1-R2")])
    t = lambda h: pd.Timestamp(f"2026-12-{h}:00-05:00")
    atipicos = pd.DataFrame({"minuto": [t("11T08:00")] * 3 + [t("11T09:00")] * 2 + [t("17T11:00")] * 4
                             + [t("02T09:00")], "destino": "1.1.1.1", "rtt_mediano": 16.0, "z": 9.0})
    eps = cortes.episodios_pico(pd.concat([normal, malo]), atipicos, n=2)
    assert [(e["dia"], e["hora"], e["minutos"]) for e in eps] == [("17/12", 11, 4), ("11/12", 8, 3)]
    # el RTT hacia 1.1.1.1 se compara dentro de la ruta de ese día (la ruta cambió el 15/12)
    assert eps[0]["rtt_cf"] == 82.0 and eps[0]["rtt_cf_ref"] == 71.0
    assert eps[1]["rtt_cf"] == 16.0 and eps[1]["rtt_cf_ref"] == 7.0
    assert eps[1]["perdida_ext"] == pytest.approx(100 * 10 / 60)
    assert eps[1]["perdida_int"] == 0.0


def test_afectan_red_interna():
    ev = pd.DataFrame({"destinos": ["1.1.1.1, DNS-C, SGA-I"], "alcance": ["SGA y externos"]})
    assert not cortes.afectan_red_interna(ev)
    ev2 = pd.concat([ev, pd.DataFrame({"destinos": ["DNS-B, DNS-D"], "alcance": ["otro"]})])
    assert cortes.afectan_red_interna(ev2)
    ev3 = pd.DataFrame({"destinos": ["GW, 1.1.1.1"], "alcance": ["incluye GW"]})
    assert cortes.afectan_red_interna(ev3)


def test_caida_larga_de_los_dns_de_la_red_tiene_su_propio_alcance():
    # 16/12: DNS-B y DNS-C sin respuesta durante horas, con el gateway y los externos normales
    m = pd.concat([serie([N] * 700, destino="DNS-B"), serie([N] * 900, destino="DNS-C"),
                   serie([1] * 900, destino="GW"), serie([1] * 900, destino="1.1.1.1")])
    ev = cortes.eventos(m)
    assert len(ev) == 1
    assert ev.iloc[0]["alcance"] == "DNS de la red"
    assert not cortes.afectan_red_interna(ev)


def test_corte_durante_una_caida_de_dns_no_se_une_a_ella():
    sga = [1] * 300 + [N] * 30 + [1] * 570
    m = pd.concat([serie([N] * 900, destino="DNS-C"), serie([N] * 700, destino="DNS-B"),
                   serie(sga, destino="SGA-I"), serie(sga, destino="LMS")])
    ev = cortes.eventos(m).set_index("alcance")
    assert set(ev.index) == {"DNS de la red", "SGA y externos"}
    assert ev.loc["SGA y externos", "duracion_s"] == 30
    assert ev.loc["SGA y externos", "destinos"] == "LMS, SGA-I"


def test_1111_tras_el_cambio_de_ruta_cuenta_como_externo():
    ev = cortes.eventos(serie([1, N, N, N, 1], destino="1.1.1.1-R2"))
    assert ev.iloc[0]["alcance"] == "solo externos"


def test_cambio_de_nivel_de_todo_el_dia_no_son_minutos_atipicos():
    # una ruta nueva sube el RTT 2 ms durante todo el día: es un cambio de nivel, no una degradación;
    # un pico de un minuto en ese mismo día sí es atípico
    rng = np.random.default_rng(3)
    partes = []
    for dia, base in (("2026-12-02", 10), ("2026-12-03", 10), ("2026-12-07", 10), ("2026-12-08", 12)):
        rtts = base + rng.normal(0, 0.3, 3600)
        if dia == "2026-12-08":
            rtts[1200:1260] = 60.0     # el minuto 10:20 de ese día
        partes.append(serie(list(rtts), f"{dia}T10:00:00-05:00", destino="IPERF"))
    at = cortes.minutos_atipicos(pd.concat(partes))
    assert list(at["minuto"]) == [pd.Timestamp("2026-12-08T10:20:00-05:00")]


def test_episodios_agrupan_cortes_cercanos_del_mismo_alcance():
    t = lambda h: pd.Timestamp(f"2026-12-14T{h}-05:00")
    ev = pd.DataFrame({
        "inicio": [t("09:34:33"), t("09:46:59"), t("10:44:24"), t("11:32:21"), t("14:00:35")],
        "fin": [t("09:34:59"), t("09:48:21"), t("10:44:42"), t("11:32:53"), t("16:04:59")],
        "duracion_s": [27.0, 83.0, 19.0, 33.0, 7465.0],
        "destinos": ["1.1.1.1, LMS", "1.1.1.1, IPERF", "1.1.1.1, LMS", "DNS-C, SGA-I", "DNS-B, DNS-C"],
        "alcance": ["SGA y externos"] * 3 + ["segmento SGA", "DNS de la red"]})
    ep = cortes.episodios(ev)
    assert list(ep["cortes"]) == [2, 1, 1, 1]          # 09:34 y 09:46 se unen; 10:44 queda a más de 30 min
    assert ep.iloc[0]["duracion_total_s"] == 110 and ep.iloc[0]["duracion_max_s"] == 83
    assert ep.iloc[0]["destinos"] == "1.1.1.1, IPERF, LMS"
    assert ep.iloc[0]["fin"] == t("09:48:21")
