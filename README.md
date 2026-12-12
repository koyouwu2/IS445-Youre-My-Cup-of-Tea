# You're My Cup of Tea

IS 445 Final Project — Part 2: Visualization for Experts & Part 3.1: Visualization for the General Public  
University of Illinois Urbana-Champaign | Fall 2026

**Live application:** [You're My Cup of Tea](https://youre-my-cup-of-tea.streamlit.app/)  
**Application repository:** [IS445-Youre-My-Cup-of-Tea](https://github.com/koyouwu2/IS445-Youre-My-Cup-of-Tea)

## Contributors

- Wonyoung Kim (wk15) — Part 2 expert dashboard integration, side-by-side comparison heatmaps, and interactive comparison features.
- Manpreet Dhillon (mdhil2) — Interactive tea ranking and preference matching method.
- Koyou Wu (koyouwu2) — Interactive Flavor Atlas, original audio narration, website design, data storytelling, and application integration.

## Project Overview

You're My Cup of Tea is an interactive Streamlit application for exploring Chinese tea characteristics and discovering teas based on personal preferences. The application brings together the Part 2 expert dashboard and the Part 3.1 public application on a single, scrollable page, using a consistent visual design.

### Part 2 — Expert Dashboard: Chinese Tea Explorer

Designed for expert users, this dashboard explores relationships between tea categories, production regions, flavor profiles, body, estimated caffeine, and oxidation. It contains seven visualizations organized into two independent analytical sections:

| Section | Visualizations |
| --- | --- |
| Category Exploration | 1. Tea Categories; 2. Flavor Frequency; 3. Body and Estimated Caffeine; 4. Median Oxidation by Region |
| Regional Exploration | 5. Regional Distribution; 6. Estimated Caffeine Distribution; 7. Body Distribution |

Select category bars to update the flavor, body–caffeine, and oxidation charts. Select a region to update the caffeine and body distributions. The two filter groups operate independently. Hover over chart marks for details and double-click the corresponding driver chart to reset its selection.

### Part 3.1 — Public Application: Find Your Favorite Tea

Designed for general users, this section provides a personalized tea discovery experience through four stages:

- **Explore:** An interactive Flavor Atlas groups flavor notes into ten families. Users can explore linked bubble and bar charts, listen to optional human-recorded narration, and create a flavor shortlist.
- **Match:** An interactive ranking chart recommends teas based on selected flavor, body, and estimated caffeine preferences.
- **Compare:** Side-by-side heatmaps compare two to four teas. High-contrast, text-only, and larger-text options support different viewing preferences.
- **Understand:** Findings, visualization methodology, and data limitations explain how to interpret the results.

## Dataset

- Source: [China Tea House](https://chinatea.house/dataset/)
- Number of records: 136
- Number of tea categories: 8
- Number of variables per tea record: 11
- Data file: `chinese-tea-dataset.json`

Both parts use the same catalog. The expert dashboard uses the chart data and Vega-Lite specifications stored in the exported Part 2 HTML file. The public application loads the JSON dataset and uses standardized flavor terms for exploration and matching.

## Environment

Python 3.12 is recommended for compatibility with the application. Required Python packages are listed in `requirements.txt`. The application uses Streamlit, Pandas, NumPy, Vega-Lite, and Altair, together with HTML, CSS, and JavaScript for styling and the spoken Flavor Atlas component.

Git is needed only if cloning the repository from the command line. An internet connection is needed for dependency installation and the online Vega libraries used by the audio-enabled chart.

## Reproduction Instructions

1. Clone or download the application repository.

   ```bash
   git clone https://github.com/koyouwu2/IS445-Youre-My-Cup-of-Tea.git
   cd IS445-Youre-My-Cup-of-Tea
   ```

   Alternatively, download the repository as a ZIP file, extract it, and open a terminal in the folder containing `app.py` and `requirements.txt`.

2. (Recommended) Create a virtual environment with Python 3.12.

   ```bash
   python -m venv .venv
   ```

   Activate the environment in Windows PowerShell:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   Or on macOS/Linux:

   ```bash
   source .venv/bin/activate
   ```

3. Install the required dependencies.

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Launch the complete Streamlit application.

   ```bash
   python -m streamlit run app.py
   ```

5. Open the local URL displayed in the terminal (usually `http://localhost:8501`).

6. Scroll through Part 2 and Part 3.1. Both sections are available on the same page; no separate application or experience selector is required.

## Application Files

Keep the original file names and directory structure when reproducing the application.

```text
IS445-Youre-My-Cup-of-Tea/
├── app.py
├── Part2_Chinese_Tea_Explorer.html
├── chinese-tea-dataset.json
├── flavor_atlas.py
├── flavor_mapping.json
├── tea_match_ranker.py
├── tea_comparison.py
├── style.css
├── requirements.txt
├── README.md
├── AI_DISCLOSURE.md
├── INTEGRATION_NOTES.md
├── .streamlit/
├── spoken_bubbles/
└── static/
```

| File or directory | Purpose |
| --- | --- |
| `app.py` | Main application, shared layout, expert chart integration, and public chart interactions |
| `Part2_Chinese_Tea_Explorer.html` | Original exported expert dashboard; supplies the seven Vega-Lite chart specifications and embedded data |
| `chinese-tea-dataset.json` | Original catalog dataset |
| `flavor_atlas.py`, `flavor_mapping.json` | Flavor normalization, categorization, and chart specifications |
| `tea_match_ranker.py` | Weighted preference scoring and ranking visualization |
| `tea_comparison.py` | Side-by-side comparison heatmaps and viewing options |
| `spoken_bubbles/` | Custom interactive component, recording manifest, and original audio recordings |
| `static/`, `style.css`, `.streamlit/` | Illustration, styling, and Streamlit configuration |
| `requirements.txt` | Required Python dependencies |
| `AI_DISCLOSURE.md`, `INTEGRATION_NOTES.md` | AI assistance and implementation documentation |

**Notes:**

- The expert charts are rendered directly through `st.vega_lite_chart()` using specifications extracted from the original HTML file. Do not remove the HTML file, even though the full HTML page is no longer embedded in Streamlit.
- The two expert filtering groups are independent of the public application's preferences.
- The public ranking requires at least one flavor, body, or caffeine preference. Its default weights are 60% flavor, 25% body, and 15% estimated caffeine. Unspecified preferences are excluded and remaining weights are rescaled.
- To reproduce the original standalone Part 2 dashboard from its notebook, refer to the Part 2 README and its environment instructions in the team repository. The Streamlit application does not require rerunning that notebook to display the supplied export.
- If the source dataset changes, regenerate the expert HTML and check the audio recording manifest so that the displayed statistics and narration remain consistent.

## Reproduction Checks

After launching the application, verify that:

- All seven expert charts appear, and category and region selections update their corresponding charts independently.
- The Flavor Atlas updates when a family is selected, and optional audio plays when enabled.
- Selecting flavors, body, or caffeine updates the ranking; selected or top-ranked teas can be transferred to the comparison charts.
- The comparison viewing options work and both sections appear on one continuous page.
- The charts and controls remain usable at desktop and mobile screen sizes.

## Data Limitations

The dataset represents one tea catalog rather than all Chinese teas. Flavor descriptions are subjective, and caffeine and oxidation levels are estimates. Regional analyses include only regions with at least five records. Match scores describe preference matching, not tea quality or guaranteed enjoyment.

## References and AI Disclosure

- [China Tea House — Chinese Tea Dataset](https://chinatea.house/dataset/)
- [FAOSTAT — Crops and Livestock Products](https://www.fao.org/faostat/en/#data/QCL) (contextual reference; not merged into the dashboard)

All visualizations use Vega-Lite directly or through Altair. ChatGPT assisted with code development, debugging, and application integration. See `AI_DISCLOSURE.md`, `INTEGRATION_NOTES.md`, and the original Part 2 notebook for further documentation.

