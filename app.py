"""
IS 445 Final Project, Part 3
Author: Panth Shah
Primary dataset: GemSnipe, Pokémon Card Sold-Price Reference by Grade (Zenodo, CC BY 4.0)
"""
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

# ---------------------------------------------------------------- settings / links
REPO_URL = "https://github.com/PantsAreCool/is445-final-project"
ZENODO_URL = "https://zenodo.org/records/22124729"
CSV_URL = "https://zenodo.org/records/22124729/files/gemsnipe-card-sold-price-reference.csv?download=1"
DATA_DIR = Path(__file__).parent / "data"

st.set_page_config(page_title="The Perfect-10 Premium", page_icon="🃏", layout="centered")
st.markdown("""<style>
.block-container, [data-testid="stMainBlockContainer"] {max-width: 900px;}
</style>""", unsafe_allow_html=True)

AXIS = dict(labelFontSize=13, titleFontSize=14)
TITLE = dict(fontSize=17, subtitleFontSize=13, anchor="start")


# ---------------------------------------------------------------- data
@st.cache_data
def load_cards():
    try:
        df = pd.read_csv(DATA_DIR / "gemsnipe-card-sold-price-reference.csv", dtype={"local_id": str})
    except FileNotFoundError:
        df = pd.read_csv(CSV_URL, dtype={"local_id": str})

    # gem-mint premium: computed from the price columns (the dataset's own multiple column  does not match its prices for 122 cards; see the Part 1 notebook)
    df["ratio_10_9"] = df["psa10_price_usd"] / df["psa9_price_usd"]

    series = df["tcgdex_id"].str.split("-").str[0].str.extract(r"^([a-z]+)")[0]
    era_map = {
        **dict.fromkeys(["base", "basep", "gym", "neo", "si", "lc", "ecard"], "1999–2003 (original era)"),
        "ex": "2003–07 (EX)",
        **dict.fromkeys(["pl", "hgss", "ru", "bw"], "2007–13 (DP to Black & White)"),
        **dict.fromkeys(["xy", "xyp", "g"], "2014–16 (XY)"),
        **dict.fromkeys(["sm", "smp", "sma"], "2017–19 (Sun & Moon)"),
        **dict.fromkeys(["swsh", "swshp", "cel"], "2020–23 (Sword & Shield)"),
        **dict.fromkeys(["sv", "svp"], "2023–25 (Scarlet & Violet)"),
        "me": "2025– (Mega Evolution)",
    }
    df["era"] = series.map(era_map)
    big = {"1999–2003 (original era)": "Vintage (1999–2003)",
           "2020–23 (Sword & Shield)": "Modern (2020 on)",
           "2023–25 (Scarlet & Violet)": "Modern (2020 on)",
           "2025– (Mega Evolution)": "Modern (2020 on)"}
    df["big_era"] = df["era"].map(big).fillna("Classic (2004–2019)")

    tiers = ["Under $100", "$100–250", "$250–500", "$500–1,500", "Over $1,500"]
    df["tier"] = pd.cut(df["psa9_price_usd"], [0, 100, 250, 500, 1500, np.inf], labels=tiers).astype(str)
    df["label"] = df["name"] + " · " + df["set_name"] + " #" + df["local_id"]
    return df, list(dict.fromkeys(era_map.values())), tiers


@st.cache_data
def load_context():
    vol = pd.read_csv(DATA_DIR / "context_grading_volume.csv")
    pki = pd.read_csv(DATA_DIR / "context_pokeinvest_premiums.csv")
    return vol, pki


df, ERA_ORDER, TIER_ORDER = load_cards()
vol, pki = load_context()


# ---------------------------------------------------------------- charts
def grading_volume_chart():
    pick = alt.selection_point(fields=["category"], bind="legend")
    d = vol.assign(year=vol["year"].astype(str) + np.where(vol["estimated"], " (est.)", ""))
    base = alt.Chart(d).encode(
        x=alt.X("year:O", title="Year", axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("category:N", sort=["Trading card games (incl. Pokémon)", "Sports cards"]),
    )
    bars = base.mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
        y=alt.Y("cards_graded_millions:Q", title="Cards graded (millions)"),
        color=alt.Color("category:N", title=None,
                        sort=["Trading card games (incl. Pokémon)", "Sports cards"],
                        scale=alt.Scale(domain=["Trading card games (incl. Pokémon)", "Sports cards"],
                                        range=["#e4572e", "#5b7c99"]),
                        legend=alt.Legend(orient="top", labelFontSize=13, symbolSize=180, labelLimit=400)),
        opacity=alt.condition(pick, alt.value(1), alt.value(0.2)),
        tooltip=[alt.Tooltip("year:N", title="Year"), alt.Tooltip("category:N", title="Category"),
                 alt.Tooltip("cards_graded_millions:Q", title="Cards graded (millions)", format=".1f"),
                 alt.Tooltip("source:N", title="Source")],
    ).add_params(pick)
    text = base.mark_text(dy=-8, fontSize=13).encode(
        y="cards_graded_millions:Q", text=alt.Text("cards_graded_millions:Q", format=".1f"),
        opacity=alt.condition(pick, alt.value(1), alt.value(0.2)))
    return (bars + text).properties(
        width=620, height=330,
        title=alt.Title("Pokémon and other card games drove a grading boom",
                        subtitle="Cards graded per year by the major grading companies. Click a legend entry to highlight it.",
                        **TITLE),
    ).configure_axis(**AXIS).configure_view(stroke=None)


def central_dashboard():
    cells = (df.groupby(["era", "tier"])
               .agg(cards=("name", "size"), median_premium=("ratio_10_9", "median"),
                    median_psa10=("psa10_price_usd", "median"))
               .reset_index())
    pick = alt.selection_point(fields=["era", "tier"], name="cell")
    prem_scale = alt.Scale(scheme="orangered", domain=[1, 12])

    hb = alt.Chart(cells).encode(
        x=alt.X("tier:O", sort=TIER_ORDER, title="What a PSA 9 copy sells for",
                axis=alt.Axis(labelAngle=0, orient="top", labelOverlap=False, labelLimit=150)),
        y=alt.Y("era:O", sort=ERA_ORDER, title=None, axis=alt.Axis(labelLimit=220, minExtent=240, maxExtent=240)),
    )
    heat = hb.mark_rect(stroke="white", strokeWidth=2, cornerRadius=3).encode(
        color=alt.Color("median_premium:Q", scale=prem_scale,
                        title=["PSA 10 price ÷", "PSA 9 price"],
                        legend=alt.Legend(gradientLength=220, titleFontSize=13, labelFontSize=12)),
        opacity=alt.condition(pick, alt.value(1), alt.value(0.25)),
        tooltip=[alt.Tooltip("era:N", title="Printed"), alt.Tooltip("tier:N", title="PSA 9 price"),
                 alt.Tooltip("cards:Q", title="Cards"),
                 alt.Tooltip("median_premium:Q", title="Typical PSA 10 ÷ PSA 9", format=".1f"),
                 alt.Tooltip("median_psa10:Q", title="Typical PSA 10 price", format="$,.0f")],
    ).add_params(pick)
    heat_txt = hb.mark_text(fontSize=13).encode(
        text=alt.Text("median_premium:Q", format=".1f"),
        color=alt.condition("datum.median_premium > 7", alt.value("white"), alt.value("#222")),
    )
    driver = (heat + heat_txt).properties(
        width=460, height=340,
        title=alt.Title("① Click a square to pick a group of cards",
                        subtitle=["Number in each square = how many times more a perfect 10 sells for than a 9.",
                                  "Shift-click to add squares, double-click to start over."], **TITLE))

    ref = pd.DataFrame([{"psa9": x, "psa10": x * m, "m": m} for m in (1, 3, 10) for x in (20, 10000)])
    lines = alt.Chart(ref).mark_line(strokeDash=[5, 4], color="gray", clip=True).encode(
        x="psa9:Q", y="psa10:Q", detail="m:N")
    lab = alt.Chart(pd.DataFrame({"psa9": [5000] * 3, "psa10": [5000, 15000, 50000],
                                  "t": ["same price", "3× more", "10× more"]})).mark_text(
        align="left", dx=6, dy=12, color="gray", fontSize=12, fontWeight="bold").encode(
        x="psa9:Q", y="psa10:Q", text="t:N")
    pts = alt.Chart(df).mark_circle(size=110, opacity=0.85, stroke="white", strokeWidth=0.6).encode(
        x=alt.X("psa9_price_usd:Q", title="PSA 9 (near-perfect) price",
                scale=alt.Scale(type="log", domain=[20, 10000], nice=False),
                axis=alt.Axis(format="$,.0f", values=[20, 50, 100, 250, 500, 1000, 2500, 10000])),
        y=alt.Y("psa10_price_usd:Q", title="PSA 10 (perfect) price",
                scale=alt.Scale(type="log", domain=[100, 100000], nice=False),
                axis=alt.Axis(format="$,.0f", values=[100, 300, 1000, 3000, 10000, 30000, 100000])),
        color=alt.Color("psa10_confidence:O", title="How reliable is the PSA 10 price?",
                        sort=["low", "medium", "high"],
                        scale=alt.Scale(domain=["low", "medium", "high"], range=["#c6dbef", "#6baed6", "#08306b"]),
                        legend=alt.Legend(orient="bottom-right", fillColor="white", padding=8,
                                          titleFontSize=12, labelFontSize=12,
                                          labelExpr="datum.label == 'low' ? 'low (few sales)' : datum.label == 'high' ? 'high (many sales)' : datum.label")),
        tooltip=[alt.Tooltip("name:N", title="Card"), alt.Tooltip("set_name:N", title="Set"),
                 alt.Tooltip("era:N", title="Printed"),
                 alt.Tooltip("raw_price_usd:Q", title="Ungraded", format="$,.0f"),
                 alt.Tooltip("psa9_price_usd:Q", title="PSA 9", format="$,.0f"),
                 alt.Tooltip("psa10_price_usd:Q", title="PSA 10", format="$,.0f"),
                 alt.Tooltip("ratio_10_9:Q", title="PSA 10 ÷ PSA 9", format=".1f")],
    ).transform_filter(pick)
    scatter = (lines + lab + pts).properties(
        width=520, height=420,
        title=alt.Title("② Every card in your group: near-perfect vs. perfect price",
                        subtitle="Each dot is one card (hover for details). Higher above the gray lines = bigger jump for a 10.",
                        **TITLE))

    bars = alt.Chart(df).transform_filter(pick).transform_window(
        rank="row_number()", sort=[alt.SortField("ratio_10_9", order="descending")]
    ).transform_filter("datum.rank <= 12").mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("ratio_10_9:Q", title="PSA 10 price ÷ PSA 9 price"),
        y=alt.Y("label:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220, labelFontSize=12, minExtent=240, maxExtent=240)),
        color=alt.Color("ratio_10_9:Q", scale=prem_scale, legend=None),
        tooltip=[alt.Tooltip("label:N", title="Card"),
                 alt.Tooltip("psa9_price_usd:Q", title="PSA 9", format="$,.0f"),
                 alt.Tooltip("psa10_price_usd:Q", title="PSA 10", format="$,.0f"),
                 alt.Tooltip("ratio_10_9:Q", title="PSA 10 ÷ PSA 9", format=".1f")],
    ).properties(width=400, height=330,
                 title=alt.Title("③ The 12 biggest jumps in your group",
                                 subtitle="With nothing selected, this shows all 486 cards.", **TITLE))

    return alt.vconcat(driver, scatter, bars, spacing=45).configure_axis(**AXIS).configure_view(stroke=None)


def era_comparison_chart():
    mine = (df.groupby("big_era")["ratio_10_9"].agg(["median", "size"]).reset_index()
              .rename(columns={"big_era": "group", "median": "premium", "size": "cards"}))
    mine["source"] = "This article's data (GemSnipe, 486 cards)"
    theirs = pki[pki["table"] == "era"].rename(columns={"typical_psa10_over_psa9": "premium"})
    theirs = theirs[["group", "premium", "cards"]].assign(source="PokéInvest (2,964 cards)")
    d = pd.concat([mine, theirs])
    order = ["Vintage (1999–2003)", "Classic (2004–2019)", "Modern (2020 on)"]
    src = ["This article's data (GemSnipe, 486 cards)", "PokéInvest (2,964 cards)"]
    base = alt.Chart(d).encode(
        x=alt.X("group:N", sort=order, title="When the card was printed", axis=alt.Axis(labelAngle=0, labelLimit=250)),
        xOffset=alt.XOffset("source:N", sort=src))
    bars = base.mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
        y=alt.Y("premium:Q", title="Typical PSA 10 price ÷ PSA 9 price", scale=alt.Scale(domain=[0, 7])),
        color=alt.Color("source:N", sort=src, title=None,
                        scale=alt.Scale(domain=src, range=["#e4572e", "#7f7f7f"]),
                        legend=alt.Legend(orient="top", labelFontSize=13, symbolSize=180, labelLimit=400)),
        tooltip=[alt.Tooltip("source:N", title="Source"), alt.Tooltip("group:N", title="Printed"),
                 alt.Tooltip("premium:Q", title="Typical PSA 10 ÷ PSA 9", format=".1f"),
                 alt.Tooltip("cards:Q", title="Cards measured")])
    text = base.mark_text(dy=-8, fontSize=13).encode(
        y="premium:Q", text=alt.Text("premium:Q", format=".1f"))
    return (bars + text).properties(
        width=620, height=320,
        title=alt.Title("Two independent datasets, the same pattern",
                        subtitle="Median PSA 10 ÷ PSA 9 price by era. Newer cards have a much smaller jump.", **TITLE),
    ).configure_axis(**AXIS).configure_view(stroke=None)


def gem_rate_chart():
    d = pki[pki["table"] == "gem_rate"].rename(columns={"typical_psa10_over_psa9": "premium"})
    short = {"Under half of graded copies are 10s": "10s are rare|(under half of graded copies)",
             "Half or more of graded copies are 10s": "10s are common|(half or more of graded copies)"}
    d = d.assign(group=d["group"].map(short), lab=d["premium"].map("{:.1f}×".format))
    order = list(short.values())
    base = alt.Chart(d).encode(
        x=alt.X("group:N", sort=order, title=None,
                axis=alt.Axis(labelAngle=0, labelLimit=300, labelExpr="split(datum.label, '|')")))
    bars = base.mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, width=110).encode(
        y=alt.Y("premium:Q", title="Typical PSA 10 price ÷ PSA 9 price", scale=alt.Scale(domain=[0, 6.5])),
        color=alt.Color("group:N", sort=order, legend=None,
                        scale=alt.Scale(domain=order, range=["#b30000", "#fdbb84"])),
        tooltip=[alt.Tooltip("group:N", title="Group"), alt.Tooltip("cards:Q", title="Cards"),
                 alt.Tooltip("premium:Q", title="Typical PSA 10 ÷ PSA 9", format=".1f")])
    text = base.mark_text(dy=-12, fontSize=16, fontWeight="bold").encode(
        y="premium:Q", text="lab:N")
    return (bars + text).properties(
        width=460, height=300,
        title=alt.Title("When 10s are rare, they cost more",
                        subtitle="PokéInvest: 2,911 cards grouped by the share of graded copies that earned a 10", **TITLE),
    ).configure_axis(**AXIS).configure_view(stroke=None)


def ladder_chart(row):
    d = pd.DataFrame({"grade": ["Ungraded", "PSA 9 (near-perfect)", "PSA 10 (perfect)"],
                      "price": [row["raw_price_usd"], row["psa9_price_usd"], row["psa10_price_usd"]],
                      "sales": [row["raw_sample_count"], row["psa9_sample_count"], row["psa10_sample_count"]]})
    order = list(d["grade"])
    base = alt.Chart(d).encode(x=alt.X("grade:O", sort=order, title=None, axis=alt.Axis(labelAngle=0, labelLimit=250)))
    bars = base.mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, width=90).encode(
        y=alt.Y("price:Q", title="Median sold price (USD)", axis=alt.Axis(format="$,.0f")),
        color=alt.Color("grade:O", sort=order, legend=None,
                        scale=alt.Scale(domain=order, range=["#c6dbef", "#4292c6", "#08306b"])),
        tooltip=[alt.Tooltip("grade:N", title="Condition"), alt.Tooltip("price:Q", title="Median price", format="$,.2f"),
                 alt.Tooltip("sales:Q", title="Sales behind the median")])
    text = base.mark_text(dy=-10, fontSize=15, fontWeight="bold").encode(
        y="price:Q", text=alt.Text("price:Q", format="$,.0f"))
    return (bars + text).properties(
        width=560, height=300,
        title=alt.Title(row["name"], subtitle=f"{row['set_name']} #{row['local_id']} · printed {row['era']}", **TITLE),
    ).configure_axis(**AXIS).configure_view(stroke=None)


# ---------------------------------------------------------------- article
st.title("The Perfect-10 Premium")
st.markdown("#### Why a flawless Pokémon card can cost ten times more than an almost-flawless one, and why that gap is shrinking")
st.caption("By **Panth Shah** · IS 445 Final Project · December 2026")

st.markdown("""
Picture two copies of the same Pokémon card, sealed in identical plastic cases. One case says **9**, the other says **10**.
To most people they look exactly alike. Yet on eBay the "10" often sells for **five, ten, even fifteen times** as much as the "9".

Those numbers come from **grading**. Collectors mail their cards to a company called **PSA** (Professional Sports
Authenticator), where experts inspect each card for bent corners, scratches and off-center printing. PSA then seals the
card in a tamper-proof case with a score from 1 to 10. A **PSA 9** ("Mint") has a flaw or two you'd need a magnifying glass
to see. A **PSA 10** ("Gem Mint") is as close to perfect as it gets. This article looks at real sales of **486 of the
most-traded Pokémon cards** to answer one question: *how much is that last point worth, and why?*
""")

st.header("A hobby that exploded")
st.markdown("""
Card grading used to be a niche corner of the sports-card world. Then Pokémon happened. Since the pandemic-era
collecting boom, millions of people have started sending their cards in. By 2025, card games like Pokémon made up most
of all grading. PSA alone added nearly **6 million** brand-new PSA 10 Pokémon cards to the market in that single year.
Keep that flood of new 10s in mind, because it turns out to matter a lot.
""")
st.altair_chart(grading_volume_chart(), width="content")
st.caption("""
**Contextual chart 1, made by me** from GemRate's yearly "Grading Year in Review" totals for the major grading companies
(PSA, CGC, SGC, Beckett, and TAG in 2025). 2022 values are estimates I back-calculated from GemRate's reported 2023
growth rates. Sources: [Sports Illustrated, 2024](https://www.si.com/collectibles/news/psa-dominated-the-graded-card-market-again-in-2023),
[Sports Illustrated, 2025](https://www.si.com/collectibles/20-million-cards-were-graded-in-2024),
[Cllct, 2026](https://www.cllct.com/sports-collectibles/sports-cards/major-authenticators-graded-more-than-26-million-cards-in-2025),
[Sports Illustrated, 2025 (PSA 10 count)](https://www.si.com/collectibles/pokemon-powers-2025-psa-s-biggest-grading-year-in-company-history).
Colors are categorical because the two bars are different kinds of cards, not more or less of one thing.
""")

st.header("Explore the cards yourself")
st.markdown(f"""
The interactive chart below groups all 486 cards two ways. Each **row** is the era a card was printed in, from the original
1999 cards down to sets released in 2025. Each **column** is a price range, based on what a PSA 9 copy sells for, so cheap
cards are compared with cheap cards and expensive cards with expensive ones. The number in each square, and its color,
is the **typical jump** you pay for a 10. For example, "5.0" means a PSA 10 usually sells for five times the PSA 9 price.

**Click any square** and the two charts underneath show only those cards. The dot chart places each card by its PSA 9 price
(left to right) and PSA 10 price (bottom to top). Both axes are stretched so that each step is a multiple
(for example, \\$100 → \\$1,000 → \\$10,000), which lets cheap and expensive cards share one chart. The gray lines show where a 10 would cost
the same as a 9, three times more, or ten times more. The bar chart then names the cards in your group with the biggest jumps.
""")
st.altair_chart(central_dashboard(), width="content")
st.caption(f"""
**Main chart.** Data: GemSnipe, *Pokémon Card Sold-Price Reference by Grade* ([Zenodo, 2026]({ZENODO_URL}), CC BY 4.0), median eBay sold prices.
Squares and bars use a single light-to-dark orange-red scale because the jump is one quantity that only goes up.
Dot colors are light-to-dark blue because "price reliability" is ordered from low to high.
""")

st.header("Old cards, big jumps. New cards, small ones.")
st.markdown("""
Click your way down the rows and a clear pattern appears. For cards printed between about **2003 and 2016**, a PSA 10
typically sells for **7 to 9 times** the price of a PSA 9, and some of them for more than 15 times. For cards from the last
few years (the Sword & Shield, Scarlet & Violet and Mega Evolution eras) the jump is usually just **2.5 to 4 times**.
Price matters less than you might expect: within a single row the numbers stay in the same ballpark, though the very
priciest cards tend to have slightly smaller jumps.
In other words, *when* a card was printed tells you more about its "perfect-10 premium" than *how much* it costs.

You might wonder whether this is just a quirk of one dataset. To check, the chart below compares my 486 cards with a
completely separate study by the price-tracking site PokéInvest, which measured nearly 3,000 cards using sales from
several marketplaces. Using the same three age groups, both datasets tell the same story: vintage and mid-era cards carry
a premium of roughly 5 to 6 times, while modern cards sit at about 3 to 4.
""")
st.altair_chart(era_comparison_chart(), width="content")
st.caption("""
**Contextual chart 2, made by me.** Orange: my calculation from the GemSnipe dataset, grouped into PokéInvest's three
eras (my "Classic" group starts with the 2003 EX sets, so the cut-offs are approximate). Gray: PokéInvest (2026),
[*How Much More Is a PSA 10 Worth Than a PSA 9? Measured Across 2,964 Pokémon Cards*](https://www.pokeinvest.io/blog/psa-10-vs-psa-9-price-difference).
The two colors are categorical because they mark two different sources.
""")

st.header("The real reason: how rare a perfect copy is")
st.markdown("""
So why are old 10s so expensive? It comes down to **supply**. Cards from the early 2000s were printed with less
precise machines, shipped loose in packs, and then shuffled, traded and stored in shoeboxes by kids for twenty years.
Very few survived in perfect shape, so very few PSA 10s exist, and collectors compete for them. Modern cards come off the
press much cleaner, and today's collectors slide them straight into protective sleeves. A modern card sent to PSA has
roughly a coin-flip chance of earning a 10, which is why millions of new 10s appeared in 2025 alone.

PokéInvest's study measures this directly. It splits cards by their **gem rate**, the share of all graded copies that
earned a 10. When fewer than half of a card's graded copies are 10s, the 10 sells for about **5.4 times** the 9. When half or
more are 10s, the premium drops to about **2.6 times**. A perfect grade is only special when it's rare.
""")
st.altair_chart(gem_rate_chart(), width="content")
st.caption("""
**Contextual chart 3, made by me** from the gem-rate table in PokéInvest (2026),
[*How Much More Is a PSA 10 Worth Than a PSA 9?*](https://www.pokeinvest.io/blog/psa-10-vs-psa-9-price-difference).
Dark red = rare 10s (big premium), light orange = common 10s (small premium), on the same color family as the main chart.
""")

st.header("Look up a card")
st.markdown("Pick any card in the dataset to see its full price ladder, from ungraded to perfect. Cards are listed from most to least traded.")
labels = df.sort_values("graded_sales_total", ascending=False)["label"].tolist()
DEFAULT = "Charizard ex · Obsidian Flames #223"
choice = st.selectbox("Card", labels, index=labels.index(DEFAULT) if DEFAULT in labels else 0)
row = df[df["label"] == choice].iloc[0]
c1, c2, c3 = st.columns(3)
c1.metric("PSA 9 vs ungraded", f"{row['psa9_price_usd'] / row['raw_price_usd']:.1f}×")
c2.metric("PSA 10 vs PSA 9", f"{row['ratio_10_9']:.1f}×")
c3.metric("PSA 10 sales recorded", f"{int(row['psa10_sample_count']):,}")
st.altair_chart(ladder_chart(row), width="content")
st.caption("Light-to-dark blue follows the grades from worst to best condition. Data: GemSnipe (Zenodo, 2026). "
           "Surprised to see an ungraded copy sell for more than a PSA 9? It happens for about a quarter of these cards: "
           "buyers pay up for clean ungraded copies hoping they'll come back as a 10, and a 9 is a copy that already missed.")

st.header("So… should you grade your cards?")
st.markdown("""
If you own an older card in genuinely excellent shape, the jump from a 9 to a 10 can be worth thousands of dollars,
and grading can pay off handsomely. If your card is from a recent set, a 10 is common. The premium is modest, and with
millions of fresh 10s arriving every year, there's no guarantee it will last. Grading also costs money and takes weeks, so
for a modern card it's worth checking the actual prices first (the lookup tool above is a good start).

A few honest caveats. These are **median** prices (the middle sale), not appraisals, and some cards have only a handful of sales
behind them. The dataset covers the 486 most-traded cards, not every card ever printed. And prices change: this is
a snapshot from 2026, in a market that has been booming. Treat it as a map of how the market behaves, not a price guide.
""")

st.divider()
st.header("Data sources & methods")
st.markdown(f"""
**Primary dataset**
- GemSnipe (2026). *Pokémon Card Sold-Price Reference by Grade: Raw, PSA 9, PSA 10 (486 Cards, 2026)* (Version 1) [Data set].
  Zenodo. https://doi.org/10.5281/zenodo.22124729 · [record page]({ZENODO_URL}) · [direct CSV download]({CSV_URL}).
  License: CC BY 4.0. Median eBay sold prices compiled from PokemonPriceTracker sold-listing data.

**Contextual data**
- GemRate yearly grading totals, as reported by
  [Sports Illustrated (2024)](https://www.si.com/collectibles/news/psa-dominated-the-graded-card-market-again-in-2023),
  [Sports Illustrated (2025)](https://www.si.com/collectibles/20-million-cards-were-graded-in-2024),
  [Sports Illustrated (2025, Pokémon PSA 10s)](https://www.si.com/collectibles/pokemon-powers-2025-psa-s-biggest-grading-year-in-company-history) and
  [Cllct (2026)](https://www.cllct.com/sports-collectibles/sports-cards/major-authenticators-graded-more-than-26-million-cards-in-2025).
  Original tracker: [gemrate.com](https://www.gemrate.com).
- PokéInvest (2026, October 7). *How Much More Is a PSA 10 Worth Than a PSA 9? Measured Across 2,964 Pokémon Cards.*
  https://www.pokeinvest.io/blog/psa-10-vs-psa-9-price-difference

**Methods.** The "jump" (PSA 10 price ÷ PSA 9 price) is calculated from the dataset's price columns, because the dataset's
own multiple column doesn't match its prices for 122 cards. Eras come from the set code in each card's `tcgdex_id`.
All charts on this page were made by me with Altair. The code for every chart, the contextual data tables
(with a source for each number) and my exploration notebooks are in the
[GitHub repository]({REPO_URL}): [app code]({REPO_URL}/blob/main/app.py),
[contextual data]({REPO_URL}/tree/main/data),
[Part 1 notebook]({REPO_URL}/blob/main/notebooks/final_project_part1.ipynb),
[Part 2 notebook]({REPO_URL}/blob/main/notebooks/final_project_part2.ipynb).
""")
with open(DATA_DIR / "gemsnipe-card-sold-price-reference.csv", "rb") as f:
    st.download_button("Download the card price data (CSV)", f, file_name="gemsnipe-card-sold-price-reference.csv",
                       mime="text/csv")
st.caption("Pokémon and card names are trademarks of Nintendo / The Pokémon Company. This is an independent student project.")
