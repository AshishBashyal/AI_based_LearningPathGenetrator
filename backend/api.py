# api.py — Groq + YouTube API integration

import os
import requests
from groq import Groq
from dotenv import load_dotenv
from prompts import get_learning_path_prompt

load_dotenv()

GROQ_API_KEY    = os.getenv("GROQ_API_KEY", "")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")


def call_ai_model(prompt: str) -> str:
    """Sends a prompt to Groq and returns the response."""
    if not GROQ_API_KEY:
        return "[Groq error] GROQ_API_KEY not set in .env"
    try:
        client = Groq(api_key=GROQ_API_KEY)
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"[Groq error] {type(e).__name__}: {e}"


def generate_learning_path(topic: str) -> str:
    """Builds the prompt for a topic and calls the AI model."""
    if not topic or not topic.strip():
        return "Error: Please provide a valid topic."
    prompt = get_learning_path_prompt(topic.strip())
    return call_ai_model(prompt)


def get_youtube_videos(query: str, max_results: int = 3) -> list[dict]:
    """Fetches YouTube videos for a query. Returns [] if key not set."""
    if not YOUTUBE_API_KEY:
        return []
    try:
        params = {
            "part":       "snippet",
            "q":          query,
            "type":       "video",
            "maxResults": max_results,
            "key":        YOUTUBE_API_KEY,
        }
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/search",
            params=params,
            timeout=8,
        )
        data = r.json()
        if "error" in data:
            print(f"[YouTube error] {data['error']['message']}")
            return []
        return [
            {
                "title":   item["snippet"]["title"],
                "channel": item["snippet"]["channelTitle"],
                "url":     f"https://youtube.com/watch?v={item['id']['videoId']}",
            }
            for item in data.get("items", [])
        ]
    except Exception as e:
        print(f"[YouTube error] {e}")
        return []
