import re
import json
import xml.etree.ElementTree as ET
import pandas as pd
import numpy as np
import pytest
import yaml
from PIL import Image
from main import ROOT, compute
from src import loader as L
from src.preprocessing import prepare, reconcile, seconds
from src.performance import weighted, gap
from src.ipa import classify
from src.reliability import alpha, suitability

cfg = yaml.safe_load((ROOT / "config.yaml").read_text("utf8"))
p = L.locate(ROOT.parent, cfg["files"])
out = ROOT / "outputs"


@pytest.fixture(scope="module")
def data():
    return L.questionnaire(p["raw"])[0]


def test_prefix_mapping():
    h = pd.read_excel(p["raw"], nrows=0).columns.tolist()
    assert L.columns(h[::-1]) == L.columns(h)
    assert (
        list(L.QMAP.values())
        == "C11 C12 C13 C14 C21 C22 C23 C24 C31 C32 C33 C34 C41 C42 C43 C51 C52".split()
    )
    assert "座位" in L.columns(h)[14] and "无障碍" in L.columns(h)[23]
    with pytest.raises(ValueError):
        L.columns(h + ["9、重复"])
    with pytest.raises(ValueError):
        L.columns(h[:-1])


def test_raw_frequencies(data):
    x, groups, a, _ = prepare(data, 45)
    f = reconcile(x, L.frequencies(p["freq"]))
    assert f.q.nunique() == 23 and f.match.all()
    assert f.loc[f.q == 5, "pct"].sum() > 1
    assert len(groups["全样本"]) == len(data) == 58
    assert len(groups["排除短时"]) == sum(seconds(t) >= 45 for t in data["所用时间"])
    assert seconds("1分05秒") == 65 and np.isnan(seconds("无"))


def test_invalid_excluded(data):
    d = data.copy()
    d.loc[1, 7] = np.nan
    d.loc[2, "4_1"] = 3
    d.loc[3, 22] = 6
    d.loc[4, "序号"] = d.loc[5, "序号"]
    d.loc[6, ["5_" + str(i) for i in range(1, 7)]] = 0
    _, g, a, _ = prepare(d, 45)
    assert not set(range(1, 7)).intersection(g["全样本"].index)
    assert a.iloc[0].duplicate_rows == 2 and a.iloc[0].missing_cells == 1


def test_weight_source():
    a = L.weights(p["ahp"])
    assert a.weight.sum() == pytest.approx(1)
    source = pd.read_excel(p["ahp"], "SPSS").set_index("code")
    pd.testing.assert_frame_equal(a, source.loc[L.CODES])
    for name in ["items", "ipa", "gap3", "gap4", "sensitivity"]:
        result = pd.read_csv(out / "tables" / (name + ".csv"))
        np.testing.assert_allclose(
            result.weight, result.code.map(a.weight), rtol=0, atol=1e-15
        )


def test_cluster(tmp_path):
    a = L.weights(p["ahp"])
    g = L.clusters(p["cluster"], a)
    assert g.index.equals(a.index)
    z = g.groupby("类别").综合权重.transform("mean")
    np.testing.assert_allclose(z, g.聚类中心, atol=1e-6)
    np.testing.assert_allclose(abs(z - a.weight), g.与中心的距离, atol=1e-6)
    g.iloc[0, -1] += 0.02
    g.to_csv(tmp_path / "bad.csv", index_label="编号")
    with pytest.raises(ValueError, match="与中心的距离"):
        L.clusters(tmp_path / "bad.csv", a)


def test_weighted_missing():
    p = pd.Series([2, 4])
    w = pd.Series([0.1, 0.3])
    assert weighted(p, w) == pytest.approx(3.5)
    assert np.isnan(weighted(pd.Series([np.nan, 4]), w))
    assert gap(p, w, 3).U.tolist() == [0.1, 0]
    assert gap(p, w, 1).share.isna().all()


def test_ties():
    d = pd.DataFrame(
        {
            "mean": [3, 3],
            "weight": [0.5, 0.5],
            "类别": ["中权重"] * 2,
            "rho": [0.25, 0.25],
        }
    )
    a = classify(d)
    assert a.expert_3.eq("高权重·高绩效").all()
    assert a.assoc_rel.eq("高关联·高绩效").all()
    assert a.tier_rel.eq("中权重·高绩效").all()


def test_alpha():
    assert alpha([[1, 1], [2, 2], [3, 3], [np.nan, 4]]) == pytest.approx(1)
    assert np.isnan(alpha([[1], [2]]))
    assert np.isnan(alpha([[1, 2], [1, 3]]))
    assert np.isnan(alpha([[1, 2], [2, 1]]))
    # item variances 1 and 1, total variance 3
    assert alpha([[1, 1], [2, 3], [3, 2]]) == pytest.approx(2 / 3)


@pytest.mark.parametrize("x", [[[1, 1], [2, 2], [3, 3]], [[1, 2], [1, 3], [1, 4]]])
def test_kmo_undefined(x):
    table, msa, _ = suitability(pd.DataFrame(x))
    assert msa.isna().all() and table.reason.iloc[0] and table.KMO.isna().all()


def test_missing_sources():
    log = {"notes": []}
    tables = compute(
        dict(p, ahp=None, freq=None, cluster=None), dict(cfg, bootstrap=10), log
    )
    assert "association" in tables and "gap4" not in tables and len(log["notes"]) >= 3


def test_exported_numbers(data):
    def read(k):
        return pd.read_csv(out / "tables" / f"{k}.csv", index_col=0)

    items = read("items")
    raw = data[list(range(7, 24))].astype(float).to_numpy()
    w = L.weights(p["ahp"]).weight.values
    np.testing.assert_allclose(items["mean"], raw.mean(0))
    scores = read("scores")
    assert scores.at["AHP", "mean"] == pytest.approx((raw * w).sum() / len(raw))
    assert scores.at["Q6", "mean"] == pytest.approx(data[6].astype(float).mean())
    r = read("association").sort_values("p")
    q = np.minimum.accumulate((r.p.values * len(r) / np.arange(1, len(r) + 1))[::-1])[
        ::-1
    ]
    np.testing.assert_allclose(r.bh_q, np.minimum(q, 1))
    assert len(read("sensitivity")) == 6 * len(w)
    assert np.isclose(read("gap4").share.sum(), 1)
    assert read("review_template")["评审编号"].isna().all()


def test_delivery():
    log = json.loads((out / "logs/run.json").read_text("utf8"))
    assert len(log["figures"]) == 19
    for f in log["figures"]:
        name = f["file"]
        root = out / "figures"
        xml = ET.parse(root / "svg" / (name + ".svg"))
        svg_text = "".join(xml.getroot().itertext())
        assert (
            "西安交通大学创新港" not in svg_text
            and "米兰楼室内公共自习空间" not in svg_text
        )
        assert f["title"] in svg_text
        for patch in ("patch_1", "patch_2"):
            path = xml.find(f".//*[@id='{patch}']/{{*}}path")
            assert "fill: #ffffff" in path.get("style", "").lower()
        assert "MILAN" not in svg_text and "数据表" not in svg_text
        assert not re.search(r"图\s*\d+\s*/", svg_text)
        if 10 <= int(name[:2]) <= 14:
            tier = name.startswith("12")
            opacity = "opacity: 0.09" if tier else "opacity: 0.08"
            fills = [
                el.get("style", "").lower()
                for el in xml.iter()
                if opacity in el.get("style", "")
            ]
            assert len(fills) == (6 if tier else 4)
            for color in ["#a94740", "#346581", "#658573", "#a67c40"]:
                assert any(color in style for style in fills)
        with Image.open(root / "png" / (name + ".png")) as im:
            assert im.convert("RGBA").getpixel((0, 0)) == (255, 255, 255, 255)
            header = im.crop(
                (im.width // 2, 0, im.width, int(im.info["dpi"][1] * 0.48))
            )
            assert all(channel == (255, 255) for channel in header.getextrema())
        with Image.open(root / "png" / (name + ".png")) as im:
            assert min(im.info["dpi"]) >= 300 and im.width > 3000
            im.verify()
        pdf = (root / "pdf" / (name + ".pdf")).read_bytes()
        assert pdf.startswith(b"%PDF") and b"/FontFile2" in pdf
    for f in (out / "tables").glob("*.csv"):
        assert f.read_bytes().startswith(b"\xef\xbb\xbf")
        assert not {"序号", "来自IP", "来源详情", "提交答卷时间"}.intersection(
            pd.read_csv(f, nrows=0).columns
        )
    for md in (out / "reports").glob("*.md"):
        for link in re.findall(r"\]\(([^)]+)\)", md.read_text("utf8")):
            assert (md.parent / link).is_file()
