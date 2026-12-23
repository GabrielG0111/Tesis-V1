import pandas as pd

import analizar


def test_periodo_dentro_de_diciembre_y_hasta_enero():
    assert analizar.periodo(pd.Timestamp("2026-12-18")) == "del 1 al 18 de diciembre de 2026"
    assert analizar.periodo(pd.Timestamp("2027-01-07")) == "del 1 de diciembre de 2026 al 7 de enero de 2027"
