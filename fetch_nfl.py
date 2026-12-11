import os
import json
import time
import requests
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("fantasy_ops.log"),
        logging.StreamHandler()
    ]
)

BASE_HOST = "api." + "sleeper.app"
TRENDING_URL = f"https://{BASE_HOST}/v1/players/nfl/trending/add?lookback_hours=24&limit=10"
PLAYERS_URL = f"https://{BASE_HOST}/v1/players/nfl"
CACHE_FILE = "players_cache.json"
CACHE_TTL_SECONDS = 86400  # Refresh player directory once every 24 hours

def get_player_directory():
    # Use local cache if it exists and is less than 24 hours old
    if os.path.exists(CACHE_FILE):
        age = time.time() - os.path.getmtime(CACHE_FILE)
        if age < CACHE_TTL_SECONDS:
            logging.info("Loading NFL player directory from local cache...")
            with open(CACHE_FILE, "r") as f:
                return json.load(f)

    logging.info("Downloading NFL player directory (~15MB) and caching locally...")
    resp = requests.get(PLAYERS_URL, timeout=15)
    resp.raise_for_status()
    players = resp.json()
    with open(CACHE_FILE, "w") as f:
        json.dump(players, f)
    return players

def check_trending_and_injuries():
    try:
        players = get_player_directory()
        logging.info("Fetching top 10 trending waiver wire adds...")
        trend_resp = requests.get(TRENDING_URL, timeout=5)
        trend_resp.raise_for_status()
        trending = trend_resp.json()

        for idx, item in enumerate(trending, start=1):
            pid = str(item.get("player_id"))
            info = players.get(pid, {})
            name = info.get("full_name", f"Unknown ({pid})")
            pos = info.get("position", "N/A")
            team = info.get("team", "FA")
            injury = info.get("injury_status") or "Healthy"
            adds = item.get("count")

            logging.info(f"#{idx} {name} ({pos} - {team}) | Status: {injury} | 24h Adds: {adds}")

    except requests.exceptions.RequestException as e:
        logging.error(f"CRITICAL: API failure -> {e}")

if __name__ == "__main__":
    check_trending_and_injuries()
