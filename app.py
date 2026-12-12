"""IS 445 FP3.1 — You're My Cup of Tea Streamlit app.
Includes the flavor atlas, tea ranking and comparison heatmaps.
Integration draft; see AI_DISCLOSURE.md and INTEGRATION_NOTES.md.

Vega-Lite only (no Plotly).
AI-assisted build; see AI_DISCLOSURE.md.
"""

import json
import base64

import streamlit as st
import streamlit.components.v1 as components
from tea_match_ranker import rank_teas, ranking_spec
from tea_comparison import render_comparison
import os

from flavor_atlas import (
    ROOT,
    COLORS,
    load_data,
    atlas_data,
    family_spec,
    detail_spec,
    matching_teas,
    selected_values
)


# Website color palette

PAPER = "#EAE5D6"
INK = "#302B23"
MUTED = "#6B6252"
LINE = "#C9C1AE"
ACCENT = "#514A37"
SECONDARY = "#D8D2BF"


# Human-recorded audio component

spoken_bubbles = components.declare_component(
    "atlas_spoken_bubbles",
    path=str(ROOT / "spoken_bubbles")
)


# 1. Interactive spoken bubble chart

def spoken_family_picker(families):

    """
    Render the spoken bubble chart and return
    the currently selected flavor family.
    """

    spec = family_spec(families)

    spec["background"] = "transparent"

    # One parameter controls the highlighted bubble
    # and the corresponding detail panel.

    circle = spec["layer"][0]

    circle.pop("params", None)

    spec["params"] = [
        {
            "name": "activeFamily",
            "value": "Floral"
        }
    ]

    circle["encoding"]["stroke"] = {
        "condition": {
            "test": "datum.family === activeFamily",
            "value": INK
        },
        "value": PAPER
    }

    # Load human-recorded audio information.

    recordings = json.loads(
        (
            ROOT
            / "spoken_bubbles"
            / "recording_manifest.json"
        ).read_text(encoding="utf-8")
    )

    rows = []

    for r in families.itertuples(index=False):

        rec = recordings[r.family]

        if (
            rec["tea_count"],
            rec["percent"]
        ) != (
            int(r.tea_count),
            float(r.percent)
        ):

            st.warning(
                "Catalog counts no longer match the recorded narration. "
                "Re-record or refresh the manifest before publishing."
            )

        rows.append(
            {
                "family": r.family,
                "tea_count": int(r.tea_count),
                "percent": float(r.percent),
                "audio": rec["audio"]
            }
        )

    selected = spoken_bubbles(
        spec=spec,
        rows=rows,
        initial="Floral",
        default="Floral",
        key="atlas_spoken_family_picker"
    )

    return (
        selected
        if selected in families["family"].tolist()
        else "Floral"
    )


# 2. Render the interactive flavor atlas

def render_flavor_atlas(df, raw, notes):

    """
    Supporting Chart 1.

    Call before the ranking chart.
    Returns the current flavor selections.
    """


    families, detail = atlas_data(df, notes)


    # Section 01 — Explore

    st.markdown(
        '<div class="section-rule">'
        '<span>01 / Explore</span>'
        '<span>Flavor atlas</span>'
        '</div>',
        unsafe_allow_html=True
    )

    st.header("What's your type?")

    st.write(
        "Tea can taste floral, fruity, roasted, or even woody. "
        "Select a circle to explore a flavor family and discover "
        "how often its individual notes appear in the catalog. "
        "Larger circles represent flavors found in more teas, "
        "not stronger flavors."
    )

    st.caption(
        f"{len(df)} teas · {len(families)} flavor families. "
        "Circle area represents distinct tea records, "
        "not flavor intensity."
    )


    # Two-column visualization layout

    left, right = st.columns(
        [1.08, 1],
        gap="large"
    )


    # Left column — Interactive bubble chart

    with left:

        family = spoken_family_picker(families)


    # Right column — Flavor detail chart

    with right:

        info = families.loc[
            families["family"].eq(family)
        ].iloc[0]

        st.markdown(
            '<div class="detail-kicker">'
            'Inside the family'
            '</div>',
            unsafe_allow_html=True
        )

        st.subheader(family)


        # Selected flavor statistics

        st.markdown(
            f'<div class="stat-line">'
            f'<strong>{int(info.tea_count)}</strong>'
            f'<span>'
            f'of {len(df)} teas<br>'
            f'{info.percent:.1f}% of the catalog'
            f'</span>'
            f'</div>',
            unsafe_allow_html=True
        )

        st.caption("Click flavor-note bars to select them (Shift-click for several), or add the whole family without selecting a note.")
        d = detail[detail["family"].eq(family)]
        clicked_notes = []
        keyboard_notes = []
        if not d.empty:
            chart_spec = detail_spec(detail, family, "")
            chart_spec["background"] = "transparent"
            note_event = st.vega_lite_chart(
                spec=chart_spec, theme=None, key=f"atlas_notes_{family}",
                on_select="rerun", selection_mode="note_pick", use_container_width=True
            )
            clicked_notes = selected_values(note_event, "note_pick", "note")
            with st.expander("Keyboard selection (optional)"):
                keyboard_notes = st.multiselect(
                    "Choose individual notes", d["note"].tolist(),
                    key=f"atlas_notes_menu_{family}"
                )
        chosen = sorted(set(clicked_notes + keyboard_notes))
        additions = {f"note:{note}" for note in chosen} if chosen else {f"family:{family}"}
        label = f"Add {len(chosen)} selected note(s)" if chosen else f"Add {family} family"
        if st.button(label, key="atlas_add_to_shortlist"):
            st.session_state["atlas_preferences"] = sorted(
                set(st.session_state.get("atlas_preferences", [])) | additions
            )
            st.success("Added to your flavor shortlist below.")


    # Keep the shortlist inside Explore rather than creating another chapter.
    st.markdown('<div class="shortlist-rule"></div>', unsafe_allow_html=True)
    st.subheader("Your flavor shortlist")


    # Available flavor families and individual notes

    all_keys = [
        f"family:{x}"
        for x in families["family"]
    ] + [
        f"note:{x}"
        for x in sorted(detail["note"].unique())
    ]


    # Save preferences between Streamlit reruns.

    if "atlas_preferences" not in st.session_state:

        st.session_state["atlas_preferences"] = []


    # Clear all preferences

    if st.button(
        "Clear preferences",
        key="atlas_clear"
    ):

        st.session_state["atlas_preferences"] = []


    # User's selected preferences

    keys = st.multiselect(
        "Your selections",
        all_keys,
        format_func=lambda x: (
            f"{x.split(':', 1)[1]} "
            f"({x.split(':', 1)[0]})"
        ),
        key="atlas_preferences"
    )


    # Find teas matching the selected preferences.

    matched, selected_notes = matching_teas(
        df,
        notes,
        keys
    )


    # Save information for the team ranking chart.
    # These variables are not displayed to the public.

    st.session_state["selected_flavor_keys"] = keys

    st.session_state["selected_flavor_notes"] = (
        selected_notes
    )

    st.session_state["matching_tea_ids"] = (
        matched["id"].tolist()
    )


    # Display different messages depending on
    # whether preferences have been selected.

    if keys:

        shortlist_label = "teas match at least one preference"

        shortlist_detail = (
            f"out of {len(df)} catalog records"
        )

    else:

        shortlist_label = "teas to explore"

        shortlist_detail = (
            "Select a flavor to start your shortlist"
        )


    # Display matching tea statistics.

    st.markdown(
        f'<div class="stat-line">'
        f'<strong>{len(matched)}</strong>'
        f'<span>'
        f'{shortlist_label}<br>'
        f'{shortlist_detail}'
        f'</span>'
        f'</div>',
        unsafe_allow_html=True
    )


    # Explain how the shortlist works.

    st.write(
        "Your shortlist is a starting point for discovery. "
        "Each tea is included if it contains at least one of "
        "your selected flavor preferences. "
        "A match does not measure flavor strength "
        "or predict how much you will enjoy a tea."
    )


    # Display matching tea records.

    with st.expander("See which teas"):

        st.dataframe(
            matched[
                [
                    "name_en",
                    "category",
                    "body",
                    "caffeine_level"
                ]
            ].rename(columns={
                "name_en": "Tea Name",
                "category": "Tea Category",
                "body": "Tea Body",
                "caffeine_level": "Estimated Caffeine",
            }),
            hide_index=True,
            use_container_width=True
        )


    # Return the user's preferences for team integration.

    return {
        "selected_flavor_keys": keys,
        "selected_flavor_notes": selected_notes,
        "matching_tea_ids": matched["id"].tolist()
    }


def render_findings(df, families, detail):
    # Section 04 — Understand

    st.markdown(
        '<div class="section-rule">'
        '<span>04 / Understand</span>'
        '<span>Findings &amp; insights</span>'
        '</div>',
        unsafe_allow_html=True
    )

    st.subheader("What makes a tea your perfect match?")

    # Calculate flavor statistics dynamically.
    top = families.sort_values("tea_count", ascending=False).iloc[0]
    floral = families.loc[families["family"].eq("Floral")].iloc[0]
    mineral = families.loc[families["family"].eq("Mineral & savory")].iloc[0]

    # Connect the three visualizations in the project's final narrative.
    st.write(
        "Finding your favorite tea is about more than choosing a familiar flavor. "
        "Our catalog reveals a wide variety of characteristics, from delicate floral "
        "notes to rich, roasted flavors. "
        f"{top['family']} is the most common flavor family, appearing in "
        f"{top['percent']:.1f}% of the teas in this catalog. "
        f"Floral notes appear in {floral['percent']:.1f}%, while mineral and savory "
        f"notes are less common at {mineral['percent']:.1f}%."
    )

    st.write(
        "However, flavor is only one part of the experience. Body and estimated "
        "caffeine levels also play a role in finding a tea that suits your preferences. "
        "Our ranking visualization brings these characteristics together, helping "
        "you discover teas that align with what you enjoy."
    )

    st.write(
        "Even teas with similar match scores can have different characteristics. "
        "The side-by-side comparison allows you to look beyond the ranking and "
        "explore what makes each tea unique."
    )

    # Data methodology and limitations
    with st.expander("Behind the Data: Methodology & Limitations"):
        st.markdown(
            """
**Flavor Atlas:** We chose a bubble chart to make exploring tea flavors more intuitive and engaging. Larger bubbles represent flavor families found in more teas, and different colors help distinguish each group. The linked bar chart makes it easier to compare individual flavor notes. Since a tea can belong to more than one flavor family, the percentages do not add up to 100%.

**Tea Match Ranking:** We use a horizontal bar chart to show how well each tea matches your preferences. Flavor accounts for 60% of the match score, followed by body (25%) and estimated caffeine level (15%). If you leave a preference unspecified, the remaining weights are adjusted accordingly.

**Side-by-Side Comparison:** We chose heatmaps to make it easier to spot similarities and differences between teas. Different shades of color represent lighter or fuller bodies and lower or higher caffeine levels, while checkmarks and dashes show whether a particular flavor is listed.

**Data Limitations:** Our dataset comes from a single tea catalog, so it does not represent all Chinese teas. Flavor descriptions are subjective, the flavor groups were created for this project, and caffeine levels are estimated rather than directly measured. The match score is meant to help you discover teas you might enjoy, not to determine which tea is objectively better.
"""
        )

        # Retain the original flavor-note frequency table.
        st.caption("Flavor-note counts: distinct tea records, with seven word-form variants standardized.")
        st.dataframe(
            detail,
            hide_index=True,
            use_container_width=True
        )


# Part 2 — native Streamlit integration (AI-assisted).
# The original HTML remains the source of the seven Vega-Lite specifications.
# The HTML itself is not rendered inside an iframe.
def load_expert_spec():
    import re

    html = (ROOT / "Part2_Chinese_Tea_Explorer.html").read_text(encoding="utf-8")
    start = re.search(r"\bvar\s+spec\s*=\s*", html)
    if start is None:
        raise ValueError("Could not locate the original Vega-Lite specification.")
    spec, _ = json.JSONDecoder().raw_decode(html[start.end():])
    return spec


def expert_chart_specs(spec):
    """Extract seven original charts, retaining their data and transforms."""
    from copy import deepcopy

    categories, regions = spec["vconcat"]
    charts = [
        *categories["vconcat"][0]["hconcat"],
        *categories["vconcat"][1]["hconcat"],
        regions["hconcat"][0],
        *regions["hconcat"][1]["vconcat"],
    ]
    charts = deepcopy(charts)
    for chart in charts[4:]:
        # These charts originally inherit their data from the regional group.
        chart.setdefault("data", deepcopy(regions["data"]))
    return charts


def native_expert_chart(original, spec, *, driver=None, filter_param=None,
                        field=None, values=()):
    """Make a standalone Vega-Lite chart with the app's paper palette."""
    from copy import deepcopy

    chart = deepcopy(original)
    chart["$schema"] = spec["$schema"]
    # Resolve named data locally so each standalone chart is self-contained.
    data = chart.get("data", {})
    if "name" in data and data["name"] in spec.get("datasets", {}):
        chart["data"] = {"values": deepcopy(spec["datasets"][data["name"]])}
    config = deepcopy(spec["config"])
    config.update(background="transparent", font="Arial")
    config["view"].update(fill="transparent", stroke=None)
    config["axis"].update(labelColor=INK, titleColor=MUTED, gridColor=LINE,
                          labelLimit=140, labelFontSize=11, titleFontSize=11)
    config["legend"].update(labelColor=INK, titleColor=MUTED, labelFontSize=11)
    chart["config"] = config
    # Streamlit headings are outside the chart and wrap on narrow screens.
    chart.pop("title", None)
    chart["background"] = "transparent"
    chart["width"] = "container"
    # Use explicit side padding for Streamlit frontend compatibility.
    chart["padding"] = {"top": 5, "bottom": 5, "left": 5, "right": 5}
    chart["autosize"] = {"type": "fit", "contains": "padding"}
    # AI-assisted donut layout: size the ring from the actual plot area.
    # Render its non-interactive legend separately below the chart so the
    # Streamlit canvas cannot clip the ring while fitting the legend.
    if isinstance(chart.get("mark"), dict) and chart["mark"].get("type") == "arc":
        chart["height"] = 260
        chart["padding"] = {"top": 10, "bottom": 10, "left": 10, "right": 10}
        radius = "max(0, min(90, min(width, height) / 2 - 16))"
        chart["mark"].pop("outerRadius", None)
        chart["mark"]["radius"] = {"expr": radius}
        chart["mark"]["innerRadius"] = {"expr": f"0.58 * ({radius})"}
        chart["encoding"]["color"]["legend"] = None
    # The original browser-side shared parameters are now passed between
    # native Streamlit charts using selection events and explicit predicates.
    if driver:
        param = deepcopy(next(p for p in spec["params"] if p["name"] == driver))
        param.pop("views", None)
        chart["params"] = [param]
    if filter_param:
        transforms = []
        for transform in chart.get("transform", []):
            predicate = transform.get("filter")
            if isinstance(predicate, dict) and predicate.get("param") == filter_param:
                if values:
                    transforms.append({"filter": {"field": field, "oneOf": list(values)}})
                # An empty selection originally means all records.
            else:
                transforms.append(transform)
        chart["transform"] = transforms
    return chart


def render_expert_dashboard():
    try:
        spec = load_expert_spec()
        charts = expert_chart_specs(spec)
    except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
        st.error(f"Unable to load the expert dashboard: {error}")
        return

    # Scope the responsive layout to the expert section only.
    st.markdown("""
    <style>
    @media (max-width: 800px) {
        .st-key-expert_dashboard [data-testid="stHorizontalBlock"] {
            flex-direction: column !important;
        }
        .st-key-expert_dashboard [data-testid="stColumn"] {
            width: 100% !important;
            min-width: 0 !important;
            flex: 1 1 auto !important;
        }
    }
    </style>
    """, unsafe_allow_html=True)

    def heading(left, right, *, major=False):
        rule_class = "section-rule part-rule" if major else "section-rule"
        st.markdown(
            f'<div class="{rule_class}"><span>{left}</span><span>{right}</span></div>',
            unsafe_allow_html=True,
        )

    def show_chart(index, *, driver=None, filter_param=None, field=None, values=()):
        original = charts[index]
        title = original["title"]
        st.subheader(title["text"])
        subtitle = title.get("subtitle", [])
        st.caption(" ".join(subtitle) if isinstance(subtitle, list) else subtitle)
        chart = native_expert_chart(original, spec, driver=driver,
                                    filter_param=filter_param, field=field, values=values)
        options = dict(spec=chart, theme=None, use_container_width=True,
                       key=f"expert_chart_{index + 1}")
        if driver:
            event = st.vega_lite_chart(**options, on_select="rerun", selection_mode=driver)
            return selected_values(event, driver, field)
        st.vega_lite_chart(**options)
        if isinstance(chart.get("mark"), dict) and chart["mark"].get("type") == "arc":
            # Use the original color scale; keep the legend outside the canvas.
            from html import escape
            scale = chart["encoding"]["color"]["scale"]
            legend_items = "".join(
                '<span style="display:inline-flex;align-items:center;gap:6px;">'
                f'<span aria-hidden="true" style="display:inline-block;width:12px;'
                f'height:12px;border-radius:50%;background:{escape(color, quote=True)};'
                f'border:1px solid #fff;"></span>{escape(str(label))}</span>'
                for label, color in zip(scale["domain"], scale["range"])
            )
            st.markdown(
                '<div style="text-align:center;margin:0 0 1rem;color:#302B23;'
                'font-size:0.8rem;"><strong>Caffeine Level</strong>'
                '<div style="display:flex;justify-content:center;flex-wrap:wrap;'
                'gap:6px 16px;margin-top:4px;">' + legend_items + '</div></div>',
                unsafe_allow_html=True,
            )

    with st.container(key="expert_dashboard"):
        heading("Part 2 / Expert Dashboard", "Chinese tea explorer", major=True)
        st.markdown('<h2 class="part-title">Chinese Tea Explorer</h2>', unsafe_allow_html=True)
        st.write("Explore Tea Categories and Regional Characteristics")
        st.markdown("136 tea records · 8 categories · [China Tea House](https://chinatea.house/dataset/)")
        st.write("Chinese Tea Explorer is designed for expert users to investigate relationships among tea categories, production regions, flavor profiles, body, estimated caffeine and oxidation. It integrates seven visualizations into two independent analytical sections.")
        with st.expander("Analytical questions & how to use", expanded=True):
            st.markdown("""
**Analytical questions**

- How do flavor notes, body and estimated caffeine vary across tea categories?
- How does median estimated oxidation differ across regions within selected categories?
- How do caffeine and body distributions vary across production regions?

**Category exploration:** Select or deselect category bars to update the flavor, body–caffeine and oxidation charts.

**Regional exploration:** Select a region to update caffeine and body percentage distributions. The two driver charts operate independently. Hover for details and double-click the corresponding driver to reset.
""")

        heading("01 / Category exploration", "Tea characteristics")
        left, right = st.columns(2, gap="large")
        with left:
            categories = show_chart(0, driver="category_pick", field="category")
            st.caption("Selected categories: " + (", ".join(categories) if categories else "All"))
        with right:
            show_chart(1, filter_param="category_pick", field="category", values=categories)
        left, right = st.columns(2, gap="large")
        with left:
            show_chart(2, filter_param="category_pick", field="category", values=categories)
        with right:
            show_chart(3, filter_param="category_pick", field="category", values=categories)

        heading("02 / Regional exploration", "Regional characteristics")
        left, right = st.columns(2, gap="large")
        with left:
            regions = show_chart(4, driver="region_selection", field="region")
            st.caption("Selected region: " + (", ".join(regions) if regions else "All eligible regions"))
        with right:
            show_chart(5, filter_param="region_selection", field="region", values=regions)
            show_chart(6, filter_param="region_selection", field="region", values=regions)
        st.caption("Regional charts use the original subset of regions with at least five tea records.")

        heading("03 / Understand", "Findings & methodology")
        st.subheader("Visualization design and interpretation")
        st.write("Horizontal bar charts support comparisons of category counts, flavor frequencies, regional counts and median oxidation. The heatmap uses color intensity and numerical labels to reveal joint frequencies of body and caffeine levels. The donut chart shows the relative proportions of three caffeine levels, while the lollipop chart compares five ordered body levels. Percentage-based regional views facilitate comparisons across regions of different sample sizes.")
        st.subheader("Key findings")
        st.markdown("""
- Sweet and floral are the most frequently recorded flavor notes (61 and 49 records, respectively).
- Moderate estimated caffeine is the most common level (94 of 136 records, 69.1%).
- Medium body is the most common body level (46 of 136 records, 33.8%).
""")
        st.write("These findings describe the full dataset; use the linked charts to investigate how patterns change with category or regional selections.")
        with st.expander("Understanding the data & limitations"):
            st.markdown("""
- **Flavor:** Recorded sensory descriptions; one tea may have multiple notes.
- **Body:** Perceived weight and fullness, from light to full.
- **Caffeine:** Estimated low, moderate or high levels, not measured doses.
- **Oxidation:** Estimated degree of oxidation during processing, on a scale from 0 to 1.

Counts describe catalog records, not market share or production volume. Regional exploration includes only regions with at least five records. Flavor descriptions are not measured intensities, and caffeine and oxidation are estimates. Comparisons are exploratory, not causal.
""")



# 3. Main Streamlit application

if __name__ == "__main__":

    st.set_page_config(
        page_title="You're My Cup of Tea",
        page_icon="🍃",
        layout="wide"
    )


    # Load the external CSS stylesheet.

    st.markdown(
        "<style>"
        + (ROOT / "style.css").read_text(
            encoding="utf-8"
        )
        + "</style>",
        unsafe_allow_html=True
    )


    # AI-assisted typography: distinguish part titles from chart headings.
    # Keep the original hero title and existing stylesheet unchanged.
    st.markdown("""
    <style>
    .stApp .section-rule.part-rule {
        margin-top: 2.2rem;
        padding-top: 1.1rem;
        padding-bottom: .65rem;
        align-items: baseline;
    }
    .stApp .section-rule.part-rule > span:first-child {
        font-size: clamp(1.35rem, 2.6vw, 1.85rem) !important;
        font-weight: 700 !important;
        line-height: 1.25;
        color: #302B23;
    }
    .stApp .section-rule.part-rule > span:nth-child(2) {
        font-size: .85rem !important;
        font-weight: 500;
    }
    .stApp [data-testid="stHeading"] h2,
    .stApp [data-testid="stMarkdownContainer"] h2 {
        font-size: clamp(1.45rem, 2.5vw, 1.85rem) !important;
        line-height: 1.2 !important;
    }
    .stApp [data-testid="stHeading"] h3,
    .stApp [data-testid="stMarkdownContainer"] h3 {
        font-size: clamp(1.2rem, 2vw, 1.5rem) !important;
        line-height: 1.25 !important;
    }
    .stApp [data-testid="stMarkdownContainer"] h2.part-title {
        font-size: clamp(2rem, 4vw, 2.65rem) !important;
        line-height: 1.15 !important;
        margin: .1rem 0 .45rem !important;
    }
    </style>
    """, unsafe_allow_html=True)

    # Editorial masthead, centered title, original tea illustration and author byline.
    # Recolor only the tea liquid, retaining the original SVG illustration.
    tea_svg = (ROOT / "static" / "tea-cup.svg").read_text(encoding="utf-8")
    tea_svg = (
        tea_svg.replace('stop-color="#d3a35b"', 'stop-color="#b5cb76"')
        .replace('stop-color="#a76b27"', 'stop-color="#779b49"')
        .replace('stop-color="#77501f"', 'stop-color="#49682f"')
    )
    tea_art = base64.b64encode(tea_svg.encode("utf-8")).decode("ascii")
    st.markdown(
        '<div class="masthead"><span>IS 445 · Chinese tea catalog</span></div>'
        '<div class="hero-block">'
        '<h1 class="hero">You’re my <em>cup of tea.</em></h1>'
        f'<img class="hero-tea" src="data:image/svg+xml;base64,{tea_art}" alt="Illustration of a cup of tea viewed from above">'
        '<p class="hero-subtitle">Find your perfect match.</p>'
        '<div class="byline" style="text-align:center;">'
        '<div>• Manpreet Dhillon (mdhil2)</div>'
        '<div>• Koyou Wu (koyouwu2)</div>'
        '<div>• Wonyoung Kim (wk15)</div>'
        '</div>'
        '</div>',
        unsafe_allow_html=True
    )

    st.markdown('<div class="section-rule"><span>Introduction</span></div>', unsafe_allow_html=True)
    st.write(
        "Some people enjoy delicate floral notes, while others prefer rich, roasted or earthy flavors. "
        "Explore the China Tea House catalog, refine your choices by body and estimated caffeine, "
        "and compare the teas that interest you."
    )

    # Single-page layout: expert analysis followed by public exploration.
    render_expert_dashboard()

    # AI-assisted integration: both sections render without a page selector.
    st.markdown(
        '<div class="section-rule part-rule"><span>Part 3.1 / Public Application</span>'
        '<span>Personal tea discovery</span></div>',
        unsafe_allow_html=True,
    )
    st.markdown('<h2 class="part-title">Find your favorite tea</h2>', unsafe_allow_html=True)
    st.write("Now that you have explored broader patterns in the tea catalog, discover teas that match your personal preferences below.")

    # Render the flavor atlas and get its selected flavor notes.
    df, raw_notes, normalized = load_data()
    atlas_result = render_flavor_atlas(df, raw_notes, normalized)
    selected_flavor_notes = atlas_result["selected_flavor_notes"]


    st.markdown(
        '<div class="section-rule">'
        '<span>02 / Match</span>'
        '<span>Your tea ranking</span>'
        '</div>',
        unsafe_allow_html=True
    )

    st.header("Find your perfect match")
    st.write("Flavor is only one part of the tea-drinking experience. Body describes how light or full a tea may feel. Estimated caffeine offers another way to narrow your choices. Combine these preferences with the flavors you selected above to discover possible matches.")
    st.caption("The score reflects your preferences, not tea quality. Flavor contributes 60%, body 25%, and caffeine 15% when all three are specified. Unspecified preferences are excluded and the remaining weights are rescaled.")
    st.caption("Horizontal bars share a 0–100% scale for easy comparison. A darker bar highlights your selection. Click a bar; Shift-click to select multiple teas. If you do not select bars, the comparison section offers your top four matches.")
    body_order = ["light", "light-medium", "medium", "medium-full", "full"]
    available_bodies = set(
        df["body"].dropna().astype(str).str.strip().str.casefold()
    )
    body_options = [body for body in body_order if body in available_bodies]

    left, right = st.columns(2)

    with left:
        preferred_body = st.selectbox(
            "Preferred tea body",
            ["Any"] + body_options,
            key="match_body"
        )

    with right:
        preferred_caffeine = st.selectbox(
            "Estimated caffeine level",
            ["Any", "low", "moderate", "high"],
            key="match_caffeine"
        )

    ranked = rank_teas(
        df,
        selected_flavor_notes=selected_flavor_notes,
        preferred_body=preferred_body,
        preferred_caffeine=preferred_caffeine,
        normalized=normalized
    )

    selected_ids = []
    if ranked.empty:
        st.info(
            "Choose a flavor, body, or estimated caffeine preference "
            "to see your matches."
        )
    else:
        event = st.vega_lite_chart(
            spec=ranking_spec(ranked),
            key="tea_match_rank_chart",
            on_select="rerun",
            selection_mode="tea_pick",
            theme=None,
            use_container_width=True
        )

        selected_ids = selected_values(event, "tea_pick", "id")
        selected_ids = [i for i in selected_ids if i in set(ranked["id"])]
        with st.expander("Ranking details (table)"):
            st.dataframe(ranked[["name_en", "body", "caffeine_level", "match_score"]].rename(columns={"name_en": "Tea Name", "body": "Tea Body", "caffeine_level": "Estimated Caffeine", "match_score": "Match score (%)"}), hide_index=True, use_container_width=True)
    st.session_state["ranked_selected_tea_ids"] = selected_ids
    render_comparison(df, selected_ids, ranked.head(4)["id"].tolist())
    families, detail = atlas_data(df, normalized)
    render_findings(df, families, detail)
    st.write("Use the three views together: the atlas helps you discover flavor families, the ranking helps you narrow your choices, and the comparison lets you evaluate differences. A high match score is a starting point for exploration, not a guarantee of enjoyment.")

    st.markdown('<div class="section-rule"><span>References &amp; credits</span><span>Parts 2 &amp; 3.1</span></div>', unsafe_allow_html=True)
    st.subheader("Sources & credits")
    st.markdown("**Dataset:** [China Tea House](https://chinatea.house/dataset/). All visualizations are original, AI-assisted work by the project team, using Vega-Lite directly or through Altair.")
    st.markdown(
        "**Contributors:**\n\n"
        "- **Manpreet Dhillon** — Interactive tea ranking and preference matching method.\n"
        "- **Koyou Wu** — Interactive Flavor Atlas, original audio narration, website design, data storytelling, and application integration.\n"
        "- **Wonyoung Kim** — Expert dashboard integration in Part 2, side-by-side comparison heatmaps and interactive comparison features in Part 3.1.\n\n"
        "**AI assistance:** Integration and code development were supported by ChatGPT. See the AI disclosure for details."
    )
    
    with st.expander("Expert dashboard sources & credits (Part 2)"):
        st.markdown("**Primary:** [China Tea House — Chinese Tea Dataset](https://chinatea.house/dataset/).")
        st.markdown("**Contextual:** [FAOSTAT — Crops and Livestock Products](https://www.fao.org/faostat/en/#data/QCL) provides broader production context but is not merged into this dashboard.")
        st.markdown("**Implementation and AI disclosure:** See the Part 2 Jupyter Notebook for code, references and detailed AI-use disclosures. ChatGPT assisted with explanatory text and the native Streamlit integration.")
        st.markdown("[Original dashboard source](https://github.com/koyouwu2/is445-Final/blob/main/Part2_Chinese_Tea_Explorer.html) · [Application source](https://github.com/koyouwu2/is445-Final/blob/main/app.py)")
        st.caption("Wonyoung Kim · Manpreet Dhillon · Koyou Wu | IS 445 Final Project — Part 2: Viz for Experts | University of Illinois Urbana-Champaign")

    # Link directly to the GitHub source files.
    repo = "https://github.com/koyouwu2/is445-Final"

    source_files = [
        ("Application", "app.py"),
        ("Expert dashboard", "Part2_Chinese_Tea_Explorer.html"),
        ("Flavor Atlas", "flavor_atlas.py"),
        ("Spoken interaction", "spoken_bubbles/index.html"),
        ("Ranking", "tea_match_ranker.py"),
        ("Comparison heatmaps", "tea_comparison.py"),
        ("AI disclosure", "AI_DISCLOSURE.md")
    ]

    links = []

    for label, filename in source_files:
        url = f"{repo}/blob/main/{filename}"
        links.append(f"[{label}]({url})")

    st.markdown("**Source files:** " + " · ".join(links))


    with st.expander("Download source files and disclosure"):
        for label, filename in source_files:
            st.download_button(
                f"Download {label}",
                (ROOT / filename).read_bytes(),
                file_name=filename.split("/")[-1],
                key=f"source_{filename}",
                mime="text/html" if filename.endswith(".html") else "text/plain"
            )

    st.caption("Review the AI disclosure for details.")
