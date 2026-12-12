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
    web = pd.DataFrame({"url": ["https://www.youtube.com/"], "verificacion_tls": [20]})
    m = hallazgos.matriz_hallazgos(por_bloque, eventos, iperf3, web).set_index("codigo")
    # H3 no excede ningún objetivo: impacto muy bajo según la escala del Capítulo II
    assert m.loc["H3", "impacto"] == "Muy bajo" and m.loc["H3", "criticidad"] == "Muy bajo"
    assert "$10^{-3}$" in m.loc["H2", "hallazgo"]
    assert m.index[0] == "H4"
    assert m.loc["H5", "hallazgo"].startswith("\\textit{Goodput}")


def test_textos_de_la_matriz_son_seguros_para_latex():
    import re
    por_bloque = pd.DataFrame({"bloque_id": ["b1"] * 2, "destino": ["SGA-I", "DNS-B"], "rtt_mediano": [3.1, 0.28],
                               "perdida_pct": 0.0, "enviadas": 100, "iptd": "Cumple", "ipdv": "Cumple", "iplr": "Cumple"})
    eventos = pd.DataFrame(columns=["inicio", "fin", "duracion_s", "destinos", "alcance"])
    iperf3 = pd.DataFrame({"protocolo": ["TCP"], "error": [""], "goodput_mbps": [120.0]})
    web = pd.DataFrame({"url": ["https://www.youtube.com/"], "verificacion_tls": [20]})
    m = hallazgos.matriz_hallazgos(por_bloque, eventos, iperf3, web)
    for texto in pd.concat([m["hallazgo"], m["evidencia"], m["recomendacion"]]):
        assert not re.search(r"(?<!\\)%", texto), texto
