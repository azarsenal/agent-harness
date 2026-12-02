# Agent harness: first run on a Mac

A small support-ticket agent in plain Python. It reads a ticket, looks up the
account in a SQLite database, and saves a reply draft. It needs no API key
and nothing from pip. Episodes 1 and 2 of the video series walk through every step.

Each episode has its own branch (`episode-02`, `episode-03`, …) holding exactly the code that
episode shows. `main` is the latest. Download the branch for the episode you're watching.

## 1. Install Python (episode 1)

Download a stable Python 3 macOS installer from the
[official Python downloads for macOS](https://www.python.org/downloads/macos/),
open the `.pkg` in Finder → Downloads, and follow the installer. Then open
Terminal (Command–Space, type Terminal, press Return) and check it:

```sh
python3 --version
```

## 2. Make the project folder

```sh
mkdir -p ~/Projects/agent-harness
cd ~/Projects/agent-harness
pwd
```

`pwd` prints a path that ends in `/Projects/agent-harness`.

## 3. Get the files (pick one way)

**Way one: GitHub.** Open the `episode-02` branch (the link in the video description),
click **Code** → **Download ZIP**. Safari usually unzips it in Downloads; otherwise
double-click the zip in Finder. Then:

```sh
cp -R ~/Downloads/agent-harness-episode-02/. ~/Projects/agent-harness/
```

**Way two: the zip file from the video description** (`agent-harness-files.zip`, on the
repository's Episode 2 release). Download it, unzip it in
Downloads the same way, then:

```sh
cp -R ~/Downloads/agent-harness-files/. ~/Projects/agent-harness/
```

**Way three: type the files yourself in nano.** Don't use TextEdit for code:
it turns straight quotes into curly quotes, and Python can't read those.

```sh
mkdir -p examples
nano examples/ticket.json
```

Type the ticket below, then press Control-O, Return (keeps the name), and Control-X.
Do the same with `nano harness.py` and the contents of [`harness.py`](harness.py).

```json
{
  "ticket_id": "T-100",
  "account_id": "A-100"
}
```

Check the files:

```sh
ls
```

You should see `examples` and `harness.py`.

## 4. Create and turn on a virtual environment

```sh
python3 -m venv .venv
source .venv/bin/activate
```

The first command prints nothing. After the second, your prompt starts with `(.venv)`.
From now on, type `python`, not `python3`.

```sh
python -m pip --version
python -c 'import sqlite3; print(sqlite3.sqlite_version)'
```

The pip path includes `.venv`. The second line prints SQLite's version
(for example `3.53.3`). SQLite is part of Python, so there is nothing to install yet.

## 5. Run the agent

```sh
python harness.py examples/ticket.json
```

Expected output, with your own home folder in the path:

```text
Draft T-100 is in /Users/<you>/Projects/agent-harness/data/harness.sqlite3
```

The harness reads the ticket, looks up account `A-100` (Jordan, Starter plan), and
saves one reply in the `drafts` table. The lookup and the save happen in one transaction.

## 6. Look inside the database

Type the first line at the normal prompt and the rest at the `sqlite>` prompt.

```text
sqlite3 -readonly data/harness.sqlite3
.tables
SELECT ticket_id, account_id, body FROM drafts;
.quit
```

Expected:

```text
accounts  drafts
T-100|A-100|Hi Jordan, thanks for reaching out. I found your Starter account. What can I help you with today?
```

## 7. Run it twice

Run `python harness.py examples/ticket.json` again (the up arrow brings it back), then count the drafts:

```sh
sqlite3 -readonly data/harness.sqlite3 'SELECT COUNT(*) FROM drafts;'
```

It prints `1`. The harness checks for an existing draft before it writes, so a retry never makes a second one.

## Coming back later

Your files and the database stay on disk. In a new Terminal window:

```sh
cd ~/Projects/agent-harness
source .venv/bin/activate
```

## Diagram

`diagrams/first-run.excalidraw` opens in [Excalidraw](https://excalidraw.com/) (menu → Open).
