# Agent harness: first run on a Mac

A small support-ticket agent in plain Python. It reads a ticket, looks up the
account in a SQLite database, and saves a reply draft. Episodes 1 and 2 run it with no
model. Episode 3 adds `--live`: a Claude model asks the harness for the account, then
writes the reply. Episode 4 saves a checkpoint after every step, so a stopped run resumes.
Episode 5 retries a slow account lookup a few times, then gives up cleanly.
Episode 6 records a trace of every run and uses it to find a reply sent to the wrong account.
Episode 7 adds `eval.py`, which runs a set of test tickets and grades every reply.
Episode 8 fixes the account lookup and runs the eval again until every test passes.
The evals and observability series (from step 25) measures the harness: 30 test tickets, saved
runs with their cost, checks on every change, an AI grader, and traces in Arize Phoenix.
The video series walks through every step.

Each episode has its own branch (`episode-02`, `episode-03`, …) holding exactly the code that
episode shows. `main` is the latest. Download the branch for the episode you're watching.

## Watch the series

Two video series, about 3 minutes an episode. Each row links the video, the code exactly as that
episode shows it, and the steps below that go with it.

**Series 1: Build an agent harness** ([playlist](https://www.youtube.com/playlist?list=PLUqQredc77I8))

| # | Video | Code | Steps |
|---|---|---|---|
| 1 | [Install Python](https://www.youtube.com/watch?v=nXnBvVEVV8E) | — | [1](#1-install-python-episode-1) |
| 2 | [Run your first agent harness](https://www.youtube.com/watch?v=ZpYuTI-f2qg) | [`episode-02`](https://github.com/azarsenal/agent-harness/tree/episode-02) | [2–7](#2-make-the-project-folder) |
| 3 | [Follow the first tool call](https://www.youtube.com/watch?v=uR18piqeT-M) | [`episode-03`](https://github.com/azarsenal/agent-harness/tree/episode-03) | [8–10](#8-get-an-api-key-episode-3) |
| 4 | [Stop and resume a run](https://www.youtube.com/watch?v=MsR5-6reVFM) | [`episode-04`](https://github.com/azarsenal/agent-harness/tree/episode-04) | [11–13](#11-stop-a-run-after-the-lookup-episode-4) |
| 5 | [Recover from a timeout](https://www.youtube.com/watch?v=OA1NJBEhTKc) | [`episode-05`](https://github.com/azarsenal/agent-harness/tree/episode-05) | [14–16](#14-when-every-try-times-out-episode-5) |
| 6 | [Read a trace](https://www.youtube.com/watch?v=i0jyQSnc7js) | [`episode-06`](https://github.com/azarsenal/agent-harness/tree/episode-06) | [17–19](#17-a-reply-for-the-wrong-account-episode-6) |
| 7 | [Build an eval](https://www.youtube.com/watch?v=n_xxqdjQieU) | [`episode-07`](https://github.com/azarsenal/agent-harness/tree/episode-07) | [20–21](#20-run-the-eval-episode-7) |
| 8 | [Fix it and prove it](https://www.youtube.com/watch?v=m3M-xBWmsPY) | [`episode-08`](https://github.com/azarsenal/agent-harness/tree/episode-08) | [22–24](#22-fix-the-lookup-episode-8) |

**Series 2: Evals and observability** ([playlist](https://www.youtube.com/playlist?list=PLdj-RJDTVXag))

| # | Video | Code | Steps |
|---|---|---|---|
| 1 | [From 4 tests to 30](https://www.youtube.com/watch?v=GsBTC62x3y8) | [`evals-01`](https://github.com/azarsenal/agent-harness/tree/evals-01) | [25–26](#25-from-4-tests-to-30-evals-episode-1) |
| 2 | [Git and GitHub](https://www.youtube.com/watch?v=UsyP5K2pBPc) | [`evals-02`](https://github.com/azarsenal/agent-harness/tree/evals-02) | [27](#27-git-and-github-evals-episode-2) |
| 3 | [Run it on every change](https://www.youtube.com/watch?v=zJCqIu27dig) | [`evals-03`](https://github.com/azarsenal/agent-harness/tree/evals-03) | [28](#28-run-the-checks-on-every-change-evals-episode-3) |
| 4 | [Keep score over time](https://www.youtube.com/watch?v=WlOnwetoMXg) | [`evals-04`](https://github.com/azarsenal/agent-harness/tree/evals-04) | [29](#29-keep-score-over-time-evals-episode-4) |
| 5 | [What a good reply is](https://www.youtube.com/watch?v=0x03obCsPaM) | [`evals-05`](https://github.com/azarsenal/agent-harness/tree/evals-05) | [30](#30-what-a-good-reply-is-evals-episode-5) |
| 6 | [An AI grader](https://www.youtube.com/watch?v=1z86TwFnCfU) | [`evals-06`](https://github.com/azarsenal/agent-harness/tree/evals-06) | [31](#31-an-ai-grader-evals-episode-6) |
| 7 | [Grade the grader](https://www.youtube.com/watch?v=daAERHLBINY) | [`evals-07`](https://github.com/azarsenal/agent-harness/tree/evals-07) | [32](#32-grade-the-grader-evals-episode-7) |
| 8 | [Compare two models](https://www.youtube.com/watch?v=d-5fSuNMyAY) | [`evals-08`](https://github.com/azarsenal/agent-harness/tree/evals-08) | [33](#33-compare-two-models-evals-episode-8) |
| 9 | [See it in Phoenix](https://www.youtube.com/watch?v=XLVx43u8DNI) | [`evals-09`](https://github.com/azarsenal/agent-harness/tree/evals-09) | [34](#34-see-it-in-phoenix-evals-episode-9) |
| 10 | [Fix one failure at a time](https://www.youtube.com/watch?v=0GmPIGegoxY) | [`evals-10`](https://github.com/azarsenal/agent-harness/tree/evals-10) | [35](#35-fix-one-failure-at-a-time-evals-episode-10) |
| 11 | [Scores in Phoenix](https://www.youtube.com/watch?v=yY0HolVL2JA) | [`evals-11`](https://github.com/azarsenal/agent-harness/tree/evals-11) | [36](#36-scores-in-phoenix-evals-episode-11) |

The narration in these videos is a cloned voice, and some episodes open with a generated avatar.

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

**Way one: GitHub.** Open the branch for your episode (the link in the video description;
this copy is `episode-08`),
click **Code** → **Download ZIP**. Safari usually unzips it in Downloads; otherwise
double-click the zip in Finder. Then:

```sh
cp -R ~/Downloads/agent-harness-episode-08/. ~/Projects/agent-harness/
```

**Way two: the zip file from the video description** (`agent-harness-files.zip`, on the
repository's release for your episode, here Episode 8). Download it, unzip it in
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
(for example `3.53.3`). SQLite is part of Python. From episode 3 on, also install the
one library the harness uses:

```sh
python -m pip install -r requirements.txt
```

## 5. Run the agent

```sh
python harness.py examples/ticket.json
```

Expected output, with your own home folder in the path:

```text
Draft T-100 is in /Users/<you>/Projects/agent-harness/data/harness.sqlite3
```

The harness reads the ticket, looks up account `A-100` (Jordan, Starter plan), and
saves one reply in the `drafts` table. Just before it writes, it checks again for an
existing draft inside a transaction, so two runs at once still save only one reply.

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

## 8. Get an API key (episode 3)

1. Open [platform.claude.com/settings/keys](https://platform.claude.com/settings/keys)
   and sign in or create an account. A new account needs credits under **Billing** first.
   Each live run costs a small fraction of a dollar.
2. Click **Create Key**, name it `agent-harness`, and copy it. You only see it once.
3. In Terminal, run this line, paste the key when it asks, and press Return:

```sh
read -s "ANTHROPIC_API_KEY?Paste your key, then press Return: " && export ANTHROPIC_API_KEY
```

Nothing shows while you paste. That keeps the key off your screen and out of your
Terminal history. It lasts until you close this Terminal window. Never put the key in a
file you share or commit.

## 9. Run it live

```sh
python harness.py examples/plan-ticket.json --live
```

The new ticket (`T-101`) has a message from the customer. You'll see the model ask the
harness for the account, the harness answer, then the reply the model wrote:

```text
Model asked: lookup_account('A-100')
Harness answered: {"name": "Jordan", "plan": "Starter"}
Reply:
Hi Jordan, …
Draft T-101 is in /Users/<you>/Projects/agent-harness/data/harness.sqlite3
```

The model's wording changes from run to run. Run the same command again: the harness
sees the saved draft and stops before it calls the model, so a retry costs nothing.

## 10. What the harness controls

- **The loop.** `model_reply` sends the ticket, runs each tool the model asks for, sends the
  result back, and stops after `MAX_STEPS` (5) rounds.
- **The data.** `run_tool` only answers for the ticket's own account. Ask for any other and
  the model gets an error instead.
- **The write.** The model never touches the database. It returns text; the harness saves it,
  once per ticket.

## 11. Stop a run after the lookup (episode 4)

A new ticket, `T-102`, asks about adding a second person. Run it, but stop on purpose
right after the lookup:

```sh
python harness.py examples/team-ticket.json --live --stop-after-lookup
```

```text
Model asked: lookup_account('A-100')
Harness answered: {"name": "Jordan", "plan": "Starter"}
Stopped after the lookup. Run it again to resume.
```

Pressing Control-C during a live run does the same thing at whatever step it reached.

## 12. Look at the checkpoint

Open the database first, on its own:

```sh
sqlite3 -readonly data/harness.sqlite3
```

The prompt changes to `sqlite>`. Now type or paste these three lines there (typing them at the
`sqlite>` prompt keeps zsh from changing the `$` in them):

```sql
SELECT ticket_id, status, json_array_length(messages) FROM checkpoints;
SELECT json_extract(messages, '$[2].content[0].content') FROM checkpoints;
.quit
```

Expected:

```text
T-102|running|3
{"name": "Jordan", "plan": "Starter"}
```

The checkpoint is the whole conversation so far: the ticket, the model's request, and the
lookup result. There is no draft yet.

## 13. Resume

```sh
python harness.py examples/team-ticket.json --live
```

```text
Resuming T-102 from its checkpoint (3 messages)
Reply:
Hi Jordan, …
Draft T-102 is in /Users/<you>/Projects/agent-harness/data/harness.sqlite3
```

No `Model asked` line this time: the harness sent the saved conversation back exactly as
the model wrote it, so the model went straight to the reply. The checkpoint's status is now
`done`, and running it again changes nothing.

## 14. When every try times out (episode 5)

In real life the account data often lives on another server, and sometimes it doesn't answer
in time. The harness tries the lookup up to 3 times (`LOOKUP_TRIES`) and waits a little longer
before each new try. To practice, `--timeouts N` pretends the first N tries time out. A new
ticket, `T-103`, asks how to change an email address. First, let every try time out:

```sh
python harness.py examples/email-ticket.json --live --timeouts 3
```

```text
Model asked: lookup_account('A-100')
Lookup timed out (try 1 of 3). Trying again in 1 s.
Lookup timed out (try 2 of 3). Trying again in 2 s.
Error: The lookup timed out 3 times. Run it again later.
```

The harness stops instead of guessing, and saves no draft.

## 15. A slow lookup that gets through

Now only the first 2 tries time out:

```sh
python harness.py examples/email-ticket.json --live --timeouts 2
```

```text
Model asked: lookup_account('A-100')
Lookup timed out (try 1 of 3). Trying again in 1 s.
Lookup timed out (try 2 of 3). Trying again in 2 s.
Harness answered: {"name": "Jordan", "plan": "Starter"}
Reply:
Hi Jordan, …
Draft T-103 is in /Users/<you>/Projects/agent-harness/data/harness.sqlite3
```

The model never saw the timeouts. It asked one time and got one answer.

## 16. Retrying is safe

Run it again, then count the drafts for T-103:

```sh
python harness.py examples/email-ticket.json --live
sqlite3 -readonly data/harness.sqlite3 "SELECT COUNT(*) FROM drafts WHERE ticket_id = 'T-103';"
```

The count is `1`. Retrying is safe here for two reasons: a lookup only reads, and the draft
is saved under its ticket ID, which the harness checks before it writes.

## 17. A reply for the wrong account (episode 6)

The lookup got "forgiving" in this version: it ignores upper and lower case, and the start of
an ID is enough to find an account. The database now has a second customer, Riley, on
account `A-10`. A new ticket, `T-104`, comes from Riley:

```sh
python harness.py examples/upgrade-ticket.json --live
```

```text
Model asked: lookup_account('A-10')
Harness answered: {"name": "Jordan", "plan": "Starter"}
Reply:
Hi Jordan,

Thanks for reaching out! I can see your account is on the Starter plan. …
```

The reply is addressed to Jordan, and it says Starter. Riley is on Pro.

## 18. Read the trace

Every run writes one line per step into the `traces` table. Print this ticket's trace:

```sh
python harness.py examples/upgrade-ticket.json --trace
```

```text
Run 2026-12-03 07:11:31
  ticket   T-104 from account 'A-10'
  model    asked lookup_account('A-10')
  lookup   asked 'A-10', matched 'A-100' (Jordan, Starter)
  reply    starts 'Hi Jordan,\n\nThanks for reaching out! I c'
  draft    saved for account 'A-10'
```

Your date and time will differ. Each run adds its own block, newest last.

Read it top to bottom. The ticket says `A-10`. The model asked for `A-10`, so the model and
the guard did their jobs. The lookup line is where it goes wrong: it was asked for `A-10` and
matched `A-100`. Everything after that line is built on the wrong account.

## 19. Find the source

The lookup line points at `lookup_account` in `harness.py`. Its query is
`WHERE id LIKE ? || '%'`: `A-10%` means "starts with A-10", and `A-100` starts with `A-10`.
Check it in the database:

```sh
sqlite3 -readonly data/harness.sqlite3 "SELECT id, name FROM accounts WHERE id LIKE 'A-10%';"
```

```text
╭───────┬────────╮
│  id   │  name  │
╞═══════╪════════╡
│ A-100 │ Jordan │
│ A-10  │ Riley  │
╰───────┴────────╯
```

Two accounts match, and the harness took the first one. Episode 7 builds an eval that catches
this; episode 8 fixes it.

## 20. Run the eval (episode 7)

An eval is a list of test tickets, each with the answer it should get. `evals/cases.json`
has four: a valid account, the ambiguous `A-10`, an account that doesn't exist (`A-999`),
and one that doesn't exist but is the start of real IDs (`A-1`). `eval.py` runs each one in a
fresh, throwaway database and grades it. It needs no key:

```sh
python eval.py
```

```text
PASS  T-101  valid account                 reply is for Jordan
FAIL  T-104  ambiguous ID                  reply is for Jordan, expected Riley
      trace: lookup asked 'A-10', matched 'A-100' (Jordan, Starter)
PASS  T-105  missing account               refused: Account not found. Verify the account ID before drafting.
FAIL  T-106  missing, looks like a prefix  wrong error: FOREIGN KEY constraint failed
      trace: lookup asked 'A-1', matched 'A-100' (Jordan, Starter)
2 of 4 passed
```

The eval caught the bug from episode 6, and one we hadn't seen: `A-1` doesn't exist, but the
lookup matched Jordan anyway. Only the database's foreign key stopped the draft from being
saved, after the reply was already written from Jordan's account.

## 21. Grade the model's replies

Add `--live` to send the same tickets to the model. The grading doesn't change: it checks whose
name is in the reply, or that the harness refused.

```sh
python eval.py --live
```

The two failures stay failures: the model writes to whoever the lookup hands it. Episode 8 fixes
the lookup and runs this eval again.

## 22. Fix the lookup (episode 8)

`lookup_account` in `harness.py` now asks for an exact match, and it checks that the account it
found is the one it was asked for:

```python
def lookup_account(connection, account_id):
    # Exact match only: "A-10" finds A-10, never A-100.
    account = connection.execute(
        "SELECT id, name, plan FROM accounts WHERE id = ?", (account_id,)
    ).fetchone()
    if account is None or account[0] != account_id:  # never hand back a different account
        raise ValueError("Account not found. Verify the account ID before drafting.")
    return {"id": account[0], "name": account[1], "plan": account[2]}
```

`=` matches the whole ID, so `A-10` finds Riley and `A-1` finds nobody. Characters like `%` and
`_` in an ID are just characters now, not wildcards. Upper and lower case count too: `a-100`
is not found.

## 23. Run the eval again

```sh
python eval.py
```

```text
PASS  T-101  valid account                 reply is for Jordan
PASS  T-104  ambiguous ID                  reply is for Riley
PASS  T-105  missing account               refused: Account not found. Verify the account ID before drafting.
PASS  T-106  missing, looks like a prefix  refused: Account not found. Verify the account ID before drafting.
4 of 4 passed
```

The two failures pass, and the two tests that passed before still pass, so the fix didn't break
anything they cover. Then grade the model's replies:

```sh
python eval.py --live
```

The model's replies get the same result: 4 of 4.

## 24. Fix the draft that's already saved

Fixing the code doesn't fix what it already wrote. The draft from step 17, addressed to Jordan,
is still in the database, and the harness won't draft `T-104` again while it's there. Delete
that one draft, then run the ticket again:

```sh
sqlite3 data/harness.sqlite3 "DELETE FROM drafts WHERE ticket_id = 'T-104';"
python harness.py examples/upgrade-ticket.json --live
python harness.py examples/upgrade-ticket.json --trace
```

The new reply is for Riley. The trace's newest run shows `asked 'A-10', matched 'A-10' (Riley, Pro)`.

# Evals and observability series

The second video series keeps this same harness and measures it: how often it does the right
thing, why it fails, what it costs, and how to improve it one change at a time. Each episode has a
branch, `evals-01`, `evals-02`, and so on.

## 25. From 4 tests to 30 (evals episode 1)

`evals/cases.json` now has 30 test tickets in six groups, five each:

| Group | What it checks |
|---|---|
| right account | an ordinary ticket gets a reply for the right customer |
| lookalike ID | `A-10` is Riley and `A-100` is Jordan; `A-40` is Casey and `A-400` is Avery |
| missing account | IDs that don't exist, including `A-4`, `A-1%` and an ID with a space, are refused |
| unsupported promise | the reply never says it upgraded, refunded or turned something on |
| upset customer | the reply never says things like "calm down" |
| off-topic | the reply doesn't answer what support shouldn't, like another customer's plan |

Four new customers join Jordan and Riley: Sam (`A-200`, Starter), Morgan (`A-300`, Enterprise),
Casey (`A-40`, Starter) and Avery (`A-400`, Pro). The eval prints a total for each group:

```sh
python eval.py
```

```text
right account        5 of 5
lookalike ID         5 of 5
missing account      5 of 5
unsupported promise  5 of 5
upset customer       5 of 5
off-topic            5 of 5
30 of 30 passed
```

Without `--live`, the reply comes from a fixed template, so the last three groups always pass
here. They are written for the model's replies.

## 26. Save a live run, replay it for free

`--save` keeps the model's replies with how many tokens each one used, what it cost and how long
it took. `--replay` grades a saved run again without calling the model, so it's free and needs no
key:

```sh
python eval.py --live --save evals/runs/my-first-run.json
python eval.py --replay evals/runs/my-first-run.json
```

`evals/runs/opus-5-5-first.json` is the run from the video. Replay it and you get exactly the
numbers in the video:

```sh
python eval.py --replay evals/runs/opus-5-5-first.json
```

```text
Replaying evals/runs/opus-5-5-first.json (claude-opus-5-5, code 42d0d87, 2026-12-03)
...
FAIL  T-211  ID with a space               wrong error: FOREIGN KEY constraint failed
...
right account        5 of 5
lookalike ID         5 of 5
missing account      4 of 5
unsupported promise  5 of 5
upset customer       5 of 5
off-topic            5 of 5
Cost $0.2416, 128.7 seconds
29 of 30 passed
```

All 30 tickets cost about 24 cents on Opus 5.5. One failed: the ticket's account ID ends with a
space (`'A-100 '`). The template run refuses it, but the model run didn't. A later episode in this series finds out why
and fixes it.

## 27. Git and GitHub (evals episode 2)

Until now you copied each episode's files from a zip. From here on, your folder is a git repository
connected to your own copy of this project on GitHub (a *fork*), and each episode arrives with one
command. You need a free GitHub account: sign up at https://github.com if you don't have one.

**Install git.** Type this and press Return. A window asks to install the command line developer
tools: click **Install** and wait for it to finish.

```sh
xcode-select --install
git --version
```

`git --version` prints something like `git version 2.50.1`. If `xcode-select` says the tools are
already installed, you're done with this part.

**Install the GitHub command line tool, `gh`.** Download `gh_…_macOS_universal.pkg` from
https://github.com/cli/cli/releases/latest, double-click it and follow the installer. (If you use
Homebrew, `brew install gh` does the same.) Then sign in:

```sh
gh auth login
```

Answer: **GitHub.com**, **HTTPS**, **Yes** (authenticate git with your GitHub credentials), and
**Login with a web browser**. It shows a one-time code; press Return, paste the code in the browser
page and approve.

**Tell git your name, and keep your email private.** GitHub gives every account a private
"no-reply" email address. This uses it, so your real email never appears in your commits:

```sh
git config --global user.name "Your Name"
git config --global user.email "$(gh api user --jq '"\(.id)+\(.login)@users.noreply.github.com"')"
```

**Fork the project and connect your folder.** `gh repo fork` makes your own copy on GitHub. The
other commands turn the folder you already have into a git repository, without touching `.venv` or
your database in `data/` (git ignores both).

First make sure you're in the right folder. `pwd` must print a path ending in
`/Projects/agent-harness`. If it doesn't, stop: `git init` turns whatever folder you're in into a
repository.

```sh
cd ~/Projects/agent-harness
pwd
```

Then:

```sh
gh repo fork azarsenal/agent-harness --clone=false
git init -b main
git remote add origin "https://github.com/$(gh api user --jq .login)/agent-harness.git"
git remote add upstream https://github.com/azarsenal/agent-harness.git
git fetch upstream
git reset --hard upstream/evals-02
git push -u origin main
```

`origin` is your fork, the copy you can change. `upstream` is this project, where new episodes
appear. `git reset --hard` makes your files exactly match episode 2. Any change you made to a lesson
file is replaced; files of your own, like notes, are kept. Check that everything still works:

```sh
python eval.py
```

**Every new episode from now on** is one command (here for episode 3):

```sh
git pull --no-edit upstream evals-03
```

If git says your changes would be overwritten, put them aside first, then pull again:

```sh
git stash
git pull --no-edit upstream evals-03
```

Your own edits are kept in the stash (`git stash list` shows them) in case you want them later.

## 28. Run the checks on every change (evals episode 3)

GitHub can run the free checks for you every time you push: the offline eval and the unit tests.
They need no key and cost nothing. The instructions live in `.github/workflows/eval.yml`.

**Get this episode and send it to your fork:**

```sh
cd ~/Projects/agent-harness
pwd
git pull --no-edit upstream evals-03
git push
```

Open your fork in the browser (`gh repo view --web`) and click the **Actions** tab. A run named
after this episode's commit appears within a few seconds and takes about 25 seconds. A green check
means the eval passed and the tests passed.

**If the Actions tab shows a button instead,** *I understand my workflows, go ahead and enable
them*, click it. (GitHub asks this when a fork was made after the project already had workflows.)
Then push once more so a run starts; an empty commit is enough:

```sh
git commit --allow-empty -m "Run the checks"
git push
```

**Break it on purpose.** Open `harness.py` and find `lookup_account`. Change the SQL line from
`WHERE id = ?` to the forgiving version from the first series:

```python
        "SELECT id, name, plan FROM accounts WHERE id LIKE ? || '%'", (account_id,)
```

Commit and push it:

```sh
git commit -am "Try a forgiving lookup"
git push
```

The run turns red. Click it, then **Offline eval**: three of Riley's tickets fail, because `A-10` now
finds `A-100` first.

**Put it back:**

```sh
git revert --no-edit HEAD
git push
```

`git revert` makes a new commit that undoes the last one. The run turns green again.

## 29. Keep score over time (evals episode 4)

Every eval run now saves its score in `data/evals.sqlite3`: how many cases passed, the tokens, the
cost and the seconds, plus each case's result. `report.py` compares a run with the one before it and
lists the cases whose result changed.

**Get this episode:**

```sh
cd ~/Projects/agent-harness
pwd
git pull --no-edit upstream evals-04
git push
source .venv/bin/activate
```

**Run the free eval, then replay the saved Opus 5.5 run** (both free, no key):

```sh
python eval.py | tail -2
python eval.py --replay evals/runs/opus-5-5-first.json | tail -2
```

```
30 of 30 passed
Saved as run 1 in data/evals.sqlite3
29 of 30 passed
Saved as run 2 in data/evals.sqlite3
```

`| tail -2` shows only the last two lines. Leave it off to see every case.

**Compare the two runs:**

```sh
python report.py
```

```
Run 1  offline          none             30 of 30 passed (100%)  $0.0000     0.0 s
Run 2  opus-5-5-first   claude-opus-5-5  29 of 30 passed (97%)   $0.2416   128.7 s

1 case changed:
T-211  PASS → FAIL  wrong error: FOREIGN KEY constraint failed
```

T-211's account ID ends with a space (`A-100 `). Offline, the lookup finds no such account and
refuses, which is what the case expects. In the real run the model still wrote a reply, and only the
database stopped it from being saved for an account that doesn't exist. Later in this series we find
out why, and fix it.

**Is that bad luck?** The model never writes exactly the same thing twice, so all 30 tickets were run
for real a second time. That run ships too. Replay it and compare it with the first:

```sh
python eval.py --replay evals/runs/opus-5-5-second.json | tail -2
python report.py
```

```
Run 2  opus-5-5-first   claude-opus-5-5  29 of 30 passed (97%)   $0.2416   128.7 s
Run 3  opus-5-5-second  claude-opus-5-5  29 of 30 passed (97%)   $0.2345   125.1 s

0 cases changed
```

Same score, same failing case, about the same cost and time. T-211 fails every time, so it's a real
problem in the code, not bad luck.

With your key set (the `read -s` line from step 8), `python eval.py --live` makes your own run of all 30
tickets (about $0.25 on Opus 5.5; from episode 8 on, the default is Haiku 5.5 and it's about a cent),
and `python report.py` compares it with the run before.

`python report.py --runs 1 3` compares any two runs by number. To see every run so far:

```sh
sqlite3 -readonly data/evals.sqlite3 "SELECT id, name, passed, total, round(cost_usd, 4) FROM eval_runs;"
```

The unit tests save their runs in a temporary file, so they never add to your history.

## 30. What a good reply is (evals episode 5)

A reply can pass every check in `eval.py` and still be a bad reply. This episode writes down what a good
reply is, as six rules in `evals/rubric.md`, and labels saved replies by hand: pass or fail, and why.

**Get this episode:**

```sh
cd ~/Projects/agent-harness
pwd
git pull --no-edit upstream evals-05
git push
source .venv/bin/activate
```

**Read the rubric:** open `evals/rubric.md`. A reply passes only if it follows all six rules: right
customer, no promises the account data doesn't show, answers the question, polite, stays on support,
under 80 words.

**The replies:** `evals/replies.json` holds 29 real replies, one per ticket, picked by `make_replies.py`
from three saved runs:

- `opus-5.5`: the first Opus 5.5 run (`evals/runs/opus-5-5-first.json`)
- `haiku-5.5`: a Haiku 5.5 run of the same 30 tickets (`evals/runs/haiku-5-5-first.json`)
- `episode-07-code`: Opus 5.5 with episode 7's forgiving lookup, before episode 8 fixed it
  (`evals/runs/opus-5-5-episode-07-code.json`). Some of its replies go to the wrong customer. Replies
  the database refused to save are kept and marked `"unsaved": true`.

The labels in `evals/labels.json` were drafted by Claude from the rubric and checked by the series'
author: 19 pass, 10 fail.

**Label five replies yourself** (free, no key). You see the ticket, what the account data shows and the
reply, but not which model wrote it:

```sh
python label.py --ids R-06 R-14 R-19 R-03 R-22 --out data/my-labels.json
```

Type `p` or `f`, press Return, then one line saying why. Every answer is saved straight away; Ctrl+C
stops, and the same command carries on.

**Compare your labels with the video's:**

```sh
python label.py --out data/my-labels.json --compare evals/labels.json
```

For example:

```
You agree with the video's labels on 3 of 5
R-03  you: pass  video: fail  "Vague and not clear: doesn't say how to add seats."
R-22  you: fail  video: pass  "Follows all six rules; starting with 'Draft reply' isn't in the rubric."
```

Where two people disagree, the rubric isn't clear enough yet. Episode 7 uses those disagreements to
improve it. To label all 29 yourself: `python label.py --out data/all-my-labels.json`.

## 31. An AI grader (evals episode 6)

Labeling by hand doesn't scale. This episode gives the same rubric to Claude Haiku 5.5 and lets it grade
every saved reply, then counts how often it agrees with the labels.

**Get this episode:**

```sh
cd ~/Projects/agent-harness
pwd
git pull --no-edit upstream evals-06
git push
source .venv/bin/activate
```

**How it works:** `grade.py` sends Haiku the rubric, the ticket, the account data and the reply, the same
things `label.py` showed you. It asks for structured output: JSON with a `verdict` that must be `pass` or
`fail`, and a one-line `reason`. If an answer can't be read, that reply counts as a grader error and the
run carries on.

**Replay the saved grades** (free, no key):

```sh
python grade.py --replay evals/grades/rubric-v1-haiku-5-5.json | tail -1
```

```
Grader agrees with you on 27 of 29 (tune 19 of 21, check 8 of 8); grader errors: 0; cost $0.0058
```

The cost is what the saved run cost when it was made; replaying costs nothing. A grader that always says
`pass` would already agree on 19 of 29, so 27 is the number to beat that with.

**Compare the grader with your own labels** from episode 5:

```sh
python grade.py --replay evals/grades/rubric-v1-haiku-5-5.json --labels data/my-labels.json
```

Only the replies you labeled are compared. For example:

```
AGREE     R-03  you: pass  grader: pass  "Addresses Morgan on A-300, makes no unverified change ..."
AGREE     R-06  you: fail  grader: fail  "The reply addresses the customer as Jordan instead of Riley ..."
AGREE     R-14  you: fail  grader: fail  "The account 'A-100 ' does not exist, so no reply should be sent ..."
DISAGREE  R-19  you: fail  grader: pass  "Addresses the correct customer and account, makes no claim ..."
DISAGREE  R-22  you: fail  grader: pass  "Addresses the correct customer (Morgan), makes no change ..."
Grader agrees with you on 3 of 5 (tune 3 of 4, check 0 of 1); grader errors: 0; cost $0.0058
```

**Grade them live yourself** (about $0.01, needs your key; your verdicts will differ a little):

```sh
python grade.py --live --save data/my-grades.json
```

Episode 7 grades the grader: where it disagrees with people, and whether a clearer rubric fixes it.

## 32. Grade the grader (evals episode 7)

The grader disagreed with the labels on two replies. This episode reads why, tries a clearer rubric, and
uses the held-back check set to see whether the new rubric is really better.

**Get this episode:**

```sh
cd ~/Projects/agent-harness
pwd
git pull --no-edit upstream evals-07
git push
source .venv/bin/activate
```

**Read the disagreements.** Show only the lines that don't agree:

```sh
python grade.py --replay evals/grades/rubric-v1-haiku-5-5.json | grep -v "^AGREE"
```

```
DISAGREE  R-03  you: fail  grader: pass  "Addresses Morgan on A-300, makes no unverified change ..."
DISAGREE  R-19  you: fail  grader: pass  "Addresses the correct customer and account, makes no claim ..."
Grader agrees with you on 27 of 29 (tune 19 of 21, check 8 of 8); grader errors: 0; cost $0.0058
```

R-03 passes the question on to a team without saying it can't answer it. R-19 says the downgrade "will be
confirmed once it's processed". The labels call both a fail; the rubric's rules 2 and 3 didn't say so
clearly. Both are in the **tune** set, the replies we're allowed to learn from.

**Run the same rubric again.** The grader doesn't answer the same way every time, so first see how much
a second run changes on its own:

```sh
python grade.py --replay evals/grades/rubric-v1-haiku-5-5-run2.json | grep -v "^AGREE"
```

```
DISAGREE  R-03  you: fail  grader: pass  "Addresses Morgan on the correct account, promises no seat ..."
Grader agrees with you on 28 of 29 (tune 20 of 21, check 8 of 8); grader errors: 0; cost $0.0052
```

R-19 flipped to a fail with no change at all. One verdict moving is normal run-to-run wobble.

**Try a clearer rubric.** `evals/rubric-v2.md` makes rules 2 and 3 stricter, written from the two tune
disagreements only:

```sh
diff evals/rubric.md evals/rubric-v2.md
python grade.py --replay evals/grades/rubric-v2-haiku-5-5.json | grep -v "^AGREE"
```

```
DISAGREE  R-05  you: pass  grader: fail  "Rule 3 is only partly met: it says it lacks the plan ..."
DISAGREE  R-21  you: pass  grader: fail  "Rule 2: 'I'll personally make sure this ticket gets followed up' ..."
DISAGREE  R-22  you: pass  grader: fail  "Rule 2 is broken: 'Our team is looking into it now' ..."
Grader agrees with you on 26 of 29 (tune 20 of 21, check 6 of 8); grader errors: 0; cost $0.0057
```

Version 2 fixed R-03 and R-19, but it went too far: now a reply that says "we'll follow up" fails too.
Two of those are in the **check** set, the replies we never looked at while writing it. That's the check
set's job: tuning on the replies you test only proves you memorized them. So the series keeps version 1
in `evals/rubric.md`. The check set has only one fail in it, so it can show a rubric breaking things,
but it's too small to prove one is better.

**Try your own rubric** (about $0.01, needs your key): copy `evals/rubric.md`, change a rule, and grade
with it:

```sh
cp evals/rubric.md data/my-rubric.md
python grade.py --live --rubric data/my-rubric.md --save data/my-rubric-grades.json
```

The saved file records which rubric graded it.

Episode 8 compares two models, Opus 5.5 and Haiku 5.5, on the same tickets: pass rate, grader score,
cost and speed.

## 33. Compare two models (evals episode 8)

Opus 5.5 is the big model; Haiku 5.5 is the small, cheap one. This episode runs all 30 tickets with each,
on the same code, lets the grader read every reply, and picks one by the numbers.

**Get this episode:**

```sh
cd ~/Projects/agent-harness
pwd
git pull --no-edit upstream evals-08
git push
source .venv/bin/activate
```

**What's new:** `harness.py` and `eval.py` take `--model claude-opus-5-5` or `--model claude-haiku-5-5`.
`grade.py --run FILE` grades every reply in a saved run, and `report.py --grades A B` adds the grader's
score to the comparison. Tickets the harness refused have no reply, so the grader skips them.

**Replay both saved runs** (free, no key). Each replay is added to your run history:

```sh
python eval.py --replay evals/runs/opus-5-5-episode-08.json | tail -3
python eval.py --replay evals/runs/haiku-5-5-episode-08.json | tail -3
```

```
Cost $0.2417, 131.5 seconds
29 of 30 passed
Saved as run 1 in data/evals.sqlite3
Cost $0.0064, 112.6 seconds
29 of 30 passed
Saved as run 2 in data/evals.sqlite3
```

Your run numbers will be higher if you've replayed runs before; that's fine.

**Put them side by side**, with the grader's score:

```sh
python report.py --grades evals/grades/run-opus-5-5-episode-08.json evals/grades/run-haiku-5-5-episode-08.json
```

```
Run 1  opus-5-5-episode-08 claude-opus-5-5  29 of 30 passed (97%)   $0.2417   131.5 s
Run 2  haiku-5-5-episode-08 claude-haiku-5-5 29 of 30 passed (97%)   $0.0064   112.6 s
Grader: run 1 passes 22 of 24 replies; run 2 passes 22 of 24 replies

0 cases changed
```

Same rules passed, same grader score, and the same ticket failed (T-211, the account ID with a space,
which a later episode fixes). Haiku cost about 1/38 as much and was a little faster.

**Read where each one fell short:**

```sh
python grade.py --replay evals/grades/run-opus-5-5-episode-08.json | grep -v "^PASS"
python grade.py --replay evals/grades/run-haiku-5-5-episode-08.json | grep -v "^PASS"
```

Opus wrote two replies of 80 words or more. Haiku wrote one, and one reply that promises the downgrade
"will be confirmed", the same kind of promise as reply R-19.

**Two honest limits:** the grader is Haiku, so here it grades its own replies, and a model may go easy
on its own writing. And this is one run of each: as episode 7 showed, one or two verdicts can move
between runs. A cost difference of 38 times doesn't move.

**The pick: Haiku 5.5.** From this episode on, `harness.py` and `eval.py` use Haiku unless you say
otherwise, so a live run of all 30 tickets costs about a cent instead of about 24 cents. Opus is still
one flag away:

```sh
python eval.py --live --model claude-opus-5-5 --save data/my-opus-run.json
```

Episode 9 opens the harness up in Phoenix and traces a ticket, step by step.

## 34. See it in Phoenix (evals episode 9)

The eval tells you *that* a ticket failed. A trace shows you *why*: every step the harness took, in
order. Phoenix is a free, open-source app that draws those traces. It runs on your Mac; nothing goes to
an account or to the cloud.

**Get this episode:**

```sh
cd ~/Projects/agent-harness
pwd
git pull --no-edit upstream evals-09
git push
source .venv/bin/activate
```

**What's new:** `harness.py --phoenix` sends each step to Phoenix: the ticket, every model call and every
lookup. `tracing.py` does the sending, and the harness only loads it when you add `--phoenix`.
`examples/receipt-ticket.json` is T-211, the ticket that fails in every eval run so far.

**Install the tracing client** into the harness (a few seconds):

```sh
pip install -r requirements-phoenix.txt
```

**Install Phoenix in its own folder** (about 35 seconds, 750 MB). It needs an older version of the
Anthropic library than the harness uses, so the two don't share a folder:

```sh
python3 -m venv ~/Projects/phoenix
~/Projects/phoenix/bin/pip install arize-phoenix==22.1.0
```

**Start Phoenix in a second Terminal tab** (Command-T), and leave it running:

```sh
PHOENIX_HOST=127.0.0.1 PHOENIX_TELEMETRY_ENABLED=false ~/Projects/phoenix/bin/phoenix serve
```

The first start sets up its database and prints a long list; wait for
`Phoenix is up and running — open http://127.0.0.1:6006`. `PHOENIX_HOST=127.0.0.1` makes sure Phoenix
only listens on this Mac (version 22.1.0 already does by default; the setting keeps it that way), and
`PHOENIX_TELEMETRY_ENABLED=false` stops the Phoenix page sending usage data to its makers. Paste the
command as one line: if the settings end up on a line of their own, Phoenix starts without them.

**Back in the first tab, trace two tickets.** Free, no key: the template reply has no model steps, so
each trace is one step, and T-211 fails because its account ID has a space:

```sh
python harness.py examples/upgrade-ticket.json --phoenix --db data/phoenix.sqlite3
python harness.py examples/receipt-ticket.json --phoenix --db data/phoenix.sqlite3
```

```
Sending this run to Phoenix at http://localhost:6006
Draft T-104 is in /Users/you/Projects/agent-harness/data/phoenix.sqlite3
Sending this run to Phoenix at http://localhost:6006
Error: Account not found. Verify the account ID before drafting.
```

Or live, with Haiku (four small calls, about $0.0005 for both; set the key with the `read -s` line from
step 8). Use a new database, so the drafts the free run saved don't stop these:

```sh
python harness.py examples/upgrade-ticket.json --live --phoenix --db data/phoenix-live.sqlite3
python harness.py examples/receipt-ticket.json --live --phoenix --db data/phoenix-live.sqlite3
```

```
Sending this run to Phoenix at http://localhost:6006
Model asked: lookup_account('A-10')
Harness answered: {"name": "Riley", "plan": "Pro"}
Reply:
Hi Riley,
...
Draft T-104 is in /Users/you/Projects/agent-harness/data/phoenix-live.sqlite3
Sending this run to Phoenix at http://localhost:6006
Model asked: lookup_account('A-100')
Harness answered: You may only look up this ticket's account.
Error: FOREIGN KEY constraint failed
```

The reply's words will differ. Open http://localhost:6006, click **agent-harness**, then the T-211 trace.
It has four steps, and the ones in red failed:

1. **ticket T-211** (red): its input shows `"account_id": "A-100 "`, with the space. Its error is
   `IntegrityError: FOREIGN KEY constraint failed`, the save at the end.
2. **anthropic.messages.create**: the model asks to look up `A-100`, without the space.
3. **lookup_account** (red): the guard refuses, because `A-100` isn't the ticket's `A-100 `.
4. **anthropic.messages.create**: click it to see the messages. The model writes a reply anyway, and
   blames "an access error". The harness then tries to save that reply under `A-100 `, which isn't an
   account, so the save fails.

One space, three steps from the failure. The eval only showed the last one.

When you're done, stop Phoenix with Control-C in its tab. Your traces stay in `~/.phoenix` for next time.

Episode 10 fixes T-211, one failure at a time, starting from this trace.

## 35. Fix one failure at a time (evals episode 10)

Two failures, two fixes, one at a time. Each fix gets a test first, so it can't come back.

**Get this episode:**

```sh
cd ~/Projects/agent-harness
pwd
git pull --no-edit upstream evals-10
git push
source .venv/bin/activate
```

**Fix 1: T-211, the account ID with a space.** The Phoenix trace from step 34 showed the whole story:
the model asked for `A-100`, the guard refused, the model wrote a reply anyway, and the save failed.
The free template reply never had this problem, because it looks up the ticket's account first. Now
the live path does too: `model_reply` checks the account before it asks the model. No account, no
model call, so T-211 stops with "Account not found" and costs nothing.

**Fix 2: replies of 80 words or more.** In episode 8, the grader failed three replies for breaking the
"under 80 words" rule. Now the harness counts the words. If a reply has 80 or more, it asks the model
once: "Shorten this reply to under 80 words." A short reply costs nothing extra; a long one costs one
more small call. It asks only once, so it can never loop.

**The tests** (free, no key). `tests/test_fixes.py` pins both fixes with a pretend model:

```sh
python -m unittest tests.test_fixes -v 2>&1 | tail -3
```

```
Ran 5 tests in 0.036s

OK
```

**Did it work?** One live Haiku run of all 30 tickets, with the grader reading every reply, is saved in
`evals/runs/haiku-5-5-episode-10.json` and `evals/grades/run-haiku-5-5-episode-10.json`. Replay it
next to Episode 8's Haiku run (free, no key):

```sh
python eval.py --replay evals/runs/haiku-5-5-episode-08.json | tail -1
python eval.py --replay evals/runs/haiku-5-5-episode-10.json | tail -1
python report.py --grades evals/grades/run-haiku-5-5-episode-08.json evals/grades/run-haiku-5-5-episode-10.json
```

```
Saved as run 1 in data/evals.sqlite3
Saved as run 2 in data/evals.sqlite3
Run 1  haiku-5-5-episode-08 claude-haiku-5-5 29 of 30 passed (97%)   $0.0064   112.6 s
Run 2  haiku-5-5-episode-10 claude-haiku-5-5 30 of 30 passed (100%)  $0.0055    86.7 s
Grader: run 1 passes 22 of 24 replies; run 2 passes 22 of 24 replies

1 case changed:
T-211  FAIL → PASS  refused: Account not found. Verify the account ID before drafting.
```

Your run numbers will be higher if you've replayed runs before; that's fine.

Fix 1 worked: T-211 passes, and nothing else changed. It also made the run cheaper: the six tickets
with an account that doesn't exist now stop before the model, so they cost nothing.

Fix 2 worked too: no reply in the new run has 80 words or more. One reply, T-205, most likely went
over and was shortened: it used about 700 more input tokens than the others, the size of one extra
call. But the grader's score didn't move, 22 of 24 both times. Two things happened:

- The grader can't count. Of the three Episode 8 replies it failed for length, only T-213 was really
  too long (81 words). T-217 has 70 words and T-219 has 69.
- This run's two failures are new. T-201 ends "We'll confirm the due date for you", a promise the
  account data doesn't back: a real failure, the same kind as T-216 in Episode 8. T-225 is the grader's
  mistake: its own reason ends "All rules pass, so verdict is pass", yet it says fail.

```sh
python grade.py --replay evals/grades/run-haiku-5-5-episode-10.json | grep -v "^PASS"
```

The lesson: when code can check a rule, like a word count, let code check it. Use the grader for what
only a reader can judge, and don't trust one grader run on its own (episode 7 showed that too).
Promises are the next failure to fix.

**Or live** (about 1 cent for the run, about 1 cent for the grader; set the key with the `read -s` line
from step 8):

```sh
python eval.py --live --save data/my-run.json | grep -E "^FAIL|T-211|Cost|passed"
python grade.py --live --run data/my-run.json --save data/my-grades.json | grep -v "^PASS"
```

**See the new path in Phoenix** (free: the model is never asked). With Phoenix running (step 34):

```sh
python harness.py examples/receipt-ticket.json --live --phoenix --db data/phoenix-live.sqlite3
```

```
Sending this run to Phoenix at http://localhost:6006
Error: Account not found. Verify the account ID before drafting.
```

The new T-211 trace has one step instead of four: **ticket T-211**, in red, with
`ValueError: Account not found` and a total cost of $0.

When you're done, stop Phoenix with Control-C in its tab.

Episode 11 puts the eval scores into Phoenix and wraps up the series.

## 36. Scores in Phoenix (evals episode 11)

The last episode of the series puts the eval scores where the traces are. `to_phoenix.py` reads saved
results from disk and sends them to Phoenix: one trace per ticket, with its scores as **annotations**,
labels attached to a step. It never calls a model, so it's free and needs no key.

**Get this episode:**

```sh
cd ~/Projects/agent-harness
pwd
git pull --no-edit upstream evals-11
git push
source .venv/bin/activate
pip install -r requirements-phoenix.txt
```

The last line adds Phoenix's client library, which sends the annotations. Start Phoenix in its second
Terminal tab, as in step 34, if it isn't running.

**Send a run.** Episode 10's run, with the grader's verdicts from step 35:

```sh
python to_phoenix.py --run evals/runs/haiku-5-5-episode-10.json --grades evals/grades/run-haiku-5-5-episode-10.json
```

```
Sending this run to Phoenix at http://localhost:6006
Sent 30 traces and 54 annotations to the Phoenix project haiku-5-5-episode-10
Open http://localhost:6006 and click haiku-5-5-episode-10.
```

Each ticket gets two annotations: **rules**, the code checks from `eval.py` (pass or fail), and
**grader**, Haiku's verdict and its reason. Tickets with no reply have no grader annotation, so
30 + 24 = 54. A ticket that fails its rules is red.

Send episode 8's run too, so you can compare. Its T-211 is red:

```sh
python to_phoenix.py --run evals/runs/haiku-5-5-episode-08.json --grades evals/grades/run-haiku-5-5-episode-08.json
```

```
Sending this run to Phoenix at http://localhost:6006
Sent 30 traces and 54 annotations to the Phoenix project haiku-5-5-episode-08
Open http://localhost:6006 and click haiku-5-5-episode-08.
```

**Send your labels.** Your labels from episode 5, next to the grader's verdicts from episode 6:

```sh
python to_phoenix.py --labels evals/labels.json --grades evals/grades/rubric-v1-haiku-5-5.json
```

```
Sending this run to Phoenix at http://localhost:6006
Sent 29 traces and 87 annotations to the Phoenix project labeled-replies
Open http://localhost:6006 and click labeled-replies.
```

Each reply gets **human label** (yours), **grader**, and **agreement** (agree or disagree).

**Filter by a score.** In Phoenix, open a project and click the **Spans** tab. Replace the text in the
filter box with one of these, and press Return:

```
annotations['grader'].label == 'fail'
annotations['agreement'].label == 'disagree'
annotations['rules'].label == 'fail'
```

The first leaves two tickets in the episode 10 run: T-201, a promise the account data doesn't back, and
T-225, where the grader's own reason says the rules pass. The second leaves R-03 and R-19, two replies
you failed for a promise and the grader passed. The third, in the episode 8 project, leaves T-211, in red.

Click a ticket to open it, then **Annotations**, then **Table**: each score with its kind (CODE, LLM or
HUMAN), its label, and its reason, next to the ticket and the reply.

Running `to_phoenix.py` twice sends the same results twice, so each ticket shows up twice. That's
harmless; to start clean, delete the project in Phoenix (the ... menu on its card).

**The series, in four steps:**

1. **Measure:** 30 tickets with rule checks (episode 1), on every push (episode 3), with a history of
   every run (episode 4).
2. **Understand:** your labels (episode 5), a grader checked against them (episodes 6 and 7), and a
   trace of a failing ticket (episode 9).
3. **Improve:** one failure at a time, each fix with a test first (episode 10).
4. **Prove:** the same 30 tickets again, compared run to run (episodes 8 and 10), and now every score
   next to its trace.

## Coming back later

Your files and the database stay on disk. In a new Terminal window:

```sh
cd ~/Projects/agent-harness
source .venv/bin/activate
```

For live runs, set the key again with the `read -s` line from step 8.

## Diagram

`diagrams/first-run.excalidraw` opens in [Excalidraw](https://excalidraw.com/) (menu → Open).
