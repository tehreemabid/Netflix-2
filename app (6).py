from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Netflix Shows Dashboard", page_icon="🎬", layout="wide")
px.defaults.color_discrete_sequence = ["#E50914"]

st.title("🎬 Netflix Shows Dashboard")
st.caption("Explore titles, ratings and viewership. The source data is never modified.")

# ---------- Load data ----------
local_files = sorted(Path(".").glob("Netflix*.csv"))
uploaded = st.sidebar.file_uploader("Upload CSV", type="csv")
source = uploaded or (local_files[0] if local_files else None)
if source is None:
    st.info("Upload your Netflix CSV file from the sidebar to begin.")
    st.stop()

df = pd.read_csv(source)

# Numeric copy used only for charts and averages ("Unknown" is treated as blank)
view = df.copy()
for col in ["release_year", "imdb_rating", "trp_rating", "estimated_viewers_millions"]:
    view[col] = pd.to_numeric(view[col], errors="coerce")

# ---------- Filters ----------
st.sidebar.header("Filters")
search = st.sidebar.text_input("Search title")
if search:
    view = view[view["title"].str.contains(search, case=False, na=False, regex=False)]

for col, label in [("type", "Type"), ("platform", "Platform"), ("country", "Country"),
                   ("genre", "Genre"), ("age_rating", "Age rating")]:
    picked = st.sidebar.multiselect(label, sorted(df[col].dropna().unique()))
    if picked:
        view = view[view[col].isin(picked)]

years = pd.to_numeric(df["release_year"], errors="coerce").dropna()
low, high = int(years.min()), int(years.max())
if low < high:
    chosen = st.sidebar.slider("Release year", low, high, (low, high))
    if chosen != (low, high):
        view = view[view["release_year"].between(*chosen)]

if view.empty:
    st.warning("No titles match these filters.")
    st.stop()

# ---------- Key numbers ----------
def average(col):
    value = view[col].mean()
    return "N/A" if pd.isna(value) else f"{value:.2f}"

c1, c2, c3, c4 = st.columns(4)
c1.metric("Titles", len(view))
c2.metric("Average IMDb", average("imdb_rating"))
c3.metric("Average TRP", average("trp_rating"))
c4.metric("Total viewers (M)", f"{view['estimated_viewers_millions'].sum():,.1f}")

# ---------- Tabs ----------
overview, ratings, top, data = st.tabs(["Overview", "Ratings", "Top 10", "Data"])

def top_counts(col, title):
    counts = view[col].value_counts().head(10).rename_axis(col).reset_index(name="titles")
    fig = px.bar(counts, x="titles", y=col, orientation="h", title=title)
    fig.update_yaxes(autorange="reversed", title=None)
    return fig

with overview:
    left, right = st.columns(2)
    left.plotly_chart(px.pie(view, names="type", title="Movies vs TV Shows", hole=0.5,
                             color_discrete_sequence=["#E50914", "#831010", "#B3B3B3"]))
    right.plotly_chart(top_counts("country", "Top countries"))
    left.plotly_chart(top_counts("genre", "Top genres"))
    right.plotly_chart(top_counts("platform", "Top platforms"))
    st.plotly_chart(px.histogram(view, x="release_year", title="Titles by release year"))

with ratings:
    left, right = st.columns(2)
    left.plotly_chart(px.histogram(view, x="imdb_rating", nbins=20, title="IMDb rating spread"))
    right.plotly_chart(px.histogram(view, x="trp_rating", nbins=20, title="TRP rating spread"))
    st.plotly_chart(px.scatter(view, x="imdb_rating", y="estimated_viewers_millions",
                               hover_name="title", title="IMDb rating vs viewers (millions)"))

with top:
    metrics = {"Viewers (millions)": "estimated_viewers_millions",
               "IMDb rating": "imdb_rating", "TRP rating": "trp_rating"}
    choice = st.selectbox("Rank by", list(metrics))
    ranked = view.nlargest(10, metrics[choice])
    st.dataframe(ranked[["title", "type", "country", "release_year", metrics[choice]]],
                 hide_index=True)

with data:
    rows = df.loc[view.index]
    st.dataframe(rows, hide_index=True)
    st.download_button("Download filtered data", rows.to_csv(index=False),
                       "filtered_netflix.csv", "text/csv")
