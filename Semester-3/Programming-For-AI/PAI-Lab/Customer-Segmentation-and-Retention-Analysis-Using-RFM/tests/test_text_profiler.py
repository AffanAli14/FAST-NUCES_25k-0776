"""Tests for src/text_profiler.py (NLP product-interest profiles)."""
import types

import pandas as pd
import pytest

from src import text_profiler
from src.text_profiler import (
    TextProfiler, category_mix, clean_text, profile_groups, profile_segments, stem_word,
)
from tests.test_cli import run_menu


# --------------------------------------------------------- preprocessing

@pytest.mark.parametrize("name, tokens", [
    ("Glass Storage Jars (6)", ["glass", "storage", "jars", "6"]),
    ("Smart Plug (2-pack)", ["smart", "plug", "2", "pack"]),
    ("Dotted Notebook A5", ["dotted", "notebook", "a5"]),
    ("Set of Mugs and a Tray", ["set", "mugs", "tray"]),        # stopwords removed
])
def test_preprocess_matches_notebook_rules(name, tokens):
    assert TextProfiler().preprocess(name) == tokens


def test_clean_text():
    assert clean_text("  Noise-Cancel   Earbuds! ") == "noise cancel earbuds"


@pytest.mark.parametrize("word, stem", [("jars", "jar"), ("earbuds", "earbud"),
                                        ("glass", "glass"), ("mat", "mat")])
def test_stemming_rule(word, stem):
    assert stem_word(word) == stem


def test_optional_stemming():
    assert TextProfiler(use_stemming=True).preprocess("Glass Storage Jars") == ["glass", "storage", "jar"]


def test_phrases_stay_inside_one_product_name():
    profiler = TextProfiler(phrases=True)
    assert profiler._terms("Dotted Notebook A5") == ["dotted_notebook", "notebook_a5"]
    assert profiler._terms("Lamp") == []


# ------------------------------------------------- planted toy example

def toy_transactions():
    """Group A buys yoga mats, group B silk pillowcases; everyone buys coffee mugs."""
    rows = []
    for i in range(10):
        cid, group_product = (f"A{i}", "Yoga Mat") if i < 5 else (f"B{i}", "Silk Pillowcase")
        rows.append((cid, group_product, 2, "Fitness" if i < 5 else "Bedding"))
        rows.append((cid, "Ceramic Coffee Mug", 1, "Kitchen"))
    tx = pd.DataFrame(rows, columns=["customer_id", "product_name", "quantity", "category"])
    labels = pd.Series({cid: cid[0] for cid in tx["customer_id"].unique()})
    return tx, labels


def test_documents_repeat_tokens_by_quantity():
    tx, labels = toy_transactions()
    profiler = TextProfiler()
    docs = profiler.build_documents(tx, labels)
    assert len(docs) == 10
    assert docs["A0"].split().count("yoga") == 2 and docs["A0"].split().count("coffee") == 1
    assert profiler.groups["A0"] == "A"


def test_distinctive_terms_find_the_planted_interests():
    tx, labels = toy_transactions()
    result = profile_groups(tx, labels, top_n=3, exclude=())
    distinct = result.distinctive.groupby("segment")["term"].apply(set)
    assert distinct["A"] == {"yoga", "mat"}
    assert distinct["B"] == {"silk", "pillowcase"}
    assert (result.distinctive["lift"] > 1).all()
    assert "coffee" not in set(result.distinctive["term"])          # bought by everyone
    assert set(result.phrases["term"]) == {"yoga mat", "silk pillowcase"}


def test_top_terms_rank_highest_scores_first():
    tx, labels = toy_transactions()
    profiler = TextProfiler()
    profiler.build_documents(tx, labels, exclude=())
    profiler.fit_transform()
    top = profiler.top_terms(5)
    for _, rows in top.groupby("segment"):
        assert rows["tfidf"].is_monotonic_decreasing
        assert rows["rank"].tolist() == list(range(1, len(rows) + 1))
    assert set(profiler.segment_terms) == {"A", "B"}


def test_excluded_groups_are_left_out():
    tx, labels = toy_transactions()
    docs = TextProfiler().build_documents(tx, labels, exclude=("B",))
    assert set(docs.index) == {f"A{i}" for i in range(5)}


def test_errors():
    tx, labels = toy_transactions()
    with pytest.raises(ValueError, match="missing columns"):
        TextProfiler().build_documents(tx.drop(columns="quantity"), labels)
    with pytest.raises(ValueError, match="No purchased products"):
        TextProfiler().build_documents(tx, labels, exclude=("A", "B"))
    with pytest.raises(RuntimeError, match="build_documents"):
        TextProfiler().fit_transform()
    with pytest.raises(RuntimeError, match="fit_transform"):
        TextProfiler().top_terms()


def test_category_mix_rows_sum_to_100():
    tx, labels = toy_transactions()
    rfm = pd.DataFrame({"customer_id": labels.index,
                        "segment": ["Champions"] * 5 + ["New"] * 5})
    mix = category_mix(tx, rfm)
    assert list(mix.index) == ["Champions", "New"]              # SEGMENT_ORDER
    assert mix.sum(axis=1).round(0).tolist() == [100, 100]
    assert mix.loc["Champions", "Fitness"] == pytest.approx(66.7)


# ------------------------------------------------------ CLI integration

def test_profile_segments_and_export(tmp_path):
    tx, labels = toy_transactions()
    rfm = pd.DataFrame({"customer_id": labels.index,
                        "segment": ["Champions"] * 5 + ["At Risk"] * 5})
    result = profile_segments(tx, rfm, top_n=3)
    paths = text_profiler.export(result, tmp_path / "nlp")
    assert all(path.is_file() for path in paths.values())
    assert set(pd.read_csv(paths["distinctive"])["segment"]) == {"Champions", "At Risk"}


def test_context_without_loader_builds_transactions():
    tx, labels = toy_transactions()
    context = types.SimpleNamespace(
        loader=None, rfm_orders=pd.DataFrame({"order_id": ["O1"], "customer_id": ["C1"]}),
        data={"order_items": pd.DataFrame({"order_id": ["O1"], "product_id": ["P1"], "quantity": [2]}),
              "products": pd.DataFrame({"product_id": ["P1"], "product_name": ["Yoga Mat"],
                                        "category": ["Fitness"]})})
    lines = text_profiler.transactions_from_context(context)
    assert lines.loc[0, "product_name"] == "Yoga Mat" and lines.loc[0, "customer_id"] == "C1"


def test_menu_option_8_runs_and_writes_files(tiny_project):
    text, app = run_menu(tiny_project, "8", "0")
    assert "not available" not in text.split("Choose an option:", 1)[1]
    assert "Product interests per segment" in text
    out_dir = app.context.settings["paths"]["rfm_output"].parent / "nlp"
    assert (out_dir / "segment_top_terms.csv").is_file()
    assert app.context.text_profile_result is not None
