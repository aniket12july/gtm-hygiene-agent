from gtm.normalize import normalize_name, normalize_domain


def test_legal_suffixes_and_punctuation_removed():
    assert normalize_name("Nord Energie GmbH & Co. KG") == "nord energie"


def test_umlauts_and_case():
    assert normalize_name("MÜLLER Logistik AG") == "mueller logistik"


def test_domain_cleanup():
    assert normalize_domain("https://www.Nord-Energie.de/kontakt") == "nord-energie.de"
    assert normalize_domain("") == ""
