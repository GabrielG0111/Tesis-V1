import pandas as pd

from analisis import presentacion


def test_texto_plano_convierte_los_signos_de_latex():
    assert presentacion.texto_plano(r"2\,531\,081") == "2 531 081"
    assert presentacion.texto_plano("$-$0,52") == "−0,52"
    assert presentacion.texto_plano("--") == "–"
    assert presentacion.texto_plano("18 de diciembre de 2026") == "18 de diciembre de 2026"


def test_leer_macros_toma_nombre_y_valor():
    tex = "\\newcommand{\\cifraCorrN}{16}\n\\newcommand{\\cifraCorrRssiGoodput}{$-$0,52}\n"
    assert presentacion.leer_macros(tex) == {"CorrN": "16", "CorrRssiGoodput": "−0,52"}


def test_cifras_por_destino_llevan_rtt_ipdv_y_perdida():
    r = pd.DataFrame({"destino": ["SGA-I"], "rtt_medio": [4.504], "ipdv": [35.79], "perdida_pct": [0.2973]})
    assert presentacion.cifras_destino(r) == {"RTT.SGA-I": "4,5", "IPDV.SGA-I": "35,8", "Perdida.SGA-I": "0,297"}


def test_el_rtt_menor_que_uno_lleva_dos_decimales():
    r = pd.DataFrame({"destino": ["GW"], "rtt_medio": [0.359], "ipdv": [17.85], "perdida_pct": [0.0006]})
    assert presentacion.cifras_destino(r)["RTT.GW"] == "0,36"


def test_cifras_por_servicio_solo_usa_el_cable():
    f = pd.DataFrame({"servicio": ["LMS", "LMS"], "t_total_ms": [359.4, 444.9], "red_ms": [111.4, 138.7],
                      "servidor_ms": [211.1, 220.9], "transferencia_ms": [7.4, 7.3], "cliente_ms": [10.7, 43.0],
                      "acceso": ["cable", "wifi"]})
    assert presentacion.cifras_servicio(f) == {
        "Servicio.LMS": "359", "Servicio.LMS.red": "111", "Servicio.LMS.servidor": "211",
        "Servicio.LMS.transferencia": "7", "Servicio.LMS.cliente": "11"}


def test_cifras_de_correlacion_distinguen_el_calculo_por_lugar():
    c = pd.DataFrame({"fisica": ["mcs"], "desempeno": ["goodput_bajada"], "rho": [0.678]})
    l = pd.DataFrame({"fisica": ["mcs"], "desempeno": ["goodput_bajada"], "rho": [-0.558]})
    assert presentacion.cifras_correlacion(c, l) == {"Rho.mcs.goodput_bajada": "0,68",
                                                     "RhoLugar.mcs.goodput_bajada": "−0,56"}


def test_sin_definir_lista_las_cifras_que_la_pagina_pide_y_no_existen():
    html = '<p data-c="CorrN">16</p><div data-ancho="NoExiste" data-tope="100"></div>'
    assert presentacion.sin_definir(html, {"CorrN": "16"}) == ["NoExiste"]


def test_sin_definir_revisa_tambien_los_rangos_y_el_codigo():
    pagina = """<i data-rango="Min Max"></i><script>cifra('Corte')</script>"""
    assert presentacion.sin_definir(pagina, {"Min": "1"}) == ["Corte", "Max"]


def test_notas_usan_las_cifras_y_el_titulo_de_cada_diapositiva():
    html = ('<section class="diapo" id="a"><h2 class="titulo">Son <em>dos</em></h2>'
            '<aside class="notas">Hay <b data-c="CorrN">9</b> visitas.</aside></section>')
    assert presentacion.notas(html, {"CorrN": "16"}) == [("Son dos", "Hay 16 visitas.")]
