# Beaver Habit Tracker

![GitHub Release](https://img.shields.io/github/v/release/daya0576/beaverhabits)
![Docker Pulls](https://img.shields.io/docker/pulls/daya0576/beaverhabits)
[![App Store](https://img.shields.io/badge/App_Store-iOS_%26_iPadOS-0D96F6?logo=apple&logoColor=white)](https://apps.apple.com/app/beaver-habit-tracker/id6761638183)
![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/daya0576/beaverhabits/fly.yml)
![Uptime Robot ratio (30 days)](https://img.shields.io/uptimerobot/ratio/m796940918-864324d021343c6ace874b58)

A self-hosted habit tracking app without "Goals"

> **Fork note (bad-habit tracking):** This fork of
> [daya0576/beaverhabits](https://github.com/daya0576/beaverhabits) adds an
> **Avoid** habit type for bad habits, alongside the original **Build**
> (good) habits. Each day of an Avoid habit is *clean*, *slipped*, or
> *unlogged*: click a day to cycle unlogged → clean → slipped → unlogged.
> Clean days extend the clean streak (an unlogged today doesn't break a
> streak ending yesterday), slipped days break it, and notes can record
> slip details. The habit page and stats page show current/best clean
> streak, clean days, and slipped days. Existing data without a habit
> type loads as Build, and export/import preserves type and day states.
> API: create/update habits with `"kind": "build" | "avoid"`, and log
> Avoid days via `POST /api/v1/habits/{id}/completions` with
> `"state": "clean" | "slipped" | "unlogged"` (legacy `"done"` still works;
> for Avoid habits it maps to clean/slipped). Slipped days can be listed
> with `GET .../completions?status=slipped`.
>
> The upstream Docker image does **not** include this feature — build the
> image from this fork. Homelab example (host port 8765, SQLite `DATABASE`
> storage on a persistent volume):
>
> ```yaml
> services:
>   beaverhabits:
>     container_name: beaverhabits
>     build:
>       context: .
>       dockerfile: docker/Dockerfile
>     image: beaverhabits-avoid:latest
>     user: "1000:1000" # match the owner of ./beaverhabits-data
>     environment:
>       - HABITS_STORAGE=DATABASE
>       - FIRST_DAY_OF_WEEK=6
>       - INDEX_HABIT_DATE_COLUMNS=7
>     volumes:
>       - ./beaverhabits-data:/app/.user
>     ports:
>       - "8765:8080"
>     restart: unless-stopped
> ```
>
> Then `docker compose up -d --build` and open `http://<homelab>:8765`.
> Upstream attribution and license are preserved below/in `LICENSE`.

<img src='https://github.com/daya0576/beaverhabits/assets/6239652/0418fa41-8985-46ef-b623-333b62b2f92e' width='250'>
<img src='https://github.com/daya0576/beaverhabits/assets/6239652/c0ce98cf-5a44-4bbc-8cd3-c7afb20af671' width='250'>
<img src='https://github.com/daya0576/beaverhabits/assets/6239652/516c19ca-9f55-4c21-9e6d-c8f0361a5eb2' width='250'>

# Derivatives

[Beaver Habit Tracker API How‐to Guide](https://github.com/daya0576/beaverhabits/wiki/Beaver-Habit-Tracker-API-How%E2%80%90to-Guide)

- [HabitDeck](https://github.com/nov1n/HabitDeck): Turn your Stream Deck into an interactive habit tracker
- [Apple Shortcut](https://github.com/daya0576/beaverhabits/discussions/50#discussion-7746029): A shortcut for sharing the App on iPhone
- [Home Assistant Switch](https://github.com/daya0576/beaverhabits/issues/55#issuecomment-2569685687): A switch for home assistant to mark a habit as done
- [CalDAV bridge](https://github.com/daya0576/beaverhabits/discussions/114): Run a calDAV server that hosts the habits as tasks
- [iOS & iPadOS App](https://apps.apple.com/app/beaver-habit-tracker/id6761638183): Offline-first native client on the App Store ([sync architecture](https://github.com/daya0576/beaverhabits/wiki/iOS-Native-App))
- ...


# Getting Started

## Cloud Service (SaaS)

Zero configuration, high availability, and low latency powered by global edge network.

- Demo: https://beaverhabits.com/demo
- Pricing Plans: https://beaverhabits.com
- iOS & iPadOS App: https://apps.apple.com/app/beaver-habit-tracker/id6761638183

## Self-Hosting

### Unraid

Simply search for "Beaver Habit Tracker" in the Community Apps store!

### Easypanel

[Easypanel](https://easypanel.io/) can deploy Beaver Habit Tracker with one click using its [official template](https://easypanel.io/templates/beaverhabits), which runs the Docker image above with a persistent volume for you.

### Weeny Cloud

[Deploy Beaver Habit Tracker on Weeny Cloud](https://weeny.cloud/deploy/beaver-habit-tracker) with one click, persistent storage, and a private HTTPS URL.

### Ship with Docker

```bash
docker run -d --name beaverhabits \
  -u $(id -u):$(id -g) \
  -e HABITS_STORAGE=USER_DISK \
  -v ./beaver/:/app/.user/ \
  -p 8080:8080 \
  daya0576/beaverhabits:latest
```

Or Docker Compose:
```yaml
services:
  beaverhabits:
    container_name: beaverhabits
    user: 1000:1000 # User permissions of your docker or default user.
    environment:
      # See the link below to find all the environment variables
      # https://github.com/daya0576/beaverhabits/wiki/Environment-variables
      - HABITS_STORAGE=USER_DISK # DATABASE stores in a single SQLite database named habits.db. USER_DISK option saves in a local json file.
      - TRUSTED_LOCAL_EMAIL=your@email.com # Skip authentication
      - INDEX_HABIT_DATE_COLUMNS=5 # Customize the date columns for the index page.
      - ENABLE_IOS_STANDALONE=true
    volumes:
      - ./beaver/:/app/.user/ # Change directory to match your docker file scheme.
    ports:
      - 8080:8080
    restart: unless-stopped
    image: daya0576/beaverhabits:latest
```

P.S. The container starts as nobody to increase the security and make it OpenShift compatible.
To avoid [permission issues](https://github.com/daya0576/beaverhabits/discussions/31), ensure that the UID owning the host folder aligns with the UID of the user inside the container.


## Development

BeaverHabits favors [uv](https://docs.astral.sh/uv/getting-started/) as package management tool. Here is how to set up the development environment:

```sh
# Install uv and all the dependencies
uv venv && uv sync

# Start the server
./start.sh dev
```

# Features

For a complete list of features, please visit our [Wiki page](https://github.com/daya0576/beaverhabits/wiki).

Inspired by:
- Android mobile app "Loop Habit Tracker" created by [@iSoron](https://github.com/iSoron/uhabits)
- NiceGUI Todo List example from [@zauberzeug](https://github.com/zauberzeug)

# Sponsor
<a href="https://www.buymeacoffee.com/henryzhu" target="_blank"><img src="https://cdn.buymeacoffee.com/buttons/default-yellow.png" alt="Buy Me A Coffee" height="41" width="174"></a>
