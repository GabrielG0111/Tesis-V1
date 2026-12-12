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


def test_episodio_pico_resume_la_hora_con_mas_minutos_atipicos():
    normal = pd.concat([serie([7.0] * 60, "2026-12-02T08:00:00-05:00", "1.1.1.1"),
                        serie([0.3] * 60, "2026-12-02T08:00:00-05:00", "DNS-B")])
    malo = pd.concat([serie([16.0] * 50 + [N] * 10, "2026-12-11T08:00:00-05:00", "1.1.1.1"),
                      serie([0.3] * 60, "2026-12-11T08:00:00-05:00", "DNS-B")])
    atipicos = pd.DataFrame({"minuto": [pd.Timestamp("2026-12-11T08:00:00-05:00")] * 3
                             + [pd.Timestamp("2026-12-02T09:00:00-05:00")],
                             "destino": "1.1.1.1", "rtt_mediano": 16.0, "z": 9.0})
    ep = cortes.episodio_pico(pd.concat([normal, malo]), atipicos)
    assert ep["dia"] == "11/12" and ep["hora"] == 8 and ep["minutos"] == 3
    assert ep["rtt_cf"] == 16.0 and ep["rtt_cf_ref"] == 7.0
    assert ep["perdida_ext"] == pytest.approx(100 * 10 / 60)
    assert ep["perdida_int"] == 0.0


def test_afectan_red_interna():
    ev = pd.DataFrame({"destinos": ["1.1.1.1, DNS-C, SGA-I"], "alcance": ["SGA y externos"]})
    assert not cortes.afectan_red_interna(ev)
    ev2 = pd.concat([ev, pd.DataFrame({"destinos": ["DNS-B, DNS-D"], "alcance": ["otro"]})])
    assert cortes.afectan_red_interna(ev2)
    ev3 = pd.DataFrame({"destinos": ["GW, 1.1.1.1"], "alcance": ["incluye GW"]})
    assert cortes.afectan_red_interna(ev3)
