"""Product-interest profiles per RFM segment (proposal §3, Track A NLP).

Owner: Affan Ali. Uses the preprocessing chosen in
notebooks/05_product_text_analysis.ipynb (lower-case, keep letters and
digits, small stopword list, stemming off) and applies it to customers:

1. each purchasing customer becomes one document: the product-name tokens
   of every unit they bought (a line with quantity 3 counts three times);
2. TF-IDF is fitted across customers, so words bought by almost everyone
   get a low weight;
3. a segment's profile is the mean TF-IDF of its customers: top terms
   (what it buys most) and distinctive terms (lift over all customers).

Why not one document per segment: every segment buys all 38 products, so
each term would get the same IDF and every segment the same top words.

Product names describe purchasing themes only; nothing is inferred about
sentiment (proposal scope). Run from the project root:
    python -m src.text_profiler
"""
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from src.rfm_analysis import NO_PURCHASE, SEGMENT_ORDER

STOPWORDS = ["the", "a", "an", "and", "of", "with", "for"]      # notebook 05, section 8
TOKEN_PATTERN = r"(?u)\b\w+\b"                                  # keeps "a5", "2", "6"
MIN_LIFT_MARGIN = 0.005    # "more than others" needs >= 0.5% over-representation, not rounding noise


def clean_text(text):
    """Lower-case; keep letters and digits; collapse spaces (notebook 05, section 4)."""
    text = str(text).lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def stem_word(word):
    """Simple plural rule from notebook 05 (jars -> jar, but glass stays glass)."""
    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


class TextProfiler:
    """TF-IDF on product names: one document per customer, profiles per group."""

    def __init__(self, phrases=False, use_stemming=False, stopwords=None):
        self.phrases = phrases         # True: two-word phrases inside each product name
        self.use_stemming = use_stemming
        self.stopwords = set(STOPWORDS if stopwords is None else stopwords)
        self.vectorizer = None
        self.matrix = None
        self.documents = None          # pd.Series: customer_id -> document text
        self.groups = None             # pd.Series: customer_id -> group (e.g. segment)
        self.segment_terms = {}        # group -> [(term, mean tfidf), ...]

    def preprocess(self, text):
        """Product name -> list of tokens."""
        tokens = re.findall(r"[a-z0-9]+", clean_text(text))
        tokens = [t for t in tokens if t not in self.stopwords]
        if self.use_stemming:
            tokens = [stem_word(t) for t in tokens]
        return tokens

    def build_documents(self, transactions, labels, exclude=(NO_PURCHASE,)):
        """One document per customer; labels maps customer_id -> group."""
        needed = {"customer_id", "product_name", "quantity"}
        missing = needed - set(transactions.columns)
        if missing:
            raise ValueError(f"transactions are missing columns: {sorted(missing)}")
        groups = labels.dropna()
        groups = groups[~groups.isin(list(exclude))]
        lines = transactions.loc[transactions["customer_id"].isin(groups.index)]
        if lines.empty:
            raise ValueError("No purchased products to profile")

        token_text = {name: " ".join(self._terms(name)) for name in lines["product_name"].unique()}
        unit_text = [" ".join([token_text[name]] * int(qty))
                     for name, qty in zip(lines["product_name"], lines["quantity"])]
        documents = (pd.Series(unit_text, index=lines.index)
                     .groupby(lines["customer_id"].to_numpy()).agg(" ".join))
        self.documents = documents
        self.groups = groups.reindex(documents.index)
        return documents

    def _terms(self, name):
        tokens = self.preprocess(name)
        if not self.phrases:
            return tokens
        # "Dotted Notebook A5" -> dotted_notebook, notebook_a5 (never across products)
        return [f"{a}_{b}" for a, b in zip(tokens, tokens[1:])]

    def fit_transform(self, documents=None):
        """TF-IDF matrix (customers x terms)."""
        documents = self.documents if documents is None else documents
        if documents is None or len(documents) == 0:
            raise RuntimeError("TextProfiler: call build_documents() first")
        self.documents = documents
        self.vectorizer = TfidfVectorizer(token_pattern=TOKEN_PATTERN, lowercase=False,
                                          sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform(documents.tolist())
        return self.matrix

    def group_profiles(self):
        """Mean TF-IDF per group (groups x terms)."""
        if self.matrix is None:
            raise RuntimeError("TextProfiler: call fit_transform() first")
        terms = [term.replace("_", " ") for term in self.vectorizer.get_feature_names_out()]
        dense = pd.DataFrame(self.matrix.toarray(), index=self.documents.index, columns=terms)
        profiles = dense.groupby(self.groups.to_numpy()).mean()
        order = [s for s in SEGMENT_ORDER if s in profiles.index] or sorted(profiles.index)
        return profiles.reindex(order)

    def top_terms(self, n=5):
        """Highest mean TF-IDF per group: what the group buys most."""
        table = self._rank(self.group_profiles(), n, "tfidf")
        self.segment_terms = {g: list(zip(rows["term"], rows["tfidf"]))
                              for g, rows in table.groupby("segment", sort=False)}
        return table

    def distinctive_terms(self, n=5, min_share=0.01):
        """Terms that make up a larger share of a group's profile than of all customers'.

        Each profile is turned into shares (sum = 1) first, so groups that
        simply buy more items are not favoured. lift > 1 = over-represented;
        only those terms are returned. Terms below min_share of the group's
        profile are skipped so rare words cannot win on noise.
        """
        profiles = self.group_profiles()
        shares = profiles.div(profiles.sum(axis=1), axis=0)
        overall = pd.Series(self.matrix.toarray().mean(axis=0), index=profiles.columns)
        overall = overall / overall.sum()
        lift = shares.div(overall, axis=1).where((shares >= min_share) & (shares.gt(0)))
        return self._rank(lift.where(lift > 1 + MIN_LIFT_MARGIN), n, "lift")

    @staticmethod
    def _rank(table, n, score_name):
        rows = []
        for group, scores in table.iterrows():
            scores = scores.dropna()
            scores = scores[scores > 0].sort_index().sort_values(ascending=False, kind="stable")
            rows += [{"segment": group, "rank": rank, "term": term, score_name: round(float(v), 4)}
                     for rank, (term, v) in enumerate(scores.head(n).items(), start=1)]
        return pd.DataFrame(rows, columns=["segment", "rank", "term", score_name])


def category_mix(transactions, customer_rfm):
    """Share (%) of purchased units per category, for each purchasing segment."""
    lines = transactions.merge(customer_rfm[["customer_id", "segment"]], on="customer_id")
    lines = lines.loc[lines["segment"] != NO_PURCHASE]
    table = pd.crosstab(lines["segment"], lines["category"], values=lines["quantity"],
                        aggfunc="sum", normalize="index").mul(100).round(1)
    return table.reindex([s for s in SEGMENT_ORDER if s in table.index])


@dataclass
class TextProfileResult:
    top_terms: pd.DataFrame        # segment, rank, term, tfidf  (what each group buys most)
    distinctive: pd.DataFrame      # segment, rank, term, lift, product (bought more than others)
    phrases: pd.DataFrame          # segment, rank, term, lift, product (two-word phrases)
    category_mix: pd.DataFrame = None   # segment x category, % of units


def profile_groups(transactions, labels, top_n=5, exclude=(NO_PURCHASE,)):
    """Text profiles for any customer grouping (labels: customer_id -> group)."""
    words = TextProfiler()
    words.build_documents(transactions, labels, exclude)
    words.fit_transform()
    phrases = TextProfiler(phrases=True)
    phrases.build_documents(transactions, labels, exclude)
    phrases.fit_transform()
    products = transactions["product_name"].drop_duplicates().sort_values()
    return TextProfileResult(words.top_terms(top_n),
                             _with_products(words.distinctive_terms(top_n), products, words),
                             _with_products(phrases.distinctive_terms(top_n), products, words))


def _with_products(table, product_names, profiler):
    """Add the product a term comes from; empty when the term is in several products."""
    def product_for(term):
        matches = [name for name in product_names
                   if f" {term} " in f" {' '.join(profiler.preprocess(name))} "]
        return matches[0] if len(matches) == 1 else None
    return table.assign(product=table["term"].map(product_for))


def profile_segments(transactions, customer_rfm, top_n=5):
    """Text profiles and category mix for every purchasing RFM segment."""
    labels = customer_rfm.set_index("customer_id")["segment"]
    result = profile_groups(transactions, labels, top_n)
    result.category_mix = category_mix(transactions, customer_rfm)
    return result


def transactions_from_context(context):
    """Delivered order lines with product details, from the CLI context."""
    loader = getattr(context, "loader", None)
    if loader is not None and loader.transactions is not None:
        return loader.transactions
    data = context.data
    lines = data["order_items"].merge(context.rfm_orders[["order_id", "customer_id"]],
                                      on="order_id", how="inner")
    return lines.merge(data["products"][["product_id", "product_name", "category"]],
                       on="product_id", how="left")


def output_dir(settings):
    """outputs/nlp next to outputs/rfm."""
    return Path(settings["paths"]["rfm_output"]).parent / "nlp"


def export(result, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    paths = {
        "top_terms": folder / "segment_top_terms.csv",
        "distinctive": folder / "segment_distinctive_terms.csv",
        "phrases": folder / "segment_distinctive_phrases.csv",
        "category_mix": folder / "segment_category_mix.csv",
    }
    result.top_terms.to_csv(paths["top_terms"], index=False)
    result.distinctive.to_csv(paths["distinctive"], index=False)
    result.phrases.to_csv(paths["phrases"], index=False)
    result.category_mix.to_csv(paths["category_mix"])
    return paths


def run_from_cli(context):
    """Menu option 8."""
    result = profile_segments(transactions_from_context(context), context.customer_rfm)
    context.text_profile_result = result
    paths = export(result, output_dir(context.settings))

    out = context.output
    out("Product interests per segment (TF-IDF on each customer's purchased product names)")
    out("  most bought = highest mean TF-IDF; more than others = lift vs all customers")
    for segment, group in result.top_terms.groupby("segment", sort=False):
        distinct = result.distinctive.loc[result.distinctive["segment"] == segment]
        phrases = result.phrases.loc[result.phrases["segment"] == segment, "term"].head(2)
        out(f"\n  {segment}")
        out(f"    most bought:      {', '.join(group['term'])}")
        out("    more than others: " + ", ".join(
            f"{term} ({lift:.2f}x)" for term, lift in zip(distinct["term"], distinct["lift"])))
        out(f"    phrases:          {'; '.join(phrases)}")
    out("\nLargest category shares per segment (% of units bought):")
    for segment, row in result.category_mix.iterrows():
        top = row.sort_values(ascending=False).head(2)
        out(f"  {segment:<16} " + ", ".join(f"{cat} {share:.1f}%" for cat, share in top.items()))
    out(f"\nWrote text profiles to {paths['top_terms'].parent}")


if __name__ == "__main__":
    from src.cli import RFMCli
    from src.config import load_settings

    app = RFMCli(load_settings(), input_func=lambda *_: "", output=print)
    app.run_rfm()
    run_from_cli(app.context)
