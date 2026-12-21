"""Visitas Wi-Fi: criterios de validez CV-1, CV-2 y CV-3 y resumen por visita."""
from pathlib import Path

import pandas as pd
import pytest

from analisis import visitas

ZONA = "America/Guayaquil"
AP1, AP2 = "00:00:5e:00:53:01", "00:00:5e:00:53:02"


def unix(texto: str) -> float:
    return pd.Timestamp(texto).timestamp()


def iw_log(ruta: Path, lecturas: list[tuple[str, str, int, int]], psm: str = "off") -> None:
    """lecturas: (hora, bssid, frecuencia, señal)."""
    bloques = []
    for hora, bssid, freq, senal in lecturas:
        bloques.append(f"### {unix(hora):.6f}\nConnected to {bssid} (on wlx0)\n\tSSID: red\n\tfreq: {freq}.0\n"
                       f"\tsignal: {senal} dBm\nPower save: {psm}\n")
    ruta.write_text("".join(bloques), encoding="utf-8")


def carpeta_clasificacion(wifi: Path, nombre: str, lugar: str, mediana: float, umbral: float, freq: int) -> None:
    d = wifi / "visitas" / nombre
    d.mkdir(parents=True)
    (d / "sesion.env").write_text(f"punto=por clasificar\nlugar={lugar}\n", encoding="utf-8")
    (d / "estabilidad.csv").write_text(
        "punto,lugar,lecturas,rssi_mediana,rssi_min,rssi_max,p95_desviacion,clase,umbral_cv2\n"
        f"por clasificar,{lugar},116,{mediana},-60,-40,6.0,P1 (señal alta),{umbral}\n", encoding="utf-8")
    iw_log(d / "iw.log", [("2026-11-30T14:00:00-05:00", AP1, freq, int(mediana))])


def visita(wifi: Path, nombre: str, punto: str, lugar: str, inicio: str, lecturas, rssi: float, canal: int,
           ancho: str = "40", psm: str = "off", sesion_id: str = "", sesion_inicio: str = "",
           duracion_s: int = 600) -> None:
    d = wifi / "visitas" / nombre
    d.mkdir(parents=True)
    fin = (pd.Timestamp(inicio) + pd.Timedelta(minutes=30)).isoformat()
    (d / "sesion.env").write_text(
        f"visita={nombre}\npunto={punto}\nlugar={lugar}\nbssid_inicio={lecturas[0][1]}\ninicio={inicio}\n"
        f"fin={fin}\nbssid_fin={lecturas[-1][1]}\n", encoding="utf-8")
    (d / "resumen_wifi.csv").write_text(
        "rssi,ruido,snr,canal,ancho,mcs,tasa_nominal,reintentos,ocupacion,psm,bssids\n"
        f"{rssi},,,{canal},{ancho},7,72.2,0.0,,{psm},{AP1}\n", encoding="utf-8")
    iw_log(d / "iw.log", lecturas, psm)
    with open(wifi / "sesiones.csv", "a", encoding="utf-8") as f:
        f.write(f"{sesion_id},{sesion_inicio},{duracion_s},{punto},visita\n")
    with open(wifi / "wifi.csv", "a", encoding="utf-8") as f:
        f.write(f"{sesion_id},{'20' if canal <= 14 else ancho},150000,0\n")


@pytest.fixture
def wifi(tmp_path):
    (tmp_path / "sesiones.csv").write_text("sesion_id,inicio_local,duracion_s,punto,nota\n", encoding="utf-8")
    (tmp_path / "wifi.csv").write_text("sesion_id,ancho_canal_mhz,tx_paquetes_sesion,tx_reintentos_sesion\n",
                                       encoding="utf-8")
    (tmp_path / "iperf3.csv").write_text(
        "sesion_id,hora_inicio,hora_fin,servidor,protocolo,modo,sentido,goodput_mbps,error\n", encoding="utf-8")
    carpeta_clasificacion(tmp_path, "clasificacion_1", "Biblioteca", -42, 16.0, 5180)
    carpeta_clasificacion(tmp_path, "clasificacion_2", "Cafetería", -50, 16.0, 5320)
    carpeta_clasificacion(tmp_path, "clasificacion_3", "Pasillo de D", -64, 12.0, 5220)
    return tmp_path


def lecturas_fijas(inicio: str, bssid=AP1, freq=5180, senal=-42, minutos=30):
    t0 = pd.Timestamp(inicio)
    return [((t0 + pd.Timedelta(seconds=s)).isoformat(), bssid, freq, senal) for s in range(0, minutos * 60, 60)]


def sin_monitoreo():
    return pd.DataFrame({"hora": pd.Series([], dtype=f"datetime64[ns, {ZONA}]"), "destino": [], "rtt_ms": []})


def test_referencias_salen_del_piloto(wifi):
    ref = visitas.referencias_puntos(wifi)
    assert ref.loc["Biblioteca", "rssi_ref"] == -42
    assert ref.loc["Pasillo de D", "umbral_cv2"] == 12.0
    assert ref.loc["Cafetería", "banda_ref"] == "5 GHz"


def test_visita_normal_es_valida(wifi):
    ini = "2026-12-14T10:10:00-05:00"
    visita(wifi, "20261214-1010_P1", "P1", "Biblioteca", ini, lecturas_fijas(ini), -40, 36,
           sesion_id="s1", sesion_inicio="2026-12-14T10:15:00-05:00")
    r = visitas.resumen_visitas(wifi, sin_monitoreo()).iloc[0]
    assert r["valida"] and r["motivo"] == ""
    assert r["franja"] == "mañana" and r["banda"] == "5 GHz"
    assert pd.isna(r["cambio_ap"])
    assert r["fin_monitoreo"] == r["fin"]


def test_cv1_ahorro_de_energia_activo_invalida(wifi):
    ini = "2026-12-14T10:10:00-05:00"
    visita(wifi, "20261214-1010_P1", "P1", "Biblioteca", ini, lecturas_fijas(ini), -40, 36, psm="on",
           sesion_id="s1", sesion_inicio="2026-12-14T10:15:00-05:00")
    r = visitas.resumen_visitas(wifi, sin_monitoreo()).iloc[0]
    assert not r["valida"] and "CV-1" in r["motivo"]


def test_cv2_usa_el_umbral_del_piloto_y_no_6_db(wifi):
    ini = "2026-12-14T10:10:00-05:00"
    # 8 dB por debajo de la mediana del pasillo: dentro de su umbral de 12 dB
    visita(wifi, "20261214-1010_P3", "P3", "Pasillo de D", ini, lecturas_fijas(ini, freq=5220, senal=-56), -56, 44,
           sesion_id="s1", sesion_inicio="2026-12-14T10:15:00-05:00")
    ini2 = "2026-12-15T10:10:00-05:00"
    visita(wifi, "20261215-1010_P3", "P3", "Pasillo de D", ini2, lecturas_fijas(ini2, freq=5220, senal=-77), -77, 44,
           sesion_id="s2", sesion_inicio="2026-12-15T10:15:00-05:00")
    r = visitas.resumen_visitas(wifi, sin_monitoreo()).set_index("visita")
    assert r.loc["20261214-1010_P3", "valida"]
    assert not r.loc["20261215-1010_P3", "valida"] and "CV-2" in r.loc["20261215-1010_P3", "motivo"]


def test_cv2_otra_banda_invalida_aunque_la_rssi_coincida(wifi):
    ini = "2026-12-14T11:12:00-05:00"
    visita(wifi, "20261214-1112_P2", "P2", "Cafetería", ini, lecturas_fijas(ini, freq=2412, senal=-46), -46, 1,
           ancho="", sesion_id="s1", sesion_inicio="2026-12-14T11:17:00-05:00")
    r = visitas.resumen_visitas(wifi, sin_monitoreo()).iloc[0]
    assert not r["valida"] and "2,4 GHz" in r["motivo"]
    assert r["banda"] == "2,4 GHz"
    assert r["ancho"] == 20  # resumen_wifi.csv no lo trae; se toma de wifi.csv


def test_cv3_cambio_de_ap_durante_la_sesion_invalida(wifi):
    ini = "2026-12-15T08:34:00-05:00"
    lect = lecturas_fijas(ini, minutos=10) + lecturas_fijas("2026-12-15T08:44:00-05:00", bssid=AP2, minutos=20)
    visita(wifi, "20261215-0834_P1", "P1", "Biblioteca", ini, lect, -42, 36,
           sesion_id="s1", sesion_inicio="2026-12-15T08:39:00-05:00", duracion_s=660)
    r = visitas.resumen_visitas(wifi, sin_monitoreo()).iloc[0]
    assert not r["valida"] and "CV-3" in r["motivo"]


def test_cv3_cambio_de_ap_despues_de_la_sesion_recorta_el_monitoreo(wifi):
    ini = "2026-12-15T15:06:00-05:00"
    lect = lecturas_fijas(ini, minutos=16) + lecturas_fijas("2026-12-15T15:22:00-05:00", bssid=AP2, minutos=14)
    visita(wifi, "20261215-1506_P1", "P1", "Biblioteca", ini, lect, -42, 36,
           sesion_id="s1", sesion_inicio="2026-12-15T15:11:00-05:00", duracion_s=643)
    mon = pd.DataFrame({"hora": [pd.Timestamp("2026-12-15T15:10:00-05:00").tz_convert(ZONA),
                                 pd.Timestamp("2026-12-15T15:30:00-05:00").tz_convert(ZONA)],
                        "destino": ["GW-W", "GW-W"], "rtt_ms": [8.0, 80.0]})
    r = visitas.resumen_visitas(wifi, mon).iloc[0]
    assert r["valida"]
    assert r["fin_monitoreo"] == pd.Timestamp("2026-12-15T15:22:00-05:00").tz_convert(ZONA)
    assert r["rtt_gw_mediano"] == 8.0  # la sonda posterior al cambio de AP no cuenta


def test_cobertura_cuenta_validas_por_punto_y_franja(wifi):
    t = pd.Timestamp("2026-12-15T09:00:00-05:00")
    res = pd.DataFrame({"punto": ["P1", "P1", "P2", "P3"], "franja": ["mañana", "tarde", "mañana", "tarde"],
                        "inicio": [t, t + pd.Timedelta(hours=6), t, t + pd.Timedelta(hours=6)],
                        "valida": [True, True, False, True]})
    c = visitas.cobertura(res, objetivo=5)
    assert c.loc[("P1", "mañana"), "validas"] == 1
    assert c.loc[("P2", "mañana"), "realizadas"] == 1 and c.loc[("P2", "mañana"), "validas"] == 0
    assert c.loc[("P2", "tarde"), "faltan"] == 5
    assert c.loc[("P2", "tarde"), "faltan_minimo"] == 4
    assert len(c) == 6


def test_cobertura_cuenta_una_visita_valida_por_dia():
    t = pd.Timestamp("2026-12-17T08:00:00-05:00")
    res = pd.DataFrame({"punto": ["P2"] * 3, "franja": ["mañana"] * 3,
                        "inicio": [t, t + pd.Timedelta(hours=1), t + pd.Timedelta(days=1)],
                        "valida": [True, True, True]})
    c = visitas.cobertura(res, objetivo=5, minimo=4).loc[("P2", "mañana")]
    assert c["realizadas"] == 3 and c["validas"] == 3
    assert c["dias_validos"] == 2              # dos válidas el mismo día cuentan una vez
    assert c["faltan"] == 3 and c["faltan_minimo"] == 2


def _ventana(inicio, destino, rtts):
    horas = pd.date_range(inicio, periods=len(rtts), freq="s").tz_convert(ZONA)
    return pd.DataFrame({"hora": horas, "destino": destino, "rtt_ms": rtts})


def _res_dos_visitas():
    t1, t2 = pd.Timestamp("2026-12-15T09:00:00-05:00"), pd.Timestamp("2026-12-15T15:00:00-05:00")
    return pd.DataFrame({"visita": ["a", "b", "c"], "valida": [True, True, False],
                         "inicio": [t1, t2, t2], "fin": [t1 + pd.Timedelta(seconds=999), t2 + pd.Timedelta(seconds=999)] * 1
                         + [t2 + pd.Timedelta(seconds=999)],
                         "fin_monitoreo": [t1 + pd.Timedelta(seconds=999), t2 + pd.Timedelta(seconds=999),
                                           t2 + pd.Timedelta(seconds=999)]})


def test_contraste_y1541_por_visita_valida():
    res = _res_dos_visitas()
    pico = [5.0] * 990 + [300.0] * 10            # IPDV = p99,9 − mínimo ≈ 295 ms
    mon_w = pd.concat([_ventana(res.inicio[0], "GW-W", pico), _ventana(res.inicio[1], "GW-W", [5.0] * 1000)])
    c = visitas.contraste_visitas(res, mon_w).set_index("visita")
    assert list(c.index) == ["a", "b"]           # la visita no válida no entra
    assert c.loc["a", "ipdv"] == "No cumple" and c.loc["b", "ipdv"] == "Cumple"
    assert c.loc["a", "ipdv_ms"] > 250


def test_comparacion_de_todas_las_visitas_con_el_cable():
    res = _res_dos_visitas()
    mon_w = pd.concat([_ventana(res.inicio[0], "GW-W", [10.0] * 1000), _ventana(res.inicio[1], "GW-W", [20.0] * 1000),
                       _ventana(res.inicio[0], "LMS", [30.0] * 1000), _ventana(res.inicio[1], "LMS", [40.0] * 1000)])
    mon_c = pd.concat([_ventana(res.inicio[0], "GW", [0.1] * 1000), _ventana(res.inicio[1], "GW", [0.1] * 1000),
                       _ventana(res.inicio[0], "LMS", [12.0] * 1000), _ventana(res.inicio[1], "LMS", [12.0] * 1000)])
    comp = visitas.comparar_visitas_con_cable(res, mon_c, mon_w).set_index("destino")
    assert comp.loc["GW", "visitas"] == 2
    assert comp.loc["GW", "aporte_mediano"] == pytest.approx(14.9)   # mediana de 9,9 y 19,9
    assert comp.loc["LMS", "aporte_min"] == pytest.approx(18.0)
    assert comp.loc["LMS", "aporte_max"] == pytest.approx(28.0)


def test_registro_markdown_lista_cada_visita_con_fecha_y_validez():
    t = pd.Timestamp("2026-12-15T09:11:00-05:00")
    res = pd.DataFrame({"visita": ["20261215-0911_P2"], "punto": ["P2"], "lugar": ["Laboratorio Industrial"],
                        "inicio": [t], "franja": ["mañana"], "banda": ["5 GHz"], "canal": [48], "rssi": [-50.0],
                        "valida": [False], "motivo": ["CV-3 (cambio de punto de acceso durante la sesión)"],
                        "cambio_ap": [pd.NaT], "cambio_en_sesion": [True]})
    md = visitas.registro_markdown(res, visitas.cobertura(res), "16 de diciembre de 2026")
    assert "| 15/12/2026 | 09:11 | P2 | Laboratorio Industrial | mañana | 5 GHz (48) | −50 | No: CV-3" in md
    assert "| P2 | mañana | 1 | 0 | 0 | 4 | 5 |" in md


# --- Prueba de control del portátil (quinta revisión, M1) -------------------------

def control(wifi: Path, nombre: str, modo: str, inicio: str, sesion_id: str, minutos: int = 15,
            rssi: float | None = None, interrumpida: bool = False) -> None:
    d = wifi / "visitas" / nombre
    d.mkdir(parents=True)
    fin = (pd.Timestamp(inicio) + pd.Timedelta(minutes=minutos)).isoformat()
    env = f"visita={nombre}\npunto=CTL\nmodo={modo}\nlugar=Control {modo}\ninicio={inicio}\nfin={fin}\n"
    if interrumpida:
        env += "interrumpida=si\n"
    (d / "sesion.env").write_text(env, encoding="utf-8")
    if rssi is not None:
        (d / "resumen_wifi.csv").write_text(
            "rssi,ruido,snr,canal,ancho,mcs,tasa_nominal,reintentos,ocupacion,psm,bssids\n"
            f"{rssi},,,36,40,9,400.0,0.0,,off,{AP1}\n", encoding="utf-8")
        iw_log(d / "iw.log", lecturas_fijas(inicio, senal=int(rssi), minutos=minutos))
    s_ini = (pd.Timestamp(inicio) + pd.Timedelta(minutes=3)).isoformat()
    with open(wifi / "sesiones.csv", "a", encoding="utf-8") as f:
        f.write(f"{sesion_id},{s_ini},600,CTL,control-{modo}\n")
    with open(wifi / "iperf3.csv", "a", encoding="utf-8") as f:
        f.write(f"{sesion_id},{s_ini},{s_ini},masnet,TCP,individual,bajada,{95.0 if modo == 'cable' else 60.0},\n")
        f.write(f"{sesion_id},{s_ini},{s_ini},masnet,TCP,individual,subida,{70.0 if modo == 'cable' else 50.0},\n")


def test_resumen_control_lee_las_dos_partes_y_no_las_cuenta_como_visitas(wifi):
    control(wifi, "20261217-1115_CTL-cable", "cable", "2026-12-17T11:15:00-05:00", "s1")
    control(wifi, "20261217-1135_CTL-wifi", "wifi", "2026-12-17T11:35:00-05:00", "s2", rssi=-35)
    ctl = visitas.resumen_control(wifi).set_index("modo")
    assert list(ctl.index) == ["cable", "wifi"]
    assert ctl.loc["cable", "goodput_bajada"] == 95.0 and ctl.loc["wifi", "goodput_subida"] == 50.0
    assert ctl.loc["wifi", "rssi"] == -35 and ctl.loc["wifi", "banda"] == "5 GHz"
    assert pd.isna(ctl.loc["cable", "rssi"])
    assert not ctl.loc["cable", "interrumpida"]
    assert len(visitas.resumen_visitas(wifi, sin_monitoreo())) == 0


def test_resumen_control_marca_la_parte_interrumpida(wifi):
    control(wifi, "20261217-1115_CTL-cable", "cable", "2026-12-17T11:15:00-05:00", "s1", interrumpida=True)
    assert visitas.resumen_control(wifi).iloc[0]["interrumpida"]


def test_comparar_control_da_diferencia_de_medianas_e_ipdv_por_destino():
    t = pd.Timestamp("2026-12-17T11:15:00-05:00")
    ctl = pd.Series({"inicio": t, "fin": t + pd.Timedelta(seconds=999)})
    pico = [1.0] * 990 + [200.0] * 10            # IPDV del portátil ≈ 199 ms
    mon_p = pd.concat([_ventana(t, "GW", pico), _ventana(t, "LMS", [12.5] * 1000)])
    mon_f = pd.concat([_ventana(t, "GW", [0.1] * 1000), _ventana(t, "LMS", [12.0] * 1000),
                       _ventana(t + pd.Timedelta(hours=2), "GW", [50.0] * 100)])   # fuera de la ventana
    comp = visitas.comparar_control(ctl, mon_f, mon_p).set_index("destino")
    assert list(comp.index) == ["GW", "LMS"]
    assert comp.loc["GW", "diferencia"] == pytest.approx(0.9)
    assert comp.loc["LMS", "diferencia"] == pytest.approx(0.5)
    assert comp.loc["GW", "ipdv_portatil"] > 150 and comp.loc["GW", "ipdv_fijo"] == pytest.approx(0.0)
    assert comp.loc["GW", "perdida_portatil"] == 0


def test_comparar_control_por_wifi_compara_la_puerta_de_enlace_de_cada_red():
    t = pd.Timestamp("2026-12-17T11:35:00-05:00")
    ctl = pd.Series({"inicio": t, "fin": t + pd.Timedelta(seconds=999)})
    comp = visitas.comparar_control(ctl, _ventana(t, "GW", [0.1] * 1000), _ventana(t, "GW-W", [4.1] * 1000))
    assert comp.set_index("destino").loc["GW", "diferencia"] == pytest.approx(4.0)


def _rafagas(inicio, retardo):
    """Ciclos de 1 s con las sondas a IPERF, DNS-C y SGA-I separadas 10 ms; `retardo(base, envio)` da el RTT."""
    return pd.concat([_ventana(inicio, d, [retardo(base, 10 * (k + 1))] * 100)
                      for k, (d, base) in enumerate([("IPERF", 13.0), ("DNS-C", 3.0), ("SGA-I", 3.0)])])


def test_entrega_agrupada_detecta_respuestas_que_llegan_juntas():
    t = pd.Timestamp("2026-12-17T08:20:00-05:00")
    # el tramo inalámbrico retiene las primeras respuestas y las entrega todas a 60 ms del inicio de la ráfaga
    e = visitas.entrega_agrupada(_rafagas(t, lambda base, envio: 60.0 - envio))
    assert e["ciclos"] == 100 and e["agrupadas_pct"] == 100.0 and e["llegada_ms"] == 60.0


def test_entrega_agrupada_no_confunde_un_retardo_constante():
    t = pd.Timestamp("2026-12-17T07:55:00-05:00")
    e = visitas.entrega_agrupada(_rafagas(t, lambda base, envio: base + 10.0))   # +10 ms iguales para todos
    assert e["ciclos"] == 100 and e["agrupadas_pct"] == 0.0


def test_entrega_agrupada_solo_usa_ciclos_con_las_tres_respuestas():
    t = pd.Timestamp("2026-12-17T08:20:00-05:00")
    m = _rafagas(t, lambda base, envio: 60.0 - envio).reset_index(drop=True)
    m.loc[m["destino"].eq("DNS-C") & (m["hora"] < t + pd.Timedelta(seconds=40)), "rtt_ms"] = float("nan")
    assert visitas.entrega_agrupada(m)["ciclos"] == 60
    assert visitas.entrega_agrupada(m[m["destino"] != "SGA-I"])["ciclos"] == 0


def test_portatil_movido_al_comienzo_recorta_el_monitoreo(wifi, monkeypatch):
    """Si el portátil se movió al comienzo, la visita vale, pero su monitoreo empieza ya en el sitio definitivo."""
    nombre, ini = "20261214-1010_P1", "2026-12-14T10:10:00-05:00"
    estable = pd.Timestamp("2026-12-14T10:13:00-05:00").tz_convert(ZONA)
    monkeypatch.setattr(visitas, "PORTATIL_MOVIDO", {nombre: estable}, raising=False)
    visita(wifi, nombre, "P1", "Biblioteca", ini, lecturas_fijas(ini), -40, 36,
           sesion_id="s1", sesion_inicio="2026-12-14T10:15:00-05:00")
    t0 = pd.Timestamp(ini).tz_convert(ZONA)
    horas = [t0 + pd.Timedelta(minutes=m) for m in range(30)]
    wifi_mon = pd.DataFrame({"hora": horas, "destino": "GW-W", "rtt_ms": [None, None, 500.0] + [10.0] * 27})
    cable = pd.DataFrame({"hora": horas, "destino": "GW", "rtt_ms": [300.0] * 3 + [1.0] * 27})

    res = visitas.resumen_visitas(wifi, wifi_mon)
    r = res.iloc[0]
    assert r["valida"] and r["inicio"] == t0
    assert r["inicio_monitoreo"] == estable
    assert r["rtt_gw_p99"] == 10.0
    assert visitas.contraste_visitas(res, wifi_mon).iloc[0]["rtt_medio"] == 10.0
    comp = visitas.comparar_visitas_con_cable(res, cable, wifi_mon)
    assert comp.iloc[0]["perdida_wifi"] == 0 and comp.iloc[0]["aporte_mediano"] == 9.0
    assert "se movió al comienzo" in visitas.registro_markdown(res, visitas.cobertura(res), "x")


def test_eficiencia_frente_a_la_tasa_nominal_usa_la_subida_de_las_visitas_validas():
    res = pd.DataFrame({"valida": [True, True, False, True], "tasa_nominal": [180.0, 100.0, 180.0, 162.0],
                        "goodput_subida": [36.0, 25.0, 90.0, float("nan")]})
    e = visitas.eficiencia_nominal(res)
    assert e.round(1).tolist() == [20.0, 25.0]
