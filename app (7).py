from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Netflix Shows Dashboard", page_icon="🎬", layout="wide")
px.defaults.color_discrete_sequence = ["#E50914"]

# ---------- Visual style ----------
COLORS = ["#E50914", "#7C3AED", "#0891B2", "#EA580C", "#16A34A",
          "#DB2777", "#2563EB", "#CA8A04", "#0D9488", "#9333EA"]
LABELS = {"release_year": "Release year", "imdb_rating": "IMDb rating",
          "trp_rating": "TRP rating", "estimated_viewers_millions": "Viewers (millions)",
          "title": "Title", "type": "Type", "country": "Country", "genre": "Genre",
          "platform": "Platform", "titles": "Number of titles", "count": "Number of titles"}

st.markdown("""
<style>
.stApp {background: linear-gradient(135deg, #fff5f5 0%, #f5f3ff 50%, #ecfeff 100%);}
[data-testid="stHeader"] {background: transparent;}
[data-testid="stSidebar"] {background: linear-gradient(180deg, #1e1b4b, #4c1d95);}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] label p {color: #ffffff;}
.hero {background: linear-gradient(100deg, #b20710, #7c3aed 60%, #0369a1); color: #fff;
       padding: 28px 32px; border-radius: 18px; margin-bottom: 18px;
       box-shadow: 0 10px 28px rgba(76, 29, 149, .28);}
.hero h1 {color: #fff; margin: 0; padding: 0; font-size: 2.3rem;}
.hero p {margin: 8px 0 0; font-size: 1.05rem;}
.card {border-radius: 14px; padding: 16px 20px; color: #fff; margin-bottom: 10px;
       box-shadow: 0 6px 16px rgba(30, 27, 75, .18);}
.card span {display: block; font-size: .9rem;}
.card b {font-size: 2rem;}
h3 {color: #4c1d95 !important; border-left: 6px solid #e50914; padding-left: 12px !important;}
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {background: #fff; border-radius: 14px;
       padding: 8px; box-shadow: 0 4px 16px rgba(30, 27, 75, .10);}
button[data-baseweb="tab"] p, button[role="tab"] p {font-size: 1.05rem; font-weight: 700;}
[data-testid="stSidebar"] [data-testid="stSlider"] div {color: #ffffff;}
</style>
<div class="hero"><h1>🎬 Netflix Shows Dashboard</h1>
<p>Explore titles, ratings and viewership. The source data is never modified.</p></div>
""", unsafe_allow_html=True)

def style(fig):
    fig.update_layout(template="plotly_white", paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
                      font=dict(color="#1e1b4b", size=13), title_font=dict(size=18, color="#4c1d95"),
                      margin=dict(l=20, r=30, t=60, b=30), height=400)
    return fig

def show(fig, where=st):
    where.plotly_chart(style(fig), theme=None)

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
def card(where, label, value, start, end):
    where.markdown(f'<div class="card" style="background:linear-gradient(135deg,{start},{end})">'
                   f'<span>{label}</span><b>{value}</b></div>', unsafe_allow_html=True)

card(c1, "🎞️ Titles", len(view), "#b20710", "#e11d48")
card(c2, "⭐ Average IMDb", average("imdb_rating"), "#6d28d9", "#9333ea")
card(c3, "📺 Average TRP", average("trp_rating"), "#0e7490", "#0369a1")
card(c4, "👥 Total viewers (M)", f"{view['estimated_viewers_millions'].sum():,.1f}", "#c2410c", "#b45309")

# ---------- Tabs ----------
overview, ratings, top, data = st.tabs(["Overview", "Ratings", "Top 10", "Data"])

def top_counts(col, title):
    counts = view[col].value_counts().head(10).rename_axis(col).reset_index(name="titles")
    fig = px.bar(counts, x="titles", y=col, orientation="h", title=title, color=col,
                 text="titles", labels=LABELS, color_discrete_sequence=COLORS)
    fig.update_yaxes(autorange="reversed", title=None)
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(showlegend=False)
    return fig

def histogram(col, title, color, **kwargs):
    fig = px.histogram(view, x=col, title=title, labels=LABELS,
                       color_discrete_sequence=[color], **kwargs)
    fig.update_traces(marker_line_color="#ffffff", marker_line_width=1)
    fig.update_yaxes(title="Number of titles")
    return fig

with overview:
    st.subheader("Content overview")
    left, right = st.columns(2)
    pie = px.pie(view, names="type", title="Movies vs TV Shows", hole=0.55,
                 labels=LABELS, color_discrete_sequence=COLORS)
    pie.update_traces(textinfo="percent+label")
    show(pie, left)
    show(top_counts("country", "Top countries"), right)
    show(top_counts("genre", "Top genres"), left)
    show(top_counts("platform", "Top platforms"), right)
    show(histogram("release_year", "Titles by release year", "#7C3AED"))

with ratings:
    st.subheader("Ratings analysis")
    left, right = st.columns(2)
    show(histogram("imdb_rating", "IMDb rating spread", "#E50914", nbins=20), left)
    show(histogram("trp_rating", "TRP rating spread", "#0891B2", nbins=20), right)
    scatter = px.scatter(view, x="imdb_rating", y="estimated_viewers_millions", color="type",
                         hover_name="title", title="IMDb rating vs viewers (millions)",
                         labels=LABELS, color_discrete_sequence=COLORS)
    scatter.update_traces(marker=dict(size=10, opacity=0.75, line=dict(width=1, color="#ffffff")))
    show(scatter)

columns = {key: st.column_config.Column(text) for key, text in LABELS.items()}

with top:
    st.subheader("Top 10 titles")
    metrics = {"Viewers (millions)": "estimated_viewers_millions",
               "IMDb rating": "imdb_rating", "TRP rating": "trp_rating"}
    choice = st.selectbox("Rank by", list(metrics))
    ranked = view.nlargest(10, metrics[choice])
    bars = st.column_config.ProgressColumn(
        choice, format="%.1f", min_value=0,
        max_value=float(view[metrics[choice]].max() or 1), color="#7c3aed")
    st.dataframe(ranked[["title", "type", "country", "release_year", metrics[choice]]],
                 hide_index=True, column_config={**columns, metrics[choice]: bars,
                 "release_year": st.column_config.NumberColumn("Release year", format="%d")})

with data:
    st.subheader("Filtered data")
    rows = df.loc[view.index]
    st.dataframe(rows, hide_index=True, column_config=columns)
    st.download_button("Download filtered data", rows.to_csv(index=False),
                       "filtered_netflix.csv", "text/csv")
