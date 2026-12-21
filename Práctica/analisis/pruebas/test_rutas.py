"""Pruebas del análisis de la ruta (mtr). Direcciones de documentación (RFC 5737) y públicas de ejemplo."""
import pandas as pd
import pytest

from analisis import rutas
from analisis.cargar import ZONA

GW, INT, BORDE, PROV, DEST = "192.0.2.1", "192.0.2.2", "9.9.9.9", "198.51.100.1", "1.1.1.1"


def _corrida(sesion, hora, saltos, destino="1.1.1.1"):
    """saltos: lista de (host, perdida_pct, media_ms) desde el salto 1."""
    t = pd.Timestamp(hora).tz_convert(ZONA)
    return pd.DataFrame([{"sesion_id": sesion, "hora": t, "destino": destino, "salto": i + 1, "host": h,
                          "perdida_pct": p, "media_ms": ms} for i, (h, p, ms) in enumerate(saltos)])


def _normal(sesion, hora, perdidas=(0, 0, 0, 0, 0, 0)):
    hosts = [GW, INT, BORDE, PROV, "???", DEST]
    ms = [0.15, 0.17, 8.0, 1.2, 0.0, 10.5]
    return _corrida(sesion, hora, [(h, 100.0 if h == "???" else p, m) for h, p, m in zip(hosts, perdidas, ms)])


def test_segmentos_se_definen_por_el_primer_salto_publico():
    m = _normal("s1", "2026-12-02T10:00:00-05:00")
    seg = rutas.clasificar(m).set_index("salto")["segmento"]
    assert seg.loc[1] == "acceso" and seg.loc[2] == "interna" and seg.loc[3] == "borde"
    assert seg.loc[4] == "externa" and seg.loc[6] == "externa"


def test_resumen_separa_las_rutas_por_el_numero_de_saltos():
    m = pd.concat([_normal("s1", "2026-12-02T10:00:00-05:00"), _normal("s2", "2026-12-03T10:00:00-05:00"),
                   _corrida("s3", "2026-12-15T10:00:00-05:00",
                            [(GW, 0, 0.15), (INT, 0, 0.17), (BORDE, 0, 8.0), (PROV, 0, 1.2), ("???", 100, 0),
                             ("8.8.4.4", 0, 70.0), (DEST, 0, 72.0)])], ignore_index=True)
    r = rutas.resumen(m)
    assert r["saltos"].tolist() == [6, 7] and r["sesiones"].tolist() == [2, 1]
    assert r.loc[0, "rtt_interna"] == pytest.approx(0.17) and r.loc[0, "rtt_primer_externo"] == pytest.approx(1.2)
    assert r.loc[1, "rtt_destino"] == pytest.approx(72.0)
    assert r.loc[1, "desde"].strftime("%d/%m") == "15/12"


def test_la_perdida_que_no_llega_al_destino_no_es_un_evento():
    m = pd.concat([_normal("s1", "2026-12-02T10:00:00-05:00", perdidas=(0, 0, 30, 0, 0, 0)),
                   _normal("s2", "2026-12-02T11:00:00-05:00")], ignore_index=True)
    assert rutas.eventos_perdida(m).empty


def test_corte_desde_el_segundo_salto_se_localiza_en_la_red_interna():
    m = pd.concat([_normal("s1", "2026-12-16T17:00:00-05:00", perdidas=(0, 100, 100, 90, 0, 90)),
                   _normal("s2", "2026-12-02T11:00:00-05:00")], ignore_index=True)
    e = rutas.eventos_perdida(m).iloc[0]
    assert e["salto_inicio"] == 2 and e["segmento_inicio"] == "interna"
    assert e["perdida_destino"] == 90 and e["perdida_institucion"] == 100


def test_perdida_que_empieza_fuera_del_borde():
    # pérdida en el cuarto salto que se mantiene hasta el destino; el tercero, sin pérdida
    m = _normal("s1", "2026-12-17T12:00:00-05:00", perdidas=(0, 0, 0, 40, 0, 30))
    e = rutas.eventos_perdida(m).iloc[0]
    assert e["salto_inicio"] == 4 and e["segmento_inicio"] == "externa" and e["perdida_institucion"] == 0


def test_un_solo_sondeo_perdido_no_alcanza_el_minimo():
    m = _normal("s1", "2026-12-17T12:00:00-05:00", perdidas=(0, 0, 0, 10, 0, 10))
    assert rutas.eventos_perdida(m, minimo=20).empty


def test_convergencia_del_wifi_con_el_cable():
    cable = _normal("c1", "2026-12-15T10:00:00-05:00")
    wifi = cable.assign(sesion_id="w1", host=cable["host"].replace({GW: "192.0.2.129"}))
    assert rutas.salto_de_convergencia(cable, wifi) == {"1.1.1.1": 2}


def _sin_llegar(sesion, hora):
    # el destino no responde: el último salto es un enrutador intermedio
    return _corrida(sesion, hora, [(GW, 0, 0.15), ("???", 100, 0), ("???", 100, 0), ("???", 100, 0), ("???", 100, 0),
                                   ("???", 100, 0), (INT, 90, 0.2)])


def test_una_corrida_que_no_llega_al_destino_no_es_una_ruta():
    m = pd.concat([_normal("s1", "2026-12-02T10:00:00-05:00"), _sin_llegar("s2", "2026-12-16T17:00:00-05:00")],
                  ignore_index=True)
    r = rutas.resumen(m)
    assert r["saltos"].tolist() == [6] and r["sesiones"].tolist() == [1]


def test_si_no_llega_al_destino_la_perdida_es_total():
    m = pd.concat([_normal("s1", "2026-12-02T10:00:00-05:00"), _sin_llegar("s2", "2026-12-16T17:00:00-05:00")],
                  ignore_index=True)
    e = rutas.eventos_perdida(m).iloc[0]
    assert e["perdida_destino"] == 100 and e["salto_inicio"] == 2 and not e["llego"]


def test_un_corte_esta_cubierto_si_coincide_con_una_corrida():
    # la hora de mtr es la de término; la corrida dura unos 15 s
    m = pd.concat([_normal("s1", "2026-12-16T17:00:49-05:00"), _normal("s2", "2026-12-16T18:00:49-05:00")],
                  ignore_index=True)
    t = lambda h: pd.Timestamp(f"2026-12-16T{h}-05:00").tz_convert(ZONA)
    cortes = pd.DataFrame({"inicio": [t("17:00:25"), t("17:00:50"), t("16:10:00")],
                           "fin": [t("17:00:53"), t("17:00:58"), t("16:10:30")]})
    assert rutas.cortes_con_mtr(m, cortes).tolist() == [True, False, False]
