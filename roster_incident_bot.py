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

# Sleeper API Configuration
SLEEPER_HOST = "api." + "sleeper.app"
PLAYERS_URL = f"https://{SLEEPER_HOST}/v1/players/nfl"
CACHE_FILE = "players_cache.json"
STATE_FILE = "ticketed_incidents.json"

# Local Peppermint Helpdesk Configuration
HELPDESK_API = "http://localhost:5003"
ADMIN_EMAIL = "admin@admin.com"
ADMIN_PASSWORD = "1234"

# Define your Fantasy Starting Lineup (Edit these names to match active/injured NFL players)
MY_ROSTER = [
    "Brock Purdy",
    "Blake Corum",
    "Tony Pollard",
    "Nico Collins",
    "Rome Odunze",
    "Chig Okonkwo",
    "Christian Watson",
    "Jason Sanders"
]

def get_player_directory():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r") as f:
            return json.load(f)
    resp = requests.get(PLAYERS_URL, timeout=15)
    resp.raise_for_status()
    players = resp.json()
    with open(CACHE_FILE, "w") as f:
        json.dump(players, f)
    return players

def load_ticket_history():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {}

def save_ticket_history(history):
    with open(STATE_FILE, "w") as f:
        json.dump(history, f, indent=2)

def get_helpdesk_token():
    login_url = f"{HELPDESK_API}/api/v1/auth/login"
    resp = requests.post(login_url, json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=5)
    resp.raise_for_status()
    return resp.json().get("token")

def create_incident_ticket(token, player_name, pos, team, status):
    priority = "High" if status in ["Out", "IR", "Doubtful", "PUP"] else "Medium"
    title = f"[{priority.upper()} INCIDENT] {player_name} ({pos} - {team}) Status: {status}"
    detail = (
        f"Automated Roster Health Alert:\n\n"
        f"- Player: {player_name}\n"
        f"- Position / Team: {pos} ({team})\n"
        f"- New Injury Designation: {status}\n"
        f"- Required Action: Evaluate waiver wire replacements and adjust active lineup before kickoff."
    )
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "title": title,
        "detail": detail,
        "priority": priority,
        "email": ADMIN_EMAIL,
        "name": "Fantasy Ops Monitor"
    }
    resp = requests.post(f"{HELPDESK_API}/api/v1/ticket/create", json=payload, headers=headers, timeout=5)
    resp.raise_for_status()
    logging.info(f"TICKET CREATED -> {title}")

def run_monitor():
    players = get_player_directory()
    history = load_ticket_history()
    token = get_helpdesk_token()

    # Build lookup dictionary by full_name
    by_name = {
        info.get("full_name"): (pid, info)
        for pid, info in players.items()
        if info.get("full_name") in MY_ROSTER and info.get("active")
    }

    for name in MY_ROSTER:
        if name not in by_name:
            logging.warning(f"Player not found in directory: {name}")
            continue

        pid, info = by_name[name]
        status = info.get("injury_status") or "Healthy"
        pos = info.get("position", "N/A")
        team = info.get("team", "FA")

        logging.info(f"Checked {name} ({pos}-{team}): {status}")

        # Trigger ticket only if injured AND we haven't already ticketed this exact status
        if status != "Healthy" and history.get(pid) != status:
            create_incident_ticket(token, name, pos, team, status)
            history[pid] = status
        elif status == "Healthy" and pid in history:
            logging.info(f"RESOLVED: {name} returned to Healthy status.")
            del history[pid]

    save_ticket_history(history)

if __name__ == "__main__":
    run_monitor()
