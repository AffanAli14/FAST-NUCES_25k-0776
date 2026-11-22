"""Data-quality tests for src/customer_cleaning.py."""
import pandas as pd
import pytest

from src.customer_cleaning import age_group_for, clean_customers, cleaning_report, normalise_city


def customers(**overrides):
    base = {
        "customer_id": ["C1", "C2", "C3", "C4", "C5"],
        "gender": ["Female", None, "Male", "Non-binary", None],
        "age": [22.0, None, 40.0, 60.0, 31.0],
        "age_group": ["18-24", None, "35-44", "55+", None],
        "city": ["Seattle", "SEATTLE ", " seattle", "London", "DUBAI "],
    }
    base.update(overrides)
    return pd.DataFrame(base)


def test_city_spellings_map_to_canonical_name():
    cleaned = clean_customers(customers())
    assert cleaned["city"].tolist() == ["Seattle", "Seattle", "Seattle", "London", "Dubai"]


def test_most_common_spelling_wins():
    cities = pd.Series(["New York", "New York", "NEW YORK ", "new york"])
    assert normalise_city(cities).tolist() == ["New York"] * 4


def test_missing_gender_becomes_unknown():
    cleaned = clean_customers(customers())
    assert cleaned["gender"].tolist() == ["Female", "Unknown", "Male", "Non-binary", "Unknown"]


def test_missing_age_filled_with_median_and_flagged():
    cleaned = clean_customers(customers())
    assert cleaned.loc[1, "age"] == pytest.approx(35.5)          # median of 22, 40, 60, 31
    assert cleaned["age_was_missing"].tolist() == [False, True, False, False, False]


def test_missing_age_group_derived_from_age():
    cleaned = clean_customers(customers())
    assert cleaned["age_group"].tolist() == ["18-24", "35-44", "35-44", "55+", "25-34"]


@pytest.mark.parametrize("age, group", [(18, "18-24"), (24, "18-24"), (25, "25-34"),
                                        (44, "35-44"), (54, "45-54"), (55, "55+"), (72, "55+")])
def test_age_band_boundaries(age, group):
    assert age_group_for(pd.Series([float(age)])).iloc[0] == group


def test_existing_values_and_rows_are_kept():
    raw = customers()
    cleaned = clean_customers(raw)
    assert cleaned["customer_id"].tolist() == raw["customer_id"].tolist()
    assert cleaned.loc[3, "age_group"] == "55+" and cleaned.loc[0, "gender"] == "Female"
    assert cleaned.drop(columns="age_was_missing").notna().all().all()


def test_input_is_not_modified():
    raw = customers()
    before = raw.copy()
    clean_customers(raw)
    pd.testing.assert_frame_equal(raw, before)


def test_cleaning_report_counts():
    raw = customers()
    report = cleaning_report(raw, clean_customers(raw))
    assert report == {"customers": 5, "cities_fixed": 3, "genders_filled": 2, "ages_filled": 1,
                      "age_groups_filled": 2, "distinct_cities": 3}


@pytest.mark.parametrize("change, message", [
    (lambda df: df.drop(columns="city"), "missing columns"),
    (lambda df: df.assign(customer_id=["C1", "C1", "C3", "C4", "C5"]), "Duplicate customer IDs"),
    (lambda df: df.assign(customer_id=[None, "C2", "C3", "C4", "C5"]), "Missing customer IDs"),
])
def test_invalid_customers_raise(change, message):
    with pytest.raises(ValueError, match=message):
        clean_customers(change(customers()))
