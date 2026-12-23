import math

import numpy as np
import pandas as pd
import pytest

from analisis import correlacion


def test_holm_ajusta_y_conserva_el_orden_original():
    p = pd.Series([0.01, 0.04, 0.03], index=["a", "b", "c"])
    assert correlacion.holm(p).round(4).tolist() == [0.03, 0.06, 0.06]


def test_holm_no_pasa_de_uno():
    assert correlacion.holm(pd.Series([0.6, 0.9])).tolist() == [1.0, 1.0]


def test_coeficiente_detectable_coincide_con_el_capitulo_ii():
    # Capítulo II: unos 0,61 con treinta visitas y unos 0,66 con veinticuatro (alfa 0,005, potencia 80 %)
    assert correlacion.rho_detectable(30) == pytest.approx(0.606, abs=0.005)
    assert correlacion.rho_detectable(24) == pytest.approx(0.662, abs=0.005)


def _visitas(n=12):
    rng = np.random.default_rng(1)
    rssi = np.linspace(-64, -36, n)
    return pd.DataFrame({"visita": [f"v{i}" for i in range(n)], "rssi": rssi, "mcs": [4, 9] * (n // 2),
                         "goodput_bajada": 2 * rssi + 200, "rtt_gw_mediano": rng.normal(10, 2, n),
                         "ipdv_ms": rng.normal(500, 50, n), "perdida_gw_pct": 0.0, "carga_sga_ms": rng.normal(170, 10, n)})


def test_diez_pares_con_holm():
    t = correlacion.spearman_holm(_visitas())
    assert len(t) == 10
    assert set(t["fisica"]) == {"rssi", "mcs"}
    fila = t[(t["fisica"] == "rssi") & (t["desempeno"] == "goodput_bajada")].iloc[0]
    assert fila["rho"] == pytest.approx(1.0) and fila["n"] == 12 and fila["significativa"]
    con_p = t.dropna(subset=["p"])
    assert (con_p["p_holm"] >= con_p["p"]).all()


def test_variable_constante_no_da_coeficiente_ni_se_declara_significativa():
    t = correlacion.spearman_holm(_visitas())
    fila = t[(t["fisica"] == "rssi") & (t["desempeno"] == "perdida_gw_pct")].iloc[0]
    assert math.isnan(fila["rho"]) and not fila["significativa"]


def test_carga_del_sga_por_visita():
    vis = pd.DataFrame({"visita": ["v1", "v2"], "sesion_id": ["s1", "s2"]})
    web = pd.DataFrame({"sesion_id": ["s1", "s1", "s1", "s2", "s2"], "servicio": ["SGA-I", "SGA-I", "LMS", "SGA-I", "SGA-I"],
                        "codigo_http": ["200", "200", "200", "200", "000"], "t_total_ms": [100.0, 120.0, 900.0, 150.0, 5.0]})
    assert correlacion.carga_sga(vis, web).tolist() == [110.0, 150.0]


def _por_lugar(x_base, y_base, dx, dy):
    """Tres lugares con el mismo patrón interno y un nivel propio (dx, dy) en cada uno."""
    filas = []
    for k, punto in enumerate(["P1", "P2", "P3"]):
        for x, y in zip(x_base, y_base):
            filas.append({"punto": punto, "rssi": x + k * dx, "mcs": 9, "goodput_bajada": y + k * dy,
                          "rtt_gw_mediano": 1.0, "ipdv_ms": 1.0, "perdida_gw_pct": 0.0, "carga_sga_ms": 1.0})
    return pd.DataFrame(filas)


def _par(t, fisica="rssi", desempeno="goodput_bajada"):
    return t[(t["fisica"] == fisica) & (t["desempeno"] == desempeno)].iloc[0]


def test_una_asociacion_que_solo_existe_entre_lugares_desaparece_al_centrar():
    v = _por_lugar([1, 2, 3, 4], [2, 4, 1, 3], dx=100, dy=100)   # dentro de cada lugar, rho = 0
    assert _par(correlacion.spearman_holm(v))["rho"] > 0.8
    c = _par(correlacion.centrada_por_lugar(v))
    assert c["rho"] == pytest.approx(0.0, abs=1e-9) and not c["significativa"]


def test_una_asociacion_interna_se_conserva_aunque_los_lugares_la_oculten():
    v = _por_lugar([1, 2, 3, 4], [1, 2, 3, 4], dx=100, dy=-100)
    assert _par(correlacion.spearman_holm(v))["rho"] < 0
    c = _par(correlacion.centrada_por_lugar(v))
    assert c["rho"] == pytest.approx(1.0) and c["p"] < 0.001 and c["n"] == 12


def test_centrada_es_reproducible_y_sin_variacion_da_nan():
    v = _por_lugar([1, 2, 3, 4], [2, 1, 4, 3], dx=5, dy=0)
    a, b = correlacion.centrada_por_lugar(v), correlacion.centrada_por_lugar(v)
    assert a["p"].equals(b["p"]) and len(a) == 10
    assert math.isnan(_par(a, "mcs")["rho"])   # el MCS no varía


def test_dentro_de_cada_lugar_informa_n_y_nan_si_no_hay_variacion():
    v = _por_lugar([1, 2, 3, 4], [1, 2, 3, 4], dx=0, dy=0)
    r = correlacion.dentro_de_cada_lugar(v, "rssi", "goodput_bajada")
    assert r["n"].tolist() == [4, 4, 4] and r["rho"].round(6).tolist() == [1.0, 1.0, 1.0]
    assert correlacion.dentro_de_cada_lugar(v, "mcs", "goodput_bajada")["rho"].isna().all()
