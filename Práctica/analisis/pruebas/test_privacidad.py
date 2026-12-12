from analisis.privacidad import buscar_fugas


def test_fuga_ip_privada():
    assert buscar_fugas("dns 192.0.2.20") == ["192.0.2.20"]


def test_ip_publica_permitida():
    assert buscar_fugas("1.1.1.1 y 8.8.8.8") == []


def test_fuga_mac():
    assert buscar_fugas("bssid 00:00:5e:00:53:01") == ["00:00:5e:00:53:01"]


def test_fuga_nombre_real():
    assert buscar_fugas("hacia sga.uti.edu.ec") == ["uti.edu"]


def test_version_no_es_ip():
    assert buscar_fugas("GSAP 3.12.5 y Y.1541") == []
