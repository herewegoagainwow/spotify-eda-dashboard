import streamlit as st
import pandas as pd
import plotly.express as px
import seaborn as sns
import matplotlib.pyplot as plt

# ---------------------------
# Load Data
# ---------------------------
@st.cache_data
def load_data():
    return pd.read_csv("spotify.csv")

df = load_data()

st.set_page_config(page_title="Spotify Interactive Explorer", layout="wide")
st.title("🎶 Spotify Interactive EDA Dashboard")

# ---------------------------
# Sidebar Filters
# ---------------------------
st.sidebar.header("Filters")

# Genre filter
genres = df['track_genre'].dropna().unique()
selected_genres = st.sidebar.multiselect("Select Genre(s):", options=genres, default=[])

# Popularity range
pop_range = st.sidebar.slider("Popularity Range:", 0, 100, (0, 100))

# Explicit filter
explicit_choice = st.sidebar.selectbox("Explicit Content:", ["Both", "Explicit Only", "Non-Explicit"])

# Apply filters
filtered_df = df.copy()
if selected_genres:
    filtered_df = filtered_df[filtered_df['track_genre'].isin(selected_genres)]
filtered_df = filtered_df[(filtered_df['popularity'] >= pop_range[0]) & (filtered_df['popularity'] <= pop_range[1])]
if explicit_choice == "Explicit Only":
    filtered_df = filtered_df[filtered_df['explicit'] == True]
elif explicit_choice == "Non-Explicit":
    filtered_df = filtered_df[filtered_df['explicit'] == False]

st.sidebar.markdown(f"**Rows after filtering:** {len(filtered_df)}")

# ---------------------------
# KPIs
# ---------------------------
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Total Tracks", len(filtered_df))
with col2:
    st.metric("Zero-Popularity Tracks", (filtered_df['popularity'] == 0).sum())
with col3:
    st.metric("Avg Tempo", round(filtered_df['tempo'].mean(), 2))

# ---------------------------
# Dynamic Chart Section
# ---------------------------
st.subheader("📊 Explore the Data Your Way")

chart_type = st.selectbox("Choose Chart Type:", ["Histogram", "Scatter", "Boxplot", "Violin", "Correlation Heatmap"])

if chart_type == "Histogram":
    col = st.selectbox("Select Column for Histogram:", filtered_df.select_dtypes(include=['int64', 'float64']).columns)
    fig = px.histogram(filtered_df, x=col, nbins=30, title=f"Distribution of {col}")
    st.plotly_chart(fig, use_container_width=True)

elif chart_type == "Scatter":
    x_axis = st.selectbox("X-axis:", filtered_df.select_dtypes(include=['int64', 'float64']).columns, index=0)
    y_axis = st.selectbox("Y-axis:", filtered_df.select_dtypes(include=['int64', 'float64']).columns, index=1)
    color_by = st.selectbox("Color By:", filtered_df.select_dtypes(include=['int64', 'float64']).columns, index=2)
    fig = px.scatter(filtered_df.sample(min(5000, len(filtered_df))),
                     x=x_axis, y=y_axis, color=color_by,
                     hover_data=["track_name", "artists", "track_genre"],
                     title=f"{x_axis} vs {y_axis}")
    st.plotly_chart(fig, use_container_width=True)

elif chart_type == "Boxplot":
    cat = st.selectbox("Categorical Feature (X-axis):", ["track_genre"])
    num = st.selectbox("Numeric Feature (Y-axis):", filtered_df.select_dtypes(include=['int64', 'float64']).columns)

    box_df = filtered_df.copy()
    if box_df[cat].nunique() > 10:  # limit categories
        top_cats = box_df[cat].value_counts().nlargest(10).index
        box_df = box_df[box_df[cat].isin(top_cats)]

    fig = px.box(box_df, x=cat, y=num, points="all", title=f"{num} by {cat}")
    st.plotly_chart(fig, use_container_width=True)

elif chart_type == "Violin":
    x_axis = st.selectbox("Categorical Feature (X-axis):", ["track_genre", "explicit"])
    y_axis = st.selectbox("Numeric Feature (Y-axis):", filtered_df.select_dtypes(include=['int64', 'float64']).columns)
    color_by = st.selectbox("Color By:", ["track_genre", "explicit"], index=0)

    violin_df = filtered_df.copy()
    if violin_df[x_axis].nunique() > 10:
        top_cats = violin_df[x_axis].value_counts().nlargest(10).index
        violin_df = violin_df[violin_df[x_axis].isin(top_cats)]

    fig = px.violin(
        violin_df,
        x=x_axis,
        y=y_axis,
        color=color_by,
        box=True,
        points="all",
        title=f"{y_axis} by {x_axis}"
    )
    st.plotly_chart(fig, use_container_width=True)


elif chart_type == "Correlation Heatmap":
    features = st.multiselect(
        "Select Features for Correlation:",
        filtered_df.select_dtypes(include=['int64', 'float64']).columns.tolist(),
        default=["danceability", "energy", "valence", "tempo"]
    )
    if len(features) < 2:
        st.warning("Please select at least two features.")
    else:
        corr = filtered_df[features].corr()
        fig, ax = plt.subplots(figsize=(10, 8))
        sns.heatmap(corr, annot=True, cmap="coolwarm", center=0, ax=ax)
        st.pyplot(fig)

# ---------------------------
# Drilldown Table
# ---------------------------
st.subheader("🔎 Drilldown: View Tracks")
artist_search = st.text_input("Search Artist:")
if artist_search:
    drilldown_df = filtered_df[filtered_df['artists'].str.contains(artist_search, case=False, na=False)]
    st.write(f"Showing {len(drilldown_df)} tracks for artist: {artist_search}")
    st.dataframe(drilldown_df[['track_name', 'artists', 'album_name', 'popularity', 'danceability', 'energy']].head(50))
else:
    st.dataframe(filtered_df[['track_name', 'artists', 'album_name', 'popularity', 'danceability', 'energy']].head(50))
    
    
# ---------------------------
# Top-N Analysis
# ---------------------------
st.subheader("🏆 Top-N Analysis")

analysis_type = st.selectbox("Analyze by:", ["Artists", "Genres"])
metric = st.selectbox("Metric:", ["Count of Tracks", "Average Popularity", "Average Energy", "Average Danceability"])
top_n = st.slider("Select Top-N:", 5, 20, 10)

if analysis_type == "Artists":
    group_col = "artists"
else:
    group_col = "track_genre"

if metric == "Count of Tracks":
    top_df = filtered_df[group_col].value_counts().nlargest(top_n).reset_index()
    top_df.columns = [group_col, "Count"]
    fig = px.bar(top_df, x=group_col, y="Count", title=f"Top {top_n} {analysis_type} by Track Count")

else:
    feature_map = {
        "Average Popularity": "popularity",
        "Average Energy": "energy",
        "Average Danceability": "danceability"
    }
    feat = feature_map[metric]
    top_df = filtered_df.groupby(group_col)[feat].mean().nlargest(top_n).reset_index()
    fig = px.bar(top_df, x=group_col, y=feat, title=f"Top {top_n} {analysis_type} by {metric}")
    
st.plotly_chart(fig, use_container_width=True)


# ---------------------------
# Export Option
# ---------------------------
st.download_button("💾 Download Filtered Data", filtered_df.to_csv(index=False), "filtered_spotify.csv", "text/csv")
