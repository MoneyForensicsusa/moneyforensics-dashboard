import os
import json
import pickle
import datetime
import streamlit as st
import plotly.graph_objects as go
import requests
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

load_dotenv()

st.set_page_config(
    page_title="Money Forensics — Agent Dashboard",
    page_icon="🔍",
    layout="wide"
)

st.markdown("""
<style>
    .stApp { background-color: #0a0a0f; color: #f0f0f8; }
    .metric-card {
        background: #13131f;
        border: 1px solid rgba(255,255,255,0.07);
        border-radius: 12px;
        padding: 1.5rem;
        text-align: center;
        margin-bottom: 1rem;
    }
    .metric-value { font-size: 2.2rem; font-weight: 800; color: #00e5ff; }
    .metric-label { font-size: 0.72rem; color: #6b7280; text-transform: uppercase; letter-spacing: 0.1em; }
    .section-header {
        font-size: 1.1rem; font-weight: 700; color: #00e5ff;
        margin-bottom: 1rem; padding-bottom: 0.5rem;
        border-bottom: 1px solid rgba(0,229,255,0.2);
    }
    .clip-card {
        background: #13131f;
        border: 1px solid rgba(255,255,255,0.07);
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin-bottom: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

def get_youtube():
    try:
        creds = None
        if os.path.exists("youtube_token.pickle"):
            with open("youtube_token.pickle", "rb") as f:
                creds = pickle.load(f)
        if creds and not creds.valid:
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
        return build("youtube", "v3", credentials=creds)
    except Exception as e:
        st.error(f"YouTube auth error: {e}")
        return None

@st.cache_data(ttl=300)
def get_youtube_stats():
    try:
        youtube = get_youtube()
        if not youtube:
            return []
        if not os.path.exists("video_ids.txt"):
            return []
        with open("video_ids.txt") as f:
            ids = f.read().strip().split(",")
        response = youtube.videos().list(
            part="snippet,statistics",
            id=",".join(ids)
        ).execute()
        clips = []
        for item in response.get("items", []):
            clips.append({
                "title": item["snippet"]["title"].replace(" | Money Forensics", ""),
                "video_id": item["id"],
                "views": int(item["statistics"].get("viewCount", 0)),
                "likes": int(item["statistics"].get("likeCount", 0)),
                "comments": int(item["statistics"].get("commentCount", 0)),
            })
        return clips
    except Exception as e:
        return []

@st.cache_data(ttl=60)
def get_comment_stats():
    try:
        seen_path = "comments/seen_comments.json"
        if os.path.exists(seen_path):
            with open(seen_path) as f:
                seen = json.load(f)
            return len(seen)
        return 0
    except:
        return 0

def get_pipeline_info():
    try:
        latest = None
        if os.path.exists("content"):
            for f in os.listdir("content"):
                if f.endswith("_upload_results.json"):
                    path = os.path.join("content", f)
                    mtime = os.path.getmtime(path)
                    if latest is None or mtime > latest[1]:
                        latest = (path, mtime)
        if latest:
            with open(latest[0]) as f:
                data = json.load(f)
            mod_time = datetime.datetime.fromtimestamp(latest[1])
            return {
                "last_run": mod_time.strftime("%b %d, %Y at %I:%M%p"),
                "video_id": data.get("video_id", ""),
                "clips": len(data.get("youtube_uploads", []))
            }
    except:
        pass
    return {"last_run": "No runs yet", "video_id": "", "clips": 0}

def get_facebook_queue():
    try:
        if os.path.exists("facebook_queue.json"):
            with open("facebook_queue.json") as f:
                return json.load(f)
        return []
    except:
        return []

# ─── Header ───
st.markdown("""
<div style='padding: 1.5rem 0 0.5rem 0;'>
    <h1 style='font-size: 2rem; font-weight: 800; color: #f0f0f8; margin: 0;'>🔍 Money Forensics</h1>
    <p style='color: #6b7280; font-size: 0.8rem; margin: 0.25rem 0 0 0; font-family: monospace;'>
        // Autonomous AI Content Pipeline — Live Dashboard
    </p>
</div>
""", unsafe_allow_html=True)

col_r, col_t = st.columns([1, 4])
with col_r:
    if st.button("🔄 Refresh"):
        st.cache_data.clear()
        st.rerun()
with col_t:
    st.markdown(f"<p style='color:#6b7280;font-size:0.8rem;padding-top:0.6rem;'>Updated: {datetime.datetime.now().strftime('%I:%M:%S %p')}</p>", unsafe_allow_html=True)

st.markdown("---")

# ─── Pipeline Overview ───
st.markdown("<div class='section-header'>// Pipeline Overview</div>", unsafe_allow_html=True)

pipeline = get_pipeline_info()
yt_clips = get_youtube_stats()
comments_seen = get_comment_stats()
fb_queue = get_facebook_queue()
fb_posted = sum(1 for c in fb_queue if c.get("posted"))

total_views = sum(c["views"] for c in yt_clips)
total_likes = sum(c["likes"] for c in yt_clips)
total_comments = sum(c["comments"] for c in yt_clips)

cols = st.columns(6)
metrics = [
    (len(yt_clips), "YT Clips Live"),
    (total_views, "Total Views"),
    (total_likes, "Total Likes"),
    (total_comments, "YT Comments"),
    (comments_seen, "Comments Scored"),
    (fb_posted, "FB Reels Posted"),
]
for col, (val, label) in zip(cols, metrics):
    with col:
        st.markdown(f"""
        <div class='metric-card'>
            <div class='metric-value'>{val:,}</div>
            <div class='metric-label'>{label}</div>
        </div>""", unsafe_allow_html=True)

st.markdown(f"""
<div class='clip-card'>
    <span style='color:#6b7280;font-size:0.75rem;font-family:monospace;'>LAST PIPELINE RUN</span><br>
    <span style='color:#f0f0f8;font-weight:600;'>{pipeline['last_run']}</span>
    &nbsp;&nbsp;<span style='color:#6b7280;font-size:0.8rem;'>Source: {pipeline['video_id']}</span>
</div>
""", unsafe_allow_html=True)

st.markdown("---")

# ─── YouTube Performance ───
st.markdown("<div class='section-header'>// YouTube Performance</div>", unsafe_allow_html=True)

if yt_clips:
    col_chart, col_list = st.columns([1, 1])

    with col_chart:
        titles = [c["title"][:35] + "..." if len(c["title"]) > 35 else c["title"] for c in yt_clips]
        views = [c["views"] for c in yt_clips]
        fig = go.Figure(go.Bar(
            x=views, y=titles, orientation='h',
            marker_color='#00e5ff', marker_opacity=0.8
        ))
        fig.update_layout(
            title="Views by Clip",
            paper_bgcolor='#13131f', plot_bgcolor='#13131f',
            font_color='#f0f0f8', title_font_color='#00e5ff',
            height=280, margin=dict(l=10, r=10, t=40, b=10),
            xaxis=dict(gridcolor='rgba(255,255,255,0.05)'),
            yaxis=dict(gridcolor='rgba(255,255,255,0.05)')
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_list:
        st.markdown("<br>", unsafe_allow_html=True)
        for clip in yt_clips:
            st.markdown(f"""
            <div class='clip-card'>
                <div style='font-size:0.82rem;font-weight:600;color:#f0f0f8;margin-bottom:0.25rem;'>{clip['title'][:55]}</div>
                <div style='display:flex;gap:1.5rem;'>
                    <span style='color:#00e5ff;font-family:monospace;font-size:0.8rem;'>👁 {clip['views']:,}</span>
                    <span style='color:#10b981;font-family:monospace;font-size:0.8rem;'>👍 {clip['likes']}</span>
                    <span style='color:#f59e0b;font-family:monospace;font-size:0.8rem;'>💬 {clip['comments']}</span>
                    <a href='https://youtu.be/{clip["video_id"]}' target='_blank' style='color:#6b7280;font-size:0.75rem;'>Watch →</a>
                </div>
            </div>
            """, unsafe_allow_html=True)
else:
    st.info("No YouTube data available.")

st.markdown("---")

# ─── Facebook Queue ───
st.markdown("<div class='section-header'>// Facebook Reels Queue</div>", unsafe_allow_html=True)

if fb_queue:
    slot_times = {1: "6:30pm CT", 2: "7:30pm CT", 3: "8:30pm CT", 4: "9:30pm CT", 5: "10:30pm CT"}
    for clip in fb_queue:
        clip_num = clip.get("clip_number")
        posted = clip.get("posted", False)
        status_color = "#10b981" if posted else "#f59e0b"
        status_text = "Posted" if posted else "Queued"
        status_dot = "●"
        st.markdown(f"""
        <div class='clip-card'>
            <span style='color:{status_color};font-size:0.8rem;font-family:monospace;'>{status_dot} {status_text}</span>
            &nbsp;&nbsp;
            <span style='color:#f0f0f8;font-size:0.85rem;font-weight:600;'>Clip {clip_num}</span>
            &nbsp;&nbsp;
            <span style='color:#6b7280;font-size:0.75rem;'>{slot_times.get(clip_num, "")}</span>
        </div>
        """, unsafe_allow_html=True)
else:
    st.markdown("""
    <div class='clip-card'>
        <span style='color:#6b7280;'>No Facebook queue yet. Will populate after next pipeline run.</span>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ─── Comment Monitoring ───
st.markdown("<div class='section-header'>// Comment Monitoring Agent</div>", unsafe_allow_html=True)

col_m1, col_m2, col_m3, col_m4 = st.columns(4)
with col_m1:
    st.markdown(f"""<div class='metric-card'>
        <div class='metric-value' style='color:#10b981;font-size:1.5rem;'>ACTIVE</div>
        <div class='metric-label'>Agent Status</div>
    </div>""", unsafe_allow_html=True)
with col_m2:
    st.markdown(f"""<div class='metric-card'>
        <div class='metric-value'>{comments_seen}</div>
        <div class='metric-label'>Total Scored</div>
    </div>""", unsafe_allow_html=True)
with col_m3:
    st.markdown(f"""<div class='metric-card'>
        <div class='metric-value'>15min</div>
        <div class='metric-label'>Check Interval</div>
    </div>""", unsafe_allow_html=True)
with col_m4:
    st.markdown(f"""<div class='metric-card'>
        <div class='metric-value'>2</div>
        <div class='metric-label'>Platforms</div>
    </div>""", unsafe_allow_html=True)

st.markdown("---")

# ─── Footer ───
st.markdown("""
<div style='text-align:center;padding:1rem;color:#6b7280;font-size:0.72rem;font-family:monospace;'>
    🔍 Money Forensics Autonomous Pipeline · Built by Ifechukwu Eyeh · Austin, Texas
</div>
""", unsafe_allow_html=True)
