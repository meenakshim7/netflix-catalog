"""Build a standalone interactive Netflix catalog dashboard from the Kaggle CSV.

Usage: python build_dashboard.py [path/to/netflix_titles.csv]
The generated HTML contains aggregated chart data, not the source CSV.
"""
from pathlib import Path
import sys
import pandas as pd
import plotly.express as px
import plotly.io as pio

BASE = Path(__file__).resolve().parent
if len(sys.argv) > 1:
    CSV = Path(sys.argv[1])
else:
    choices = [BASE / "data" / "netflix_titles.csv", BASE / "netflix_titles.csv"]
    CSV = next((p for p in choices if p.exists()), choices[0])
OUT = BASE / "netflix_dashboard.html"

if not CSV.is_file():
    raise FileNotFoundError(
        f"Could not find {CSV}. Download netflix_titles.csv from Kaggle and "
        "put it in a data folder beside this script, or pass its path as an argument."
    )

df = pd.read_csv(CSV)
required = {"type", "release_year", "rating", "duration", "listed_in", "country"}
missing_columns = required - set(df.columns)
if missing_columns:
    raise ValueError(f"CSV is missing expected columns: {', '.join(sorted(missing_columns))}")

COLORS = {"Movie": "#168C83", "TV Show": "#F0A35E"}
template = "plotly_white"

# 1. Catalog mix: interactive bar chart with category counts.
mix = df["type"].value_counts().rename_axis("Content type").reset_index(name="Titles")
fig_mix = px.bar(mix, x="Content type", y="Titles", color="Content type",
                 color_discrete_map=COLORS, title="What is in the catalog?",
                 hover_data={"Titles": ":,"})

# 2. Release-year trend: line chart with a content-type dropdown legend.
year = (df.dropna(subset=["release_year"])
        .groupby(["release_year", "type"]).size().reset_index(name="Titles"))
fig_year = px.line(year, x="release_year", y="Titles", color="type",
                   color_discrete_map=COLORS, markers=True,
                   title="How does the catalog vary by release year?",
                   labels={"release_year": "Release year", "type": "Content type"},
                   hover_data={"Titles": ":,", "release_year": ":.0f"})

# 3. Movie runtime distribution: histogram.
movies = df.loc[df["type"].eq("Movie"), ["duration"]].dropna().copy()
movies["Runtime (minutes)"] = pd.to_numeric(
    movies["duration"].astype(str).str.extract(r"^(\d+)")[0], errors="coerce")
movies = movies.dropna(subset=["Runtime (minutes)"])
fig_runtime = px.histogram(movies, x="Runtime (minutes)", nbins=35,
                           color_discrete_sequence=[COLORS["Movie"]],
                           title="How long are movies?",
                           hover_data={"Runtime (minutes)": ":.0f"})

# 4. Runtime by rating: box plot, limited to common ratings for readability.
runtime_rating = movies.join(df.loc[movies.index, ["rating"]])
common_ratings = runtime_rating["rating"].value_counts().head(8).index
runtime_rating = runtime_rating[runtime_rating["rating"].isin(common_ratings)]
fig_box = px.box(runtime_rating, x="rating", y="Runtime (minutes)", points="outliers",
                 color_discrete_sequence=[COLORS["Movie"]],
                 title="How does movie runtime vary by rating?",
                 labels={"rating": "Content rating"})

# 5. Genre/category breakdown: treemap (a distinct chart type).
cats = (df[["listed_in"]].dropna().assign(category=lambda x: x["listed_in"].str.split(", "))
        .explode("category").groupby("category").size().reset_index(name="Titles")
        .sort_values("Titles", ascending=False).head(15))
fig_cat = px.treemap(cats, path=["category"], values="Titles", color="Titles",
                     color_continuous_scale="Teal", title="Which categories appear most?")

# 6. Country breakdown: horizontal bar chart, splitting co-productions.
countries = (df[["country"]].dropna().assign(country=lambda x: x["country"].str.split(", "))
             .explode("country").groupby("country").size().reset_index(name="Titles")
             .sort_values("Titles", ascending=False).head(12))
fig_country = px.bar(countries.sort_values("Titles"), x="Titles", y="country",
                     orientation="h", color_discrete_sequence=["#168C83"],
                     title="Where are catalog titles associated?",
                     labels={"country": "Country", "Titles": "Associated titles"})

figures = [fig_mix, fig_year, fig_runtime, fig_box, fig_cat, fig_country]
for fig in figures:
    fig.update_layout(template=template, font=dict(family="Arial, sans-serif", size=13, color="#263238"),
                      title_font_size=18, margin=dict(l=48, r=28, t=72, b=48),
                      paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
                      legend_title_text="Content type", hoverlabel=dict(font_size=13))
    fig.update_xaxes(showgrid=True, gridcolor="#edf1f2", automargin=True)
    fig.update_yaxes(showgrid=True, gridcolor="#edf1f2", automargin=True)

movie_count = int(df["type"].eq("Movie").sum())
tv_count = int(df["type"].eq("TV Show").sum())
movie_pct = movie_count / max(1, len(df)) * 100
median_runtime = movies["Runtime (minutes)"].median()
peak_year = int(df["release_year"].value_counts().idxmax())
peak_category = cats.sort_values("Titles", ascending=False).iloc[0]["category"]

intro = f"""<section class="hero"><p class="eyebrow">CATALOG EXPLORER</p>
<h1>What does Netflix's catalog look like?</h1>
<p>Explore the mix of formats, release years, movie runtimes, audience ratings, categories, and countries in this dataset. Hover for details; drag to zoom; use the legend to filter content type.</p>
<div class="kpis"><div><b>{len(df):,}</b><span>titles in file</span></div><div><b>{movie_pct:.1f}%</b><span>movies</span></div><div><b>{median_runtime:.0f} min</b><span>median movie runtime</span></div><div><b>{peak_year}</b><span>most common release year</span></div></div>
<p class="note">Snapshot counts describe catalog metadata, not viewing popularity. Country and category tags overlap; titles can appear in multiple groups.</p></section>"""

sections = [
    ("01 · FORMAT", "Movies make up the larger share of titles in this file. Select a bar to inspect a category." , fig_mix),
    ("02 · RELEASE PERIOD", "The line chart compares release-year counts by format. Click a legend item to show or hide that series; the zoom controls help inspect a narrower period.", fig_year),
    ("03 · RUNTIME", "The histogram shows how movie runtimes are distributed. The median KPI gives a robust reference point when a long-runtime tail is present.", fig_runtime),
    ("04 · AUDIENCE RATING", "Each box summarizes the middle half of movie runtimes for a rating; points beyond the whiskers indicate outliers. Small groups can make a box less stable.", fig_box),
    ("05 · CATEGORIES", "Treemap area represents the number of titles tagged with each category. Tags overlap, so the areas are not parts of a single whole.", fig_cat),
    ("06 · COUNTRIES", "Country counts split multi-country entries. A title can contribute to more than one country, so read this as association rather than exclusive production origin.", fig_country),
]

parts = [intro]
for i, (eyebrow, explanation, fig) in enumerate(sections):
    parts.append(f'<section class="chart-card"><p class="eyebrow">{eyebrow}</p><p class="explanation">{explanation}</p>{pio.to_html(fig, full_html=False, include_plotlyjs="cdn" if i == 0 else False, config={"responsive": True, "displaylogo": False})}</section>')
parts.append(f'<footer>Source dataset: <a href="https://www.kaggle.com/datasets/shailajakodag1/netflix-titlescsv">Kaggle · Netflix titles</a>. This dashboard was generated from {CSV.name}; the source CSV is not embedded. <br>Rows: {len(df):,} · Median movie runtime: {median_runtime:.0f} minutes · Most frequent category: {peak_category} · TV shows: {tv_count:,}</footer>')
html = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Netflix Catalog Explorer</title><style>
*{box-sizing:border-box}body{margin:0;background:#f2f6f5;color:#263238;font:16px/1.5 Arial,sans-serif}.hero,.chart-card,footer{max-width:1120px;margin:24px auto;padding:24px 32px;background:#fff;border-radius:14px;box-shadow:0 4px 18px #193b3510}.hero{margin-top:28px;background:#123c3a;color:#fff;padding:32px 40px}.hero h1{font-size:clamp(28px,4vw,42px);line-height:1.1;margin:6px 0 12px}.hero>p:not(.eyebrow){max-width:820px;color:#e3efec}.eyebrow{font-size:12px;letter-spacing:.13em;font-weight:700;color:#168c83;margin:0 0 5px}.hero .eyebrow{color:#83d2c7}.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:26px 0 14px}.kpis div{padding:16px;background:#ffffff14;border:1px solid #ffffff24;border-radius:10px}.kpis b,.kpis span{display:block}.kpis b{font-size:24px}.kpis span{font-size:13px;color:#d1e1dd}.hero .note{font-size:13px;color:#bbd1cb}.chart-card{padding:20px 28px}.chart-card .explanation{margin:4px 0 0;color:#465b5a}.chart-card .plotly-graph-div{width:100%}footer{font-size:13px;color:#5b6b69;margin-bottom:36px}a{color:#087c72}@media(max-width:680px){.hero,.chart-card,footer{margin:12px;padding:18px}.kpis{grid-template-columns:repeat(2,1fr)}}
</style></head><body>{body}</body></html>""".format(body="\n".join(parts))
OUT.write_text(html, encoding="utf-8")
print(f"Wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")
print(f"Summary: {len(df):,} titles; {movie_pct:.1f}% movies; median runtime {median_runtime:.0f} min; peak release year {peak_year}.")
