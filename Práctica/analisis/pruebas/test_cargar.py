from pathlib import Path

import pandas as pd
import pytest

from analisis import cargar

ZONA = "America/Guayaquil"
CODIGOS = {"192.0.2.1": "GW", "sga.ejemplo.edu": "SGA-I", "1.1.1.1": "1.1.1.1"}


def ts(texto):
    return pd.Timestamp(texto).tz_convert(ZONA)


def escribir_monitoreo(datos: Path, bloque: str, filas: list[str]) -> None:
    (datos / "monitoreo").mkdir(parents=True, exist_ok=True)
    (datos / "monitoreo" / f"{bloque}.csv").write_text(
        "hora,destino,tipo_destino,rtt_ms\n" + "\n".join(filas) + "\n", encoding="utf-8")


def test_fila_mal_formada_se_descarta(tmp_path):
    escribir_monitoreo(tmp_path, "20261202-0700-mañana", [
        "2026-12-02T07:00:01.100-05:00,192.0.2.1,gateway,0.12",
        "2026-12-02T07:00:01.200-05:00,,,",
        "2026-12-02T07:00:02.100-05:00,1.1.1.1,externo,8.5",
    ])
    mon = cargar.cargar_monitoreo(tmp_path, CODIGOS)
    assert len(mon) == 2
    assert set(mon["destino"]) == {"GW", "1.1.1.1"}
    assert set(mon["bloque_id"]) == {"20261202-0700-mañana"}


def test_rtt_vacio_es_nan_no_cero(tmp_path):
    escribir_monitoreo(tmp_path, "20261202-0700-mañana", [
        "2026-12-02T07:00:01.100-05:00,192.0.2.1,gateway,",
    ])
    mon = cargar.cargar_monitoreo(tmp_path, CODIGOS)
    assert mon["rtt_ms"].isna().all()


def test_destino_sin_codigo_falla(tmp_path):
    escribir_monitoreo(tmp_path, "20261202-0700-mañana", [
        "2026-12-02T07:00:01.100-05:00,192.0.2.99,gateway,0.2",
    ])
    with pytest.raises(KeyError, match="192.0.2.99"):
        cargar.cargar_monitoreo(tmp_path, CODIGOS)


def monitoreo_sintetico(horas: list[str], destino="GW") -> pd.DataFrame:
    return pd.DataFrame({
        "hora": [ts(h) for h in horas],
        "bloque_id": "b",
        "destino": destino,
        "tipo_destino": "gateway",
        "rtt_ms": 0.1,
    })


SIN_IPERF = pd.DataFrame({"inicio": pd.Series([], dtype=f"datetime64[ns, {ZONA}]"),
                          "fin": pd.Series([], dtype=f"datetime64[ns, {ZONA}]")})
DESDE = pd.Timestamp("2026-12-01T00:00:00-05:00")
HASTA = pd.Timestamp("2026-12-11T12:30:00-05:00")


def test_hora_con_milisegundos_y_zona():
    mon = monitoreo_sintetico(["2026-12-03T15:05:13.989-05:00", "2026-12-03T20:05:12.000+00:00"])
    valido, excluidas = cargar.aplicar_exclusiones(mon, SIN_IPERF, DESDE, HASTA)
    # 15:05:13.989 local está dentro; 20:05:12 UTC = 15:05:12 local queda fuera
    assert list(excluidas["motivo"]) == ["cable_desconectado"]
    assert len(valido) == 1


def test_cable_desconectado_excluye_todos_los_destinos():
    mon = pd.concat([monitoreo_sintetico(["2026-12-03T16:00:00-05:00"], d) for d in ("GW", "SGA-I", "1.1.1.1")])
    valido, excluidas = cargar.aplicar_exclusiones(mon, SIN_IPERF, DESDE, HASTA)
    assert valido.empty
    assert set(excluidas["motivo"]) == {"cable_desconectado"}


def test_cv8_excluye_sondas_a_5_s_de_iperf3():
    iperf = pd.DataFrame({"inicio": [ts("2026-12-02T10:01:00-05:00")],
                          "fin": [ts("2026-12-02T10:01:30-05:00")]})
    mon = monitoreo_sintetico(["2026-12-02T10:01:34-05:00", "2026-12-02T10:01:36-05:00",
                               "2026-12-02T10:00:56-05:00", "2026-12-02T10:00:54-05:00"])
    valido, excluidas = cargar.aplicar_exclusiones(mon, iperf, DESDE, HASTA)
    assert sorted(valido["hora"].dt.strftime("%H:%M:%S")) == ["10:00:54", "10:01:36"]
    assert set(excluidas["motivo"]) == {"cv8_iperf3"}


def test_piloto_excluido_antes_del_01_12():
    mon = monitoreo_sintetico(["2026-11-30T10:00:00-05:00", "2026-12-01T07:00:00-05:00"])
    valido, excluidas = cargar.aplicar_exclusiones(mon, SIN_IPERF, DESDE, HASTA)
    assert list(excluidas["motivo"]) == ["piloto"]
    assert len(valido) == 1


def test_despues_de_hasta_no_entra():
    mon = monitoreo_sintetico(["2026-12-11T13:00:00-05:00"])
    valido, excluidas = cargar.aplicar_exclusiones(mon, SIN_IPERF, DESDE, HASTA)
    assert valido.empty and excluidas.empty


def test_sga_ip_publica_solo_afecta_al_sga():
    desde_piloto = pd.Timestamp("2026-11-24T00:00:00-05:00")
    mon = pd.concat([monitoreo_sintetico(["2026-11-24T12:00:00-05:00"], "SGA-I"),
                     monitoreo_sintetico(["2026-11-24T12:00:00-05:00"], "GW")])
    valido, excluidas = cargar.aplicar_exclusiones(mon, SIN_IPERF, desde_piloto, HASTA)
    assert list(excluidas["destino"]) == ["SGA-I"]
    assert list(excluidas["motivo"]) == ["sga_ip_publica"]


def test_cargar_iperf3_horas_con_zona(tmp_path):
    (tmp_path / "iperf3.csv").write_text(
        "sesion_id,hora_inicio,hora_fin,servidor,protocolo,modo,sentido,goodput_mbps,error\n"
        "20261202-100000,2026-12-02T10:01:00-05:00,2026-12-02T10:01:30-05:00,speedtest.masnet.ec,TCP,individual,bajada,120.5,\n",
        encoding="utf-8")
    iperf = cargar.cargar_iperf3(tmp_path)
    assert str(iperf["inicio"].dt.tz) == ZONA
    assert iperf["goodput_mbps"].iloc[0] == pytest.approx(120.5)


def test_dns_a_retirado_desde_el_30_11():
    mon = pd.concat([monitoreo_sintetico(["2026-12-01T08:00:00-05:00"], "DNS-A"),
                     monitoreo_sintetico(["2026-12-01T08:00:00-05:00"], "DNS-B")])
    valido, excluidas = cargar.aplicar_exclusiones(mon, SIN_IPERF, DESDE, HASTA)
    assert list(excluidas["destino"]) == ["DNS-A"]
    assert list(excluidas["motivo"]) == ["dns_a_retirado"]


def test_cargar_web_horas_y_verificacion(tmp_path):
    (tmp_path / "web.csv").write_text(
        "sesion_id,hora,url,categoria,codigo_http,verificacion_tls,t_total_ms,error\n"
        "s1,2026-12-02T10:00:05-05:00,https://www.youtube.com/,externo,000,20,,curl: (60)\n",
        encoding="utf-8")
    web = cargar.cargar_web(tmp_path)
    assert str(web["hora"].dt.tz) == ZONA
    assert web["verificacion_tls"].iloc[0] == 20


def test_filas_repetidas_en_dos_archivos_se_cuentan_una_vez(tmp_path):
    # El mismo bloque llega dos veces cuando un .zip cambia la «ñ» del nombre del archivo
    filas = ["2026-12-02T07:00:01.100-05:00,192.0.2.1,gateway,0.12",
             "2026-12-02T07:00:02.100-05:00,192.0.2.1,gateway,"]
    escribir_monitoreo(tmp_path, "20261202-0700-mañana", filas)
    escribir_monitoreo(tmp_path, "20261202-0700-ma\u251c\u2592ana", filas)
    mon = cargar.cargar_monitoreo(tmp_path, CODIGOS)
    assert len(mon) == 2
    assert mon["rtt_ms"].isna().sum() == 1


def test_cambio_de_ruta_separa_la_serie_de_1111():
    mon = pd.DataFrame({
        "hora": [ts("2026-12-14T18:59:00-05:00"), ts("2026-12-15T07:00:00-05:00"),
                 ts("2026-12-15T07:00:00-05:00")],
        "bloque_id": "b", "destino": pd.Categorical(["1.1.1.1", "1.1.1.1", "GW"]),
        "tipo_destino": "externo", "rtt_ms": [7.2, 70.5, 0.12],
    })
    r = cargar.separar_cambio_ruta(mon)
    assert list(r["destino"].astype(str)) == ["1.1.1.1", "1.1.1.1-R2", "GW"]
    assert list(r["rtt_ms"]) == [7.2, 70.5, 0.12]


def _sonda(hora, destino="GW"):
    return pd.DataFrame({"hora": [ts(hora)], "destino": pd.Categorical([destino]), "bloque_id": ["b"],
                         "tipo_destino": ["gateway"], "rtt_ms": [0.1]})


def test_dias_sin_clases_quedan_fuera_de_la_linea_base():
    vacio = pd.DataFrame(columns=["inicio", "fin"])
    for hora, motivo in (("2026-12-21T10:00:00-05:00", "sin_clases"), ("2027-01-03T18:00:00-05:00", "sin_clases"),
                         ("2026-12-18T10:00:00-05:00", None), ("2027-01-04T10:00:00-05:00", None)):
        valido, excluidas = cargar.aplicar_exclusiones(_sonda(hora), vacio, ts("2026-12-01T00:00:00-05:00"),
                                                       ts("2027-01-07T19:30:00-05:00"))
        if motivo:
            assert list(excluidas["motivo"]) == [motivo] and valido.empty
        else:
            assert len(valido) == 1 and excluidas.empty


def test_el_componente_a_se_cierra_el_22_de_diciembre():
    assert cargar.corte_componente_a(ts("2026-12-18T19:30:00-05:00")) == ts("2026-12-18T19:30:00-05:00")
    corte = cargar.corte_componente_a(ts("2027-01-07T19:30:00-05:00"))
    assert corte.date() == pd.Timestamp("2026-12-22").date() and corte.hour == 23


def test_la_linea_base_termina_el_ultimo_dia_con_clases():
    assert cargar.ultimo_dia_linea_base(ts("2026-12-16T19:30:00-05:00")).strftime("%d/%m") == "16/12"
    for corte in ("2026-12-18T19:30:00-05:00", "2026-12-22T19:30:00-05:00", "2027-01-07T19:30:00-05:00"):
        assert cargar.ultimo_dia_linea_base(ts(corte)).strftime("%d/%m/%Y") == "18/12/2026"


def test_cargar_mtr_convierte_la_hora_y_la_perdida(tmp_path):
    (tmp_path / "mtr_saltos.csv").write_text(
        "sesion_id,hora,destino,salto,host,perdida_pct,enviados,ultimo_ms,media_ms,mejor_ms,peor_ms,desv_ms\n"
        "s1,2026-12-02T10:01:00-05:00,1.1.1.1,1,192.0.2.1,0.0,10,0.1,0.15,0.1,0.2,0.0\n"
        "s1,2026-12-02T10:01:00-05:00,1.1.1.1,2,???,100.0,10,0,0,0,0,0\n", encoding="utf-8")
    m = cargar.cargar_mtr(tmp_path)
    assert str(m["hora"].dt.tz) == str(cargar.ZONA) and m["perdida_pct"].tolist() == [0.0, 100.0]
    assert m["host"].tolist() == ["192.0.2.1", "???"]
