from gtm.dedupe import find_duplicates, cluster, score_pair


def acct(i, name, domain="", country="DE"):
    return {"account_id": i, "name": name, "domain": domain, "country": country}


def test_same_company_different_formatting_auto_merges():
    a = acct("A1", "Nord Energie GmbH", "nordenergie.de")
    b = acct("A2", "NORD ENERGIE GMBH & CO. KG", "https://www.nordenergie.de/")
    auto, review = find_duplicates([a, b])
    assert len(auto) == 1 and not review


def test_same_name_different_domain_and_country_goes_to_review_not_merge():
    a = acct("A1", "Hansa Logistik AG", "hansalogistik.de", "DE")
    b = acct("A2", "Hansa Logistik AG", "hansalogistik-ch.ch", "CH")
    assert score_pair(a, b)[0] < 90
    auto, review = find_duplicates([a, b])
    assert not auto and len(review) == 1


def test_different_companies_are_not_paired():
    a = acct("A1", "Isar Software GmbH", "isarsoftware.de")
    b = acct("A2", "Elbe Spedition GmbH", "elbespedition.de")
    auto, review = find_duplicates([a, b])
    assert not auto and not review


def test_cluster_picks_most_complete_survivor():
    a = acct("A1", "Nord Energie GmbH", "")
    b = acct("A2", "Nord Energie GmbH", "nordenergie.de")
    auto, _ = find_duplicates([a, b])
    groups = cluster([a, b], auto)
    assert list(groups) == ["A2"] and groups["A2"] == ["A1", "A2"]
