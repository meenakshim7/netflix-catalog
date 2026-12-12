# Netflix Catalog Explorer

An interactive Plotly dashboard exploring the question: **What does the Netflix catalog look like by format, release period, runtime, rating, category, and country?** It contains six chart types: bar, line, histogram, box plot, treemap, and horizontal bar. Plotly charts support hover details, zoom/pan, and legend filtering.

## Dataset

Download `netflix_titles.csv` from [Kaggle: Netflix titles](https://www.kaggle.com/datasets/shailajakodag1/netflix-titlescsv). The generator reads the local CSV and embeds aggregated chart values in the output HTML, not the CSV itself. Check the Kaggle dataset license before redistributing the raw CSV; the HTML still contains derived summaries.

## Build the standalone dashboard

1. Install Python 3.10 or newer.
2. Put `netflix_titles.csv` in a `data` folder beside `build_dashboard.py`, or pass its path on the command line.
3. In a terminal, move to this folder and run `python -m pip install -r requirements.txt`.
4. Run `python build_dashboard.py` (or `python build_dashboard.py path/to/netflix_titles.csv`).
5. Open `netflix_dashboard.html` in a browser. It is standalone apart from loading Plotly.js from its CDN, so an internet connection is needed to display charts.
6. Check the dashboard in a fresh browser window. If sharing it, confirm that your course permits publishing the resulting aggregated chart data.

## Publish

Add `build_dashboard.py`, `requirements.txt`, this README, and `netflix_dashboard.html` to your public GitHub repo after generating the HTML. Do not add the raw CSV unless its license allows it. Test the GitHub Pages URL or download the HTML and open it on a different machine before submitting.
