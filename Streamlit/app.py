# app.py
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import os

# ─── CONFIG ───────────────────────────────────────────────
st.set_page_config(
    page_title="Repo Visualizer",
    page_icon="🐙",
    layout="wide"
)

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")  # or st.secrets["GITHUB_TOKEN"]
HEADERS = {"Authorization": f"token {GITHUB_TOKEN}"} if GITHUB_TOKEN else {}

# ─── HELPERS ──────────────────────────────────────────────
def gh(endpoint):
    """Call GitHub API."""
    r = requests.get(f"https://api.github.com{endpoint}", headers=HEADERS)
    r.raise_for_status()
    return r.json()

@st.cache_data(ttl=300)  # cache for 5 minutes
def get_repo(owner, repo):
    return gh(f"/repos/{owner}/{repo}")

@st.cache_data(ttl=300)
def get_commits(owner, repo, per_page=100):
    return gh(f"/repos/{owner}/{repo}/commits?per_page={per_page}")

@st.cache_data(ttl=300)
def get_contributors(owner, repo):
    return gh(f"/repos/{owner}/{repo}/contributors")

@st.cache_data(ttl=300)
def get_languages(owner, repo):
    return gh(f"/repos/{owner}/{repo}/languages")

@st.cache_data(ttl=300)
def get_issues(owner, repo):
    return gh(f"/repos/{owner}/{repo}/issues?state=all&per_page=100")

# ─── SIDEBAR ──────────────────────────────────────────────
with st.sidebar:
    st.title("📊 Repo Visualizer")
    repo_input = st.text_input("GitHub repo (owner/repo)", "facebook/react")
    owner, repo = repo_input.split("/") if "/" in repo_input else ("", "")

if not owner or not repo:
    st.warning("Enter a valid `owner/repo` in the sidebar.")
    st.stop()

# ─── LOAD DATA ────────────────────────────────────────────
try:
    repo_data      = get_repo(owner, repo)
    commits_data   = get_commits(owner, repo)
    contributors   = get_contributors(owner, repo)
    languages      = get_languages(owner, repo)
    issues_data    = get_issues(owner, repo)
except Exception as e:
    st.error(f"Failed to fetch data: {e}")
    st.stop()

# ─── CHAPTER 1: OVERVIEW ──────────────────────────────────
st.title(f"📦 {repo_data['full_name']}")
st.markdown(f"> {repo_data.get('description', 'No description')}")

col1, col2, col3, col4 = st.columns(4)
col1.metric("⭐ Stars",    repo_data["stargazers_count"])
col2.metric("🍴 Forks",   repo_data["forks_count"])
col3.metric("👁 Watchers", repo_data["watchers_count"])
col4.metric("🐛 Open Issues", repo_data["open_issues_count"])

st.divider()

# ─── CHAPTER 2: LANGUAGES ─────────────────────────────────
st.header("🧑‍💻 Language Breakdown")

if languages:
    lang_df = pd.DataFrame(languages.items(), columns=["Language", "Bytes"])
    fig = px.pie(
        lang_df, names="Language", values="Bytes",
        hole=0.4, color_discrete_sequence=px.colors.qualitative.Pastel
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ─── CHAPTER 3: COMMIT ACTIVITY ───────────────────────────
st.header("📈 Commit Activity")

if commits_data:
    df_commits = pd.DataFrame([{
        "date": c["commit"]["author"]["date"][:10],
        "author": c["commit"]["author"]["name"],
        "message": c["commit"]["message"][:80]
    } for c in commits_data])

    df_commits["date"] = pd.to_datetime(df_commits["date"])
    daily = df_commits.groupby("date").size().reset_index(name="commits")

    fig2 = px.bar(
        daily, x="date", y="commits",
        color="commits", color_continuous_scale="Blues",
        title="Commits Over Time"
    )
    st.plotly_chart(fig2, use_container_width=True)

    # Author breakdown
    author_counts = df_commits["author"].value_counts().reset_index()
    author_counts.columns = ["Author", "Commits"]
    fig3 = px.bar(
        author_counts.head(10), x="Author", y="Commits",
        color="Commits", color_continuous_scale="Teal",
        title="Top 10 Commit Authors"
    )
    st.plotly_chart(fig3, use_container_width=True)

st.divider()

# ─── CHAPTER 4: CONTRIBUTORS ──────────────────────────────
st.header("👥 Contributors")

if contributors:
    contrib_df = pd.DataFrame([{
        "Login": c["login"],
        "Contributions": c["contributions"],
        "Profile": c["html_url"]
    } for c in contributors[:20]])

    fig4 = px.bar(
        contrib_df, x="Login", y="Contributions",
        color="Contributions", color_continuous_scale="Oranges",
        title="Top Contributors"
    )
    st.plotly_chart(fig4, use_container_width=True)
    st.dataframe(contrib_df, use_container_width=True)

st.divider()

# ─── CHAPTER 5: ISSUES ────────────────────────────────────
st.header("🐛 Issues")

if issues_data:
    issues_df = pd.DataFrame([{
        "title": i["title"],
        "state": i["state"],
        "created": i["created_at"][:10],
        "labels": ", ".join(l["name"] for l in i.get("labels", []))
    } for i in issues_data if "pull_request" not in i])

    open_c   = (issues_df["state"] == "open").sum()
    closed_c = (issues_df["state"] == "closed").sum()

    fig5 = go.Figure(go.Pie(
        labels=["Open", "Closed"],
        values=[open_c, closed_c],
        marker_colors=["#ef4444", "#22c55e"],
        hole=0.5
    ))
    fig5.update_layout(title="Issue Status")

    st.plotly_chart(fig5, use_container_width=True)

    # Filter
    state_filter = st.selectbox("Filter by state", ["all", "open", "closed"])
    filtered = issues_df if state_filter == "all" else issues_df[issues_df["state"] == state_filter]
    st.dataframe(filtered, use_container_width=True)


########################################################################################
################ TEST IMPORT CHARTS ###################
########################################################

import streamlit.components.v1 as components


# Load and display a chart from the charts folder
with open("../charts/1_stacked_area.html", "r", encoding="utf-8") as f:
    html_content = f.read()

components.html(html_content, height=500, scrolling=False)


#############################
####### Image upload test ##

col1, col2, col3, col4 = st.columns([1, 1, 1, 1])

with col2:
    st.image(
        "../images/Artem/Germany Longtitude and Latitude.png",
        caption="Germany Grid Chart",
        width=600,
    use_container_width=False   # OR stretch to full page width
    )

# st.image(
#     "../images/Artem/Germany Longtitude and Latitude.png",
#     caption="Germany Grid Chart",
#     width=600,
#     use_container_width=False   # OR stretch to full page width
# )

#################################
# Compare two images ###

from streamlit_image_comparison import image_comparison

image_comparison(
    img1="../images/Artem/Germany Longtitude and Latitude.png",
    img2="../images/Artem/germanyGrid.gif",
    label1="Before",
    label2="After",
)

#########################
#### Tabs und Animationen
#######################

import streamlit as st
import streamlit.components.v1 as components

tab1, tab2, tab3 = st.tabs(["📊 Energy Mix", "🎬 Animation", "📝 About"])

with tab1:
    st.header("Energy Mix Germany")
    with open("../charts/7_wind_solar_monthly.html", "r", encoding="utf-8") as f:
        components.html(f.read(), height=500)

with tab2:
    st.header("Animated Visualizetions")
    st.write("Chose an animation:")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("▶️ Play development over time"):
            with open("../charts/2 Renewable Share %.html", "r", encoding="utf-8") as f:
                components.html(f.read(), height=500)
    with col2:
        if st.button("▶️ Play comparsion"):
            with open("../charts/6_donut.html", "r", encoding="utf-8") as f:
                components.html(f.read(), height=500)

with tab3:
    st.header("Über dieses Dashboard")
    st.write("Dieses Dashboard visualisiert den deutschen Energiemix.")


from functions import navigation

navigation()

