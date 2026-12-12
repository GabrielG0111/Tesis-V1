import pytest

from analisis.y1541 import clopper_pearson, veredicto_perdida, veredicto_umbral


def test_clopper_pearson_sin_perdidas():
    # Ecuación eq:iplr de la tesis: IPLR_sup = 1 - 0,05^(1/n) cuando no hay sondas perdidas
    assert clopper_pearson(0, 120000)[1] == pytest.approx(1 - 0.05 ** (1 / 120000), abs=1e-7)
    assert clopper_pearson(0, 120000)[0] == 0.0


def test_clopper_pearson_con_perdidas_contiene_la_proporcion():
    inf, sup = clopper_pearson(300, 100000)
    assert inf < 0.003 < sup


def test_veredicto_umbral():
    assert veredicto_umbral(80, 100) == "Cumple"
    assert veredicto_umbral(150, 100) == "No concluyente"
    assert veredicto_umbral(250, 100) == "No cumple"


def test_veredicto_perdida():
    assert veredicto_perdida(0, 100000) == "Cumple"
    assert veredicto_perdida(300, 100000) == "No cumple"
    assert veredicto_perdida(150, 100000) == "No concluyente"
