from src.feature_engineering import preprocessing


def test_features(data, cfg):
    p = preprocessing(cfg["roles"], True)
    x = p.fit_transform(data["A"])
    assert x.shape[1] > 5 and p.transform(data["G"]).shape[1] == x.shape[1]


def test_frequency(data, cfg):
    p = preprocessing(cfg["roles"], frequency=True)
    p.fit(data["A"])
    assert p.transform(data["G"]).shape[0] == 2
    assert len(p[-1].get_feature_names_out()) >= 6
