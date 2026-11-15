"""Unit tests for src/rfm_analysis.py — rules from docs/RFM_SPEC.md."""
import pandas as pd
import pytest

from src.rfm_analysis import (
    FALLBACK_SEGMENT, NO_PURCHASE, OUTPUT_COLUMNS, SEGMENT_ORDER,
    RFMAnalyzer, label_segments,
)
from tests.conftest import make_customers, make_orders


def by_id(table):
    return table.set_index("customer_id")


# ---------------------------------------------------------------- calculate()

class TestCalculate:
    def test_metrics_match_hand_calculation(self, small_orders):
        orders, customers = small_orders
        m = by_id(RFMAnalyzer().calculate(orders, customers))

        assert m.loc["C1", ["recency_days", "frequency", "monetary"]].tolist() == [1, 3, 60.00]
        assert m.loc["C2", ["recency_days", "frequency", "monetary"]].tolist() == [120, 1, 10.50]
        assert m.loc["C3", ["recency_days", "frequency", "monetary"]].tolist() == [273, 2, 200.25]

    def test_time_of_day_is_ignored(self, small_orders):
        orders, customers = small_orders
        m = by_id(RFMAnalyzer().calculate(orders, customers))
        # C1's last order is 2026-09-30 23:59 and C3's is 2026-01-01 00:01
        assert m.loc["C1", "last_order_date"] == pd.Timestamp("2026-09-30")
        assert m.loc["C3", "last_order_date"] == pd.Timestamp("2026-01-01")

    def test_non_buyer_is_kept(self, small_orders):
        orders, customers = small_orders
        m = by_id(RFMAnalyzer().calculate(orders, customers))
        assert len(m) == 4
        assert m.loc["C4", "frequency"] == 0
        assert m.loc["C4", "monetary"] == 0.0
        assert pd.isna(m.loc["C4", "recency_days"])
        assert pd.isna(m.loc["C4", "last_order_date"])

    def test_order_on_snapshot_day_has_zero_recency(self):
        orders = make_orders([("O1", "C1", "2026-10-01 15:00", 5.0)])
        m = RFMAnalyzer().calculate(orders, make_customers(["C1"]))
        assert m.loc[0, "recency_days"] == 0

    def test_order_after_snapshot_is_rejected(self):
        orders = make_orders([("O1", "C1", "2026-10-02 00:00", 5.0)])
        with pytest.raises(ValueError, match="after the snapshot"):
            RFMAnalyzer().calculate(orders, make_customers(["C1"]))

    def test_monetary_is_rounded_to_cents(self):
        orders = make_orders([("O1", "C1", "2026-01-01", 0.111), ("O2", "C1", "2026-01-02", 0.222)])
        m = RFMAnalyzer().calculate(orders, make_customers(["C1"]))
        assert m.loc[0, "monetary"] == 0.33

    def test_output_sorted_by_customer_id(self, small_orders):
        orders, customers = small_orders
        m = RFMAnalyzer().calculate(orders, customers.iloc[::-1])
        assert m["customer_id"].tolist() == ["C1", "C2", "C3", "C4"]

    def test_input_is_not_modified(self, small_orders):
        orders, customers = small_orders
        before = orders.copy()
        RFMAnalyzer().run(orders, customers)
        pd.testing.assert_frame_equal(orders, before)


class TestInputValidation:
    @pytest.mark.parametrize("change, message", [
        (lambda o: o.drop(columns="net_product_revenue"), "missing columns"),
        (lambda o: pd.concat([o, o.iloc[[0]]]), "duplicate order IDs"),
        (lambda o: o.assign(customer_id=["C9"] + o["customer_id"].tolist()[1:]), "unknown customer"),
        (lambda o: o.assign(net_product_revenue=[0.0] + o["net_product_revenue"].tolist()[1:]), "non-positive"),
        (lambda o: o.assign(order_id=[None] + o["order_id"].tolist()[1:]), "missing values"),
    ])
    def test_bad_orders_raise(self, small_orders, change, message):
        orders, customers = small_orders
        with pytest.raises(ValueError, match=message):
            RFMAnalyzer().calculate(change(orders), customers)

    def test_customers_without_id_column_raise(self, small_orders):
        orders, _ = small_orders
        with pytest.raises(ValueError, match="customer_id"):
            RFMAnalyzer().calculate(orders, pd.DataFrame({"id": ["C1"]}))

    @pytest.mark.parametrize("bins", [(1, 2, 3), (1, 3, 2, 5, 9), (2, 3, 4, 5, 6), (1, 1, 2, 3, 4)])
    def test_bad_frequency_bins_raise(self, bins):
        with pytest.raises(ValueError, match="frequency_bins"):
            RFMAnalyzer(frequency_bins=bins)

    def test_steps_must_run_in_order(self, small_orders):
        analyzer = RFMAnalyzer()
        for step in (analyzer.score, analyzer.assign_segments, analyzer.summary):
            with pytest.raises(RuntimeError):
                step()
        analyzer.calculate(*small_orders)
        with pytest.raises(RuntimeError):
            analyzer.assign_segments()


# -------------------------------------------------------------------- score()

def scored(orders, customers, **kwargs):
    analyzer = RFMAnalyzer(**kwargs)
    analyzer.calculate(orders, customers)
    return by_id(analyzer.score())


class TestScore:
    def test_frequency_bands(self):
        # F values and their expected scores from RFM_SPEC S2 (1 | 2 | 3-4 | 5-8 | 9+)
        expected = {1: 1, 2: 2, 3: 3, 4: 3, 5: 4, 8: 4, 9: 5, 28: 5}
        rows, ids = [], []
        for i, freq in enumerate(expected):
            cid = f"C{i}"
            ids.append(cid)
            rows += [(f"{cid}-{k}", cid, f"2026-0{1 + k % 9}-01", 10.0) for k in range(freq)]
        s = scored(make_orders(rows), make_customers(ids))
        actual = {int(s.loc[cid, "frequency"]): int(s.loc[cid, "f_score"]) for cid in ids}
        assert actual == expected

    def test_quintiles_are_equal_sized_and_ordered(self):
        # 10 buyers: C0 spends least and bought longest ago; C9 the reverse.
        rows = [(f"O{i}", f"C{i}", f"2026-0{i % 9 + 1}-{10 + i}", 10.0 * (i + 1)) for i in range(10)]
        s = scored(make_orders(rows), make_customers([f"C{i}" for i in range(10)]))
        assert s["m_score"].value_counts().to_dict() == {1: 2, 2: 2, 3: 2, 4: 2, 5: 2}
        assert s["r_score"].value_counts().to_dict() == {1: 2, 2: 2, 3: 2, 4: 2, 5: 2}
        assert s.loc["C9", "m_score"] == 5 and s.loc["C0", "m_score"] == 1

    def test_most_recent_customer_gets_highest_r_score(self, small_orders):
        s = scored(*small_orders)
        # recency: C1=1 (newest), C2=120, C3=273 (oldest)
        assert s.loc["C1", "r_score"] > s.loc["C2", "r_score"] > s.loc["C3", "r_score"]
        assert s.loc["C1", "r_score"] == 5 and s.loc["C3", "r_score"] == 2

    def test_ties_are_broken_by_customer_id(self):
        # Five buyers with identical values -> spread over 1..5; among tied
        # customers the smaller customer_id always gets the lower score.
        ids = ["C5", "C3", "C1", "C4", "C2"]
        rows = [(f"O{c}", c, "2026-05-01", 50.0) for c in ids]
        s = scored(make_orders(rows), make_customers(ids))
        assert s["m_score"].tolist() == [1, 2, 3, 4, 5]          # C1..C5
        assert s["r_score"].tolist() == [1, 2, 3, 4, 5]

    def test_scores_are_deterministic(self, small_orders):
        first = RFMAnalyzer().run(*small_orders)
        second = RFMAnalyzer().run(*small_orders)
        pd.testing.assert_frame_equal(first, second)

    def test_single_buyer_still_scores(self):
        s = scored(make_orders([("O1", "C1", "2026-01-01", 5.0)]), make_customers(["C1", "C2"]))
        assert s.loc["C1", ["r_score", "f_score", "m_score"]].tolist() == [5, 1, 5]

    def test_non_buyer_has_no_scores(self, small_orders):
        s = scored(*small_orders)
        assert s.loc["C4", ["r_score", "f_score", "m_score", "rfm_total"]].isna().all()

    def test_rfm_code_and_total(self, small_orders):
        s = scored(*small_orders)
        r, f, m = s.loc["C1", ["r_score", "f_score", "m_score"]]
        assert s.loc["C1", "rfm_code"] == f"{r}{f}{m}"
        assert s.loc["C1", "rfm_total"] == r + f + m


# ---------------------------------------------------------- assign_segments()

@pytest.mark.parametrize("r, f, m, segment", [
    (5, 5, 5, "Champions"),
    (4, 4, 4, "Champions"),        # boundary; also matches Loyal -> precedence
    (5, 4, 3, "Loyal"),            # M too low for Champions
    (3, 4, 1, "Loyal"),
    (3, 5, 5, "Loyal"),            # R too low for Champions
    (5, 1, 1, "New"),
    (4, 1, 5, "New"),
    (1, 3, 5, "At Risk"),
    (2, 5, 5, "At Risk"),          # frequent + valuable but gone quiet: not Loyal (R<3)
    (2, 2, 5, "Inactive"),
    (1, 1, 1, "Inactive"),
    (3, 2, 3, FALLBACK_SEGMENT),
    (4, 2, 2, FALLBACK_SEGMENT),
    (3, 1, 1, FALLBACK_SEGMENT),   # one order, mid recency: not New, not Inactive
    (4, 3, 4, FALLBACK_SEGMENT),
])
def test_segment_rules(r, f, m, segment):
    table = pd.DataFrame({"r_score": [r], "f_score": [f], "m_score": [m]})
    assert label_segments(table)[0] == segment


def test_every_score_combination_gets_exactly_one_known_segment():
    grid = pd.MultiIndex.from_product([range(1, 6)] * 3, names=["r_score", "f_score", "m_score"])
    table = grid.to_frame(index=False)
    labels = label_segments(table)
    assert len(labels) == 125
    assert set(labels) == set(SEGMENT_ORDER) - {NO_PURCHASE}


def test_assign_segments_end_to_end(small_orders):
    result = by_id(RFMAnalyzer().run(*small_orders))
    assert list(result.reset_index().columns) == OUTPUT_COLUMNS
    assert result.loc["C4", "segment"] == NO_PURCHASE
    assert result["segment"].isin(SEGMENT_ORDER).all()


# ------------------------------------------------------- summary() / export()

class TestResults:
    def test_summary_totals(self, small_orders):
        analyzer = RFMAnalyzer()
        analyzer.run(*small_orders)
        summary = analyzer.summary()

        assert summary["segment"].tolist() == SEGMENT_ORDER    # all segments, fixed order
        assert summary["customers"].sum() == 4
        assert summary["pct_customers"].sum() == pytest.approx(100)
        assert summary["pct_revenue"].sum() == pytest.approx(100)
        assert summary["revenue"].sum() == pytest.approx(270.75)
        assert summary["suggested_action"].notna().all()
        no_buy = summary.set_index("segment").loc[NO_PURCHASE]
        assert no_buy["customers"] == 1 and no_buy["revenue"] == 0

    def test_get_customer(self, small_orders):
        analyzer = RFMAnalyzer()
        analyzer.run(*small_orders)
        row = analyzer.get_customer("C2")
        assert row["frequency"] == 1 and row["monetary"] == 10.5
        with pytest.raises(KeyError):
            analyzer.get_customer("C999")

    def test_export_writes_contract_files(self, small_orders, tmp_path):
        analyzer = RFMAnalyzer()
        analyzer.run(*small_orders)
        paths = analyzer.export(tmp_path / "out")

        customers = pd.read_csv(paths["customers"], dtype={"rfm_code": str})
        assert customers.columns.tolist() == OUTPUT_COLUMNS
        assert len(customers) == 4
        assert customers.loc[0, "last_order_date"] == "2026-09-30"
        summary = pd.read_csv(paths["summary"])
        assert summary["customers"].sum() == 4

    def test_customer_metrics_returns_a_copy(self, small_orders):
        analyzer = RFMAnalyzer()
        analyzer.run(*small_orders)
        copy = analyzer.customer_metrics
        copy.loc[0, "segment"] = "tampered"
        assert analyzer.customer_metrics.loc[0, "segment"] != "tampered"

    def test_from_settings(self):
        settings = {"snapshot_date": "2026-01-01",
                    "rfm": {"frequency_bins": [1, 3, 5, 7, 9], "score_groups": 5}}
        analyzer = RFMAnalyzer.from_settings(settings)
        assert analyzer.snapshot_date == pd.Timestamp("2026-01-01")
        assert analyzer.frequency_bins == (1, 3, 5, 7, 9)
