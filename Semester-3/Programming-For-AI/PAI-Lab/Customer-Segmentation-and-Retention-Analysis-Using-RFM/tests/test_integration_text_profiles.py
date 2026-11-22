"""End-to-end NLP profiles on the real generated dataset.

Validates the method on a pattern the generator plants on purpose
(category preference by age group, docs/DATA_DICTIONARY.md), then checks
the per-segment profiles. Reuses the session fixtures of test_integration.py.
"""
import pytest

from src.data_loader import DataLoader
from src.text_profiler import clean_text, profile_groups, profile_segments
from tests.test_integration import batch_outputs, generated  # noqa: F401  (fixtures)

pytestmark = pytest.mark.integration


@pytest.fixture(scope="session")
def loader(generated):  # noqa: F811
    _, settings = generated
    return DataLoader(settings["paths"]["raw_data"]).run()


def test_loader_on_real_data(loader):
    assert loader.report["duplicate_order_rows_removed"] == 30
    assert loader.report["orders_with_subtotal_mismatch"] == 0
    assert loader.report["customer_cleaning"]["cities_fixed"] == 36
    assert loader.report["customer_cleaning"]["distinct_cities"] == 14
    assert loader.report["delivered_order_lines"] == 16083
    assert len(loader.rfm_orders) == 7784


def test_method_recovers_planted_age_preferences(loader):
    labels = loader.customers.set_index("customer_id")["age_group"]
    result = profile_groups(loader.transactions, labels, top_n=6, exclude=())
    terms = result.distinctive.groupby("segment")["term"].apply(set)
    assert terms["18-24"] & {"notebook", "pen", "gel", "organizer", "dotted"}   # stationery
    assert terms["25-34"] & {"charger", "wireless", "roller", "bottle"}        # electronics/fitness
    assert terms["55+"] & {"pillowcase", "silk", "duvet", "sheet", "cotton"}    # bedding


def test_segment_profiles_on_real_data(loader, batch_outputs):  # noqa: F811
    _, customers, _ = batch_outputs
    result = profile_segments(loader.transactions, customers)
    segments = ["Champions", "Loyal", "New", "At Risk", "Inactive", "Needs Attention"]
    assert list(result.top_terms["segment"].unique()) == segments
    assert list(result.category_mix.index) == segments
    assert (result.distinctive["lift"] > 1).all()
    assert result.category_mix.sum(axis=1).round(0).eq(100).all()

    names = [clean_text(n) for n in loader.tables["products"]["product_name"]]
    for phrase in result.phrases["term"]:                      # never across two products
        assert any(phrase in name for name in names), phrase
