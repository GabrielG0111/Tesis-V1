import pandas as pd
import pytest

from analisis import validez, visitas

ZONA = "America/Guayaquil"
DESDE = pd.Timestamp("2026-12-01T00:00:00-05:00")
HASTA = pd.Timestamp("2026-12-11T12:30:00-05:00")


def ts(texto):
    return pd.Timestamp(texto).tz_convert(ZONA)


def sesiones(horas):
    return pd.DataFrame({"sesion_id": [h for h in horas], "inicio": [ts(h) for h in horas],
                         "nota": "automatica", "ntp_sincronizado": 1, "advertencias": "", "version_script": "1.5"})


def test_dias_habiles_sin_datos_cuentan_como_programados():
    res = validez.resumen_sesiones(sesiones(["2026-12-01T07:00:00-05:00"]), DESDE, HASTA)
    assert len(res) == 9                      # 01-04 y 07-11 de diciembre
    assert res["programadas"].sum() == 102    # 8 días x 12 + 6 el 11/12 hasta las 12:30
    assert res["ejecutadas"].sum() == 1


def test_iperf3_programadas_por_dia():
    res = validez.resumen_sesiones(sesiones([]), DESDE, HASTA).set_index("fecha")
    assert res.loc[pd.Timestamp("2026-12-01").date(), "con_iperf3_programadas"] == 4
    assert res.loc[pd.Timestamp("2026-12-02").date(), "con_iperf3_programadas"] == 2
    assert res.loc[pd.Timestamp("2026-12-11").date(), "con_iperf3_programadas"] == 1


def test_cobertura_separa_cable_desconectado():
    horas = pd.date_range("2026-12-03T15:00:00-05:00", periods=600, freq="s").tz_convert(ZONA)
    mon = pd.DataFrame({"hora": horas, "destino": "GW", "rtt_ms": 0.1})
    excl = mon[mon["hora"] >= ts("2026-12-03T15:05:13-05:00")].assign(motivo="cable_desconectado")
    cob = validez.cobertura_monitoreo(mon, excl, DESDE, HASTA).set_index("fecha")
    fila = cob.loc[pd.Timestamp("2026-12-03").date()]
    assert fila["horas_programadas"] == 10
    assert fila["horas_medidas"] == pytest.approx(600 / 3600)
    assert fila["horas_excluidas_cable"] == pytest.approx(287 / 3600)
    assert fila["horas_validas"] == pytest.approx(313 / 3600)


def test_comparar_con_cable_usa_la_misma_ventana():
    ventana = pd.date_range("2026-12-01T11:13:00-05:00", periods=60, freq="s").tz_convert(ZONA)
    fuera = pd.date_range("2026-12-01T09:00:00-05:00", periods=60, freq="s").tz_convert(ZONA)
    cable = pd.concat([pd.DataFrame({"hora": ventana, "destino": "1.1.1.1", "rtt_ms": 8.0}),
                       pd.DataFrame({"hora": fuera, "destino": "1.1.1.1", "rtt_ms": 99.0})])
    wifi = pd.DataFrame({"hora": ventana, "destino": "1.1.1.1", "rtt_ms": 30.0})
    visita = pd.Series({"inicio": ventana[0], "fin": ventana[-1]})
    comp = visitas.comparar_con_cable(visita, cable, wifi).set_index("destino")
    assert comp.loc["1.1.1.1", "rtt_cable"] == 8.0
    assert comp.loc["1.1.1.1", "rtt_wifi"] == 30.0
    assert comp.loc["1.1.1.1", "aporte_wifi"] == 22.0


def test_cobertura_por_dia_de_la_semana_y_franja():
    # una hora medida el miércoles 02/12 en la mañana y media hora el viernes 04/12 en la tarde
    m1 = pd.date_range("2026-12-02T08:00:00-05:00", periods=3600, freq="s").tz_convert(ZONA)
    m2 = pd.date_range("2026-12-04T15:00:00-05:00", periods=1800, freq="s").tz_convert(ZONA)
    mon = pd.DataFrame({"hora": m1.append(m2), "destino": "GW", "rtt_ms": 0.1})
    excl = pd.DataFrame(columns=["hora", "motivo"])
    cob = validez.cobertura_dia_franja(mon, excl, DESDE, HASTA)
    assert list(cob.index.get_level_values("dia").unique()) == ["lunes", "martes", "miércoles", "jueves", "viernes"]
    mie = cob.loc[("miércoles", "mañana")]
    assert mie["dias"] == 2                       # 02/12 y 09/12
    assert mie["horas_programadas"] == 10
    assert mie["horas_validas"] == pytest.approx(1.0)
    assert cob.loc[("viernes", "tarde"), "horas_validas"] == pytest.approx(0.5)
    assert cob.loc[("viernes", "mañana"), "horas_programadas"] == 10    # 04/12 y 11/12 hasta las 12:00
    assert cob.loc[("viernes", "tarde"), "horas_programadas"] == 5      # el 11/12 la tarde aún no llega


def test_dias_sin_clases_no_cuentan_como_habiles():
    dias = validez.dias_habiles(pd.Timestamp("2026-12-17T00:00:00-05:00"), pd.Timestamp("2027-01-05T19:00:00-05:00"))
    assert [d.isoformat() for d in dias] == ["2026-12-17", "2026-12-18", "2027-01-04", "2027-01-05"]
