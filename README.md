# Automated Fantasy Roster Incident & Alert Pipeline

A containerized IT incident management and API monitoring workflow that polls live NFL player injury telemetry and automatically generates prioritized helpdesk tickets when active roster players change injury status.

## Architecture & Tech Stack
* **Infrastructure:** Docker & Docker Compose (`Peppermint` open-source helpdesk + `PostgreSQL` database)
* **Automation & Scripting:** Python (`requests`, `logging`, JSON state management)
* **External Data Feed:** Sleeper Public NFL REST API (with 24-hour local JSON caching)
* **Network Analysis:** Wireshark (DNS resolution, TCP handshake, and local API traffic verification)

## Key Features
* **Local Reference Caching (`players_cache.json`):** Caches the ~15 MB NFL player directory locally with a 24-hour TTL to minimize bandwidth usage and respect external API rate limits.
* **Stateful Alerting (`ticketed_incidents.json`):** Tracks previously ticketed injury designations to prevent duplicate ticket spam across scheduled runs, and automatically clears resolved statuses when players return to `Healthy`.
* **Automated Triage:** Maps external injury severity (`Out`, `IR`, `Doubtful` -> `High`; `Questionable` -> `Medium`) into structured JSON payloads authenticated via JWT Bearer tokens.
* **Structured Observability (`fantasy_ops.log`):** Logs timestamped `INFO`, `WARNING`, and `ERROR` events for auditing and outage troubleshooting.

## Troubleshooting & Failure Testing Log
* **Entity Normalization Mismatch:** Player data was taken from my actual ESPN fantasy team, but Sleeper's data is public and ESPN's is not. I discovered that certain player names differed between ESPN and Sleeper,  (e.g., *Chigoziem Okonkwo* vs. *Chig Okonkwo*, plus team `DEF` abbreviations). Verified exact schema keys in the cached directory to ensure 100% roster match coverage.
* **Container Outage Simulation:** Stopped the `peppermint` container (`docker compose stop peppermint`) while the monitor ran to verify exception handling (`ConnectionError` logged cleanly to `fantasy_ops.log`) and confirmed data persistence via Docker volumes upon restart.
* **Stale State Cleanup:** When transitioning from a test roster to my ESPN roster, closed legacy tickets in the database and reset `ticketed_incidents.json` to re-baseline alert tracking.

## How to Run Locally
1. Start the ticketing stack: `docker compose up -d`
2. Activate the Python environment: `source venv/bin/activate`
3. Run the roster monitor: `python roster_incident_bot.py`
4. View open tickets at `http://localhost:3000`

## Project Screenshots

### 1. Automated Helpdesk Incident Dashboard (Peppermint)
![Helpdesk Dashboard](screenshots/01_helpdesk_dashboard.png)

### 2. Python Monitor & Structured Logging Output
![Terminal Automation](screenshots/02_terminal_automation.png)

### 3. Local API & TCP/HTTP Traffic Capture (Wireshark)
![Wireshark Capture](screenshots/03_wireshark_traffic.png)
