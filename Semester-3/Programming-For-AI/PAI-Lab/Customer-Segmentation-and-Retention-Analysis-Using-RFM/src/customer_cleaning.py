"""Customer table cleaning (moves the notebook 02 steps into reusable code).

- city: inconsistent case/whitespace (e.g. "SEATTLE ") mapped to the most
  common spelling of the same city
- gender: missing -> "Unknown"
- age: missing -> median age, flagged in `age_was_missing`
- age_group: missing -> derived from age with the dataset's bands

Customer rows are never dropped or reordered; the input is not modified.
"""
import pandas as pd

AGE_BINS = [0, 24, 34, 44, 54, float("inf")]
AGE_LABELS = ["18-24", "25-34", "35-44", "45-54", "55+"]
REQUIRED_COLUMNS = ["customer_id", "gender", "age", "age_group", "city"]


def normalise_city(cities):
    """Map every spelling of a city to its most common (canonical) form."""
    key = cities.astype("string").str.strip().str.casefold()
    stripped = cities.astype("string").str.strip()
    canonical = (
        pd.DataFrame({"key": key, "name": stripped})
        .groupby("key")["name"]
        .agg(lambda names: names.value_counts().index[0])
    )
    # A city seen only in capitals (e.g. "DUBAI") has no proper spelling to copy.
    canonical = canonical.map(lambda name: name.title() if name.isupper() else name)
    return key.map(canonical).astype(cities.dtype)


def age_group_for(ages):
    """Age band for each age (same bands as the generator / notebook 02)."""
    groups = pd.cut(ages, bins=AGE_BINS, labels=AGE_LABELS)
    return groups.astype("object")


def clean_customers(customers):
    """Return a cleaned copy of the customers table (same rows, same order)."""
    missing = [c for c in REQUIRED_COLUMNS if c not in customers.columns]
    if missing:
        raise ValueError(f"Customers table is missing columns: {missing}")
    if customers["customer_id"].isna().any():
        raise ValueError("Missing customer IDs found")
    if customers["customer_id"].duplicated().any():
        raise ValueError("Duplicate customer IDs found")

    cleaned = customers.copy()
    cleaned["city"] = normalise_city(cleaned["city"])
    cleaned["gender"] = cleaned["gender"].fillna("Unknown")

    cleaned["age_was_missing"] = cleaned["age"].isna()
    if cleaned["age"].notna().any():
        cleaned["age"] = cleaned["age"].fillna(cleaned["age"].median())
    cleaned["age_group"] = cleaned["age_group"].fillna(
        pd.Series(age_group_for(cleaned["age"]), index=cleaned.index))

    if (cleaned["age"] < 0).any():
        raise ValueError("Negative ages found")
    return cleaned


def cleaning_report(raw, cleaned):
    """Counts of what clean_customers() changed, for display and tests."""
    return {
        "customers": len(cleaned),
        "cities_fixed": int((raw["city"].astype("string") != cleaned["city"].astype("string")).sum()),
        "genders_filled": int(raw["gender"].isna().sum()),
        "ages_filled": int(cleaned["age_was_missing"].sum()),
        "age_groups_filled": int(raw["age_group"].isna().sum()),
        "distinct_cities": int(cleaned["city"].nunique()),
    }
