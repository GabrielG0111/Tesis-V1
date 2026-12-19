import pandas as pd

from analisis import hallazgos


def test_clases_probabilidad():
    assert hallazgos.clase_probabilidad(0.04) == "Muy baja"
    assert hallazgos.clase_probabilidad(0.05) == "Baja"
    assert hallazgos.clase_probabilidad(0.5) == "Moderada"
    assert hallazgos.clase_probabilidad(0.81) == "Muy alta"


def test_criticidad_matriz():
    assert hallazgos.criticidad("Muy alta", "Muy alto") == "Muy alto"
    assert hallazgos.criticidad("Muy baja", "Muy alto") == "Bajo"
    assert hallazgos.criticidad("Moderada", "Alto") == "Moderado"
    assert hallazgos.criticidad("Baja", "Muy alto") == "Moderado"


def test_bloque_de_un_evento():
    t = pd.Timestamp("2026-12-10T14:15:31-05:00")
    assert hallazgos.bloque_de(t) == "20261210-1400-tarde"
    assert hallazgos.bloque_de(pd.Timestamp("2026-12-11T08:44:57-05:00")) == "20261211-0700-mañana"


def test_matriz_con_datos_minimos():
    por_bloque = pd.DataFrame({
        "bloque_id": ["20261202-0700-mañana"] * 3,
        "destino": ["SGA-I", "DNS-B", "1.1.1.1"],
        "rtt_mediano": [3.1, 0.28, 7.6], "perdida_pct": [0.0, 0.0, 0.0], "enviadas": [100] * 3,
        "iptd": "Cumple", "ipdv": "Cumple", "iplr": ["Cumple", "Cumple", "Cumple"],
    })
    eventos = pd.DataFrame(columns=["inicio", "fin", "duracion_s", "destinos", "alcance"])
    iperf3 = pd.DataFrame({"protocolo": ["TCP"], "error": [""], "goodput_mbps": [120.0]})
    m = hallazgos.matriz_hallazgos(por_bloque, eventos, iperf3).set_index("codigo")
    # H3 no excede ningún objetivo: impacto muy bajo según la escala del Capítulo II
    assert m.loc["H3", "impacto"] == "Muy bajo" and m.loc["H3", "criticidad"] == "Muy bajo"
    assert "$10^{-3}$" in m.loc["H2", "hallazgo"]
    assert m.loc["H4", "hallazgo"].startswith("\\textit{Goodput}")
    # sin visitas Wi-Fi no hay hallazgo del componente B
    assert list(m.index) == ["H1", "H2", "H4", "H3"]


def test_textos_de_la_matriz_son_seguros_para_latex():
    import re
    por_bloque = pd.DataFrame({"bloque_id": ["b1"] * 2, "destino": ["SGA-I", "DNS-B"], "rtt_mediano": [3.1, 0.28],
                               "perdida_pct": 0.0, "enviadas": 100, "iptd": "Cumple", "ipdv": "Cumple", "iplr": "Cumple"})
    eventos = pd.DataFrame(columns=["inicio", "fin", "duracion_s", "destinos", "alcance"])
    iperf3 = pd.DataFrame({"protocolo": ["TCP"], "error": [""], "goodput_mbps": [120.0]})
    visitas = pd.DataFrame({"visita": ["v1"], "ipdv": ["No cumple"]})
    m = hallazgos.matriz_hallazgos(por_bloque, eventos, iperf3, visitas)
    for texto in pd.concat([m["hallazgo"], m["evidencia"], m["recomendacion"]]):
        assert not re.search(r"(?<!\\)%", texto), texto


def _minimos():
    por_bloque = pd.DataFrame({
        "bloque_id": ["20261215-0700-mañana"] * 3, "destino": ["SGA-I", "DNS-B", "1.1.1.1-R2"],
        "rtt_mediano": [3.1, 0.3, 70.0], "perdida_pct": 0.0, "enviadas": 100,
        "iptd": "Cumple", "ipdv": "Cumple", "iplr": ["Cumple", "Cumple", "No cumple"]})
    eventos = pd.DataFrame(columns=["inicio", "fin", "duracion_s", "destinos", "alcance"])
    iperf3 = pd.DataFrame({"protocolo": ["TCP"], "error": [""], "goodput_mbps": [120.0]})
    return por_bloque, eventos, iperf3


def test_youtube_ya_no_esta_en_la_matriz():
    m = hallazgos.matriz_hallazgos(*_minimos())
    assert not m["hallazgo"].str.contains("YouTube").any()


def test_1111_tras_el_cambio_de_ruta_cuenta_en_la_perdida_externa():
    m = hallazgos.matriz_hallazgos(*_minimos()).set_index("codigo")
    assert m.loc["H2", "probabilidad_pct"] == 100


def test_hallazgo_wifi_con_la_ipdv_de_las_visitas_validas():
    visitas = pd.DataFrame({"visita": [f"v{i}" for i in range(10)],
                            "ipdv": ["No cumple"] * 9 + ["Cumple"]})
    m = hallazgos.matriz_hallazgos(*_minimos(), visitas).set_index("codigo")
    h5 = m.loc["H5"]
    assert "Wi-Fi" in h5["hallazgo"] and "9 de 10" in h5["evidencia"]
    assert h5["probabilidad"] == "Muy alta" and h5["impacto"] == "Alto" and h5["criticidad"] == "Alto"


def test_hallazgo_wifi_incorpora_la_prueba_de_control():
    visitas = pd.DataFrame({"visita": ["a"], "ipdv": ["No cumple"]})
    sin = hallazgos.matriz_hallazgos(*_minimos(), visitas).set_index("codigo").loc["H5"]
    con = hallazgos.matriz_hallazgos(*_minimos(), visitas, {"cable": 13.5, "wifi": 236.2}).set_index("codigo").loc["H5"]
    assert "Si la prueba de control" in sin["recomendacion"]
    assert "236~ms" in con["evidencia"] and "14~ms" in con["evidencia"]      # el portátil por cable no eleva la IPDV
    assert "Si la prueba de control" not in con["recomendacion"] and "otro adaptador" in con["recomendacion"]


def test_contexto_youtube_cuenta_los_intentos_fallidos():
    web = pd.DataFrame({"url": ["https://www.youtube.com/"] * 3 + ["https://sga/"],
                        "verificacion_tls": [20, 20, 0, 20]})
    assert hallazgos.contexto_youtube(web) == {"intentos": 3, "fallidos": 2}
