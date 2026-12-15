# data-librarian

> **Deprecated.** This repository is no longer maintained and will receive no further changes.
> For IGI, receiving and checking sequencing data, running QC and posting Slack notices are now done by
> [igi-automaton](https://github.com/igi-unc/igi-automaton), and the data is catalogued in
> [igi-lims](https://github.com/igi-unc/igi-lims). The code below is kept for reference.

One code base for several Slack "librarian" apps that monitor and accession sequencing
data, for example **IGI Data Librarian** (`/igi-status`, ...) and **PIRL Data Librarian**
(`/pirl-status`, ...). Each Slack app is an *instance* with its own TOML file in `instances/`.
The default instance for this repository is IGI Data Librarian (`instances/igi.toml`).

## Instances

| Setting | Example (`instances/igi.toml`) | Effect |
|---|---|---|
| `name` | `IGI Data Librarian` | Slack app name, help/home headers, assistant name |
| `label` | `IGI` | Short name in messages ("IGI registry status") |
| `command_prefix` | `igi` | `/igi-status`, `/igi-sequencing-accession`, `/igi-reference-accession`, `/igi-help` |
| `id_prefix` | `igi` | Dataset IDs `igi_<fields>`, reference IDs `igi_ref_<fields>` |
| `[registry] dir` | `/path/to/igi/registry` | Registry root (override with `DATA_LIBRARIAN_REGISTRY_DIR`) |
| `[registry] sequencing_tsv`, `references_tsv`, `database` | `sequencing.tsv`, ... | Registry file names (default `sequencing.tsv`, `references.tsv`, `registry.sqlite3`) |
| `[commands]` | `status = "/igi-whatsnew"` | Optional per-command overrides |

Run an instance by setting `DATA_LIBRARIAN_INSTANCE` (usually in `.env`):

```sh
DATA_LIBRARIAN_INSTANCE=instances/igi.toml python3 app.py
```

Each instance is a **separate Slack app** with its own tokens. Slack reads slash commands
from the app manifest, so regenerate it after changing names or commands:

```sh
python -m instance.manifest instances/igi.toml  -o manifest.json        # default (IGI) app for this checkout
python -m instance.manifest instances/pirl.toml -o manifests/pirl.json # another instance: paste into its app at api.slack.com
```

To run two instances from one checkout, give each its own secrets file and select it with
`DATA_LIBRARIAN_ENV_FILE=.env.pirl python3 app.py`.


## Chat assistant (Claude)

Slash commands never use an AI model. DMs and @mentions are answered by a Claude-backed
assistant **only when an Anthropic credential is configured**:

- **Basic mode** (default, no key): the bot replies to chat with its list of slash commands.
- **Claude mode**: set `ANTHROPIC_API_KEY` in the instance's `.env` (an organization API key
  from the Claude Console) and restart the bot.

Per-instance settings live in an optional `[assistant]` table in `instances/<name>.toml`:
`model` (default `claude-opus-5-5`), `effort` (`low` ... `max`, default `medium`), and
`fallbacks` (default `true`: a request declined by Claude's safety classifiers is retried
server-side on Anthropic's recommended fallback model). Chat messages are sent to Anthropic
only in Claude mode.

## Privacy, LIMS and RAFT (optional per instance)

These features are off unless the instance file turns them on; `instances/igi.toml` uses all three.

- **`[privacy] protect_phi = true`**: sample IDs and dataset IDs are shown only to the user
  who asked (in forms or a direct message from the bot). Channels get file names, counts and
  channel-safe labels: LIMS number, participant ID, RAFT project ID. File names carry no PHI.
- **`[permissions] approvers`**: Slack user IDs allowed to write to the LIMS and launch RAFT runs.
- **`[lims]`**: catalog accessioned data into a LIMS. There is **no LIMS search from Slack**.
  When a user enters a sample ID or LIMS number in the accession form, the bot checks that one
  tube, fills blank fields from the LIMS's non-PHI fields, and stores the LIMS number. On
  approval, an approver can record the dataset on the tube. Tokens come from `.env`
  (`IGI_LIMS_READ_TOKEN`, `IGI_LIMS_WRITE_TOKEN` for IGI). Only an allowlist of non-PHI fields
  is kept from LIMS responses (`lims/client.py`).
- **`[raft]`**: `/igi-run` (approvers only) sets up a RAFT workflow on a registered dataset.
  The bot uses its own RAFT workspace (`raft setup -d` run once in that directory), symlinks
  the dataset's FASTQs/BAMs into `inputs/<fastqs|bams>/<project>/` (nothing is copied or
  moved), writes a manifest, runs `raft check-manifest` and `raft run --setup-only`, then DMs
  you a **Launch** button. Launch submits `raft run` with `sbatch`; the bot checks the job every
  `poll_seconds` and reports when it finishes. Workflows are listed as `[[raft.workflows]]`;
  each needs a RAFT `version` and `enabled = true`. Logs: `<workspace>/bot-logs/`.
- **Automatic runs (`auto_run = true` on a workflow)**: every newly accessioned, compatible
  dataset joins one RAFT project per patient, `<prefix>-<workflow>-<participant>` (e.g.
  `igi-qc-p101`). The first new sample starts a timer (`auto_delay_minutes`, default 15);
  samples accessioned before it ends join the same run, and the timer is not extended. When
  it ends, the bot rewrites the project's manifest with all of the patient's samples, runs
  `raft check-manifest`, and submits one `sbatch` job: `raft run --setup-only` the first
  time, then `raft update-mounts` and `raft run`. RAFT resumes by default, so samples that
  already finished come from the Nextflow cache and only new ones are processed. Samples
  accessioned while a run is going get their own timer and go in the next run. Automatic runs
  need no Launch click; turning `auto_run` on is the approval. The channel gets a message when
  a sample is queued, when the run starts, and when it ends; requesters also get a DM when it ends.

---

# Starter Agent for Slack (Bolt for Python and OpenAI Agents SDK)

A minimal starter template for building AI-powered Slack agents with [Bolt for Python](https://docs.slack.dev/tools/bolt-python/) and [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/) using models from [OpenAI](https://openai.com). Works with the [Slack MCP Server](https://github.com/slackapi/slack-mcp-server) to search messages, read channels, send messages, and manage canvases — all from within your agent.

## App Overview

The starter agent interacts with users through four entry points:

* **App Home** — Displays a welcome message with instructions on how to interact.
* **Direct Messages** — Users message the agent directly. It responds in-thread, maintaining context across follow-ups.
* **Channel @mentions** — Mention the agent in any channel to get a response without leaving the conversation.
* **Assistant Panel** — Users click _Add Agent_ in Slack, select the agent, and pick from suggested prompts or type a message.

The template also includes one example tool (emoji reactions). Add your own tools to customize it for your use case.

### Slack MCP Server

When connected to the [Slack MCP Server](https://github.com/slackapi/slack-mcp-server), the agent can search messages and files, read channel history and threads, send and schedule messages, and create and update canvases. When deployed with OAuth (HTTP mode), the agent automatically connects to the Slack MCP Server using the user's token.

## Setup

Before getting started, make sure you have a development workspace where you have permissions to install apps.

### Developer Program

Join the [Slack Developer Program](https://api.slack.com/developer-program) for exclusive access to sandbox environments for building and testing your apps, tooling, and resources created to help you build and grow.

### Create the Slack app

<details><summary><strong>Using Slack CLI</strong></summary>

Install the latest version of the Slack CLI for your operating system:

- [Slack CLI for macOS & Linux](https://docs.slack.dev/tools/slack-cli/guides/installing-the-slack-cli-for-mac-and-linux/)
- [Slack CLI for Windows](https://docs.slack.dev/tools/slack-cli/guides/installing-the-slack-cli-for-windows/)

You'll also need to log in if this is your first time using the Slack CLI.

```sh
slack login
```

#### Initializing the project

```sh
slack create my-starter-agent --template slack-samples/bolt-python-starter-agent --subdir openai-agents-sdk
cd my-starter-agent
```

</details>

<details><summary><strong>Using App Settings</strong></summary>

#### Create Your Slack App

1. Open [https://api.slack.com/apps/new](https://api.slack.com/apps/new) and choose "From an app manifest"
2. Choose the workspace you want to install the application to
3. Copy the contents of [manifest.json](./manifest.json) into the text box that says `*Paste your manifest code here*` (within the JSON tab) and click _Next_
4. Review the configuration and click _Create_
5. Click _Install to Workspace_ and _Allow_ on the screen that follows. You'll then be redirected to the App Configuration dashboard.

#### Environment Variables

Before you can run the app, you'll need to store some environment variables.

1. Rename `.env.sample` to `.env`.
2. Open your apps setting page from [this list](https://api.slack.com/apps), click _OAuth & Permissions_ in the left hand menu, then copy the _Bot User OAuth Token_ into your `.env` file under `SLACK_BOT_TOKEN`.

```sh
SLACK_BOT_TOKEN=YOUR_SLACK_BOT_TOKEN
```

3. Click _Basic Information_ from the left hand menu and follow the steps in the _App-Level Tokens_ section to create an app-level token with the `connections:write` scope. Copy that token into your `.env` as `SLACK_APP_TOKEN`.

```sh
SLACK_APP_TOKEN=YOUR_SLACK_APP_TOKEN
```

#### Initializing the project

```sh
git clone https://github.com/slack-samples/bolt-python-starter-agent.git my-starter-agent
cd my-starter-agent
```

</details>

### Setup your python virtual environment

```sh
python3 -m venv .venv
source .venv/bin/activate  # for Windows OS, .\.venv\Scripts\Activate instead should work
```

#### Install dependencies

```sh
pip install -r requirements.txt
```

## Providers

### OpenAI Setup

This app uses OpenAI's `gpt-4.1-mini` model through the OpenAI Agents SDK.

1. Create an API key from your [OpenAI dashboard](https://platform.openai.com/api-keys).
1. Rename `.env.sample` to `.env`.
3. Save the OpenAI API key to `.env`:

```sh
OPENAI_API_KEY=YOUR_OPENAI_API_KEY
```

## Development

### Starting the app

<details><summary><strong>Using the Slack CLI</strong></summary>

#### Slack CLI

```sh
slack run
```
</details>

<details><summary><strong>Using the Terminal</strong></summary>

#### Terminal

```sh
python3 app.py
```

</details>

<details><summary><strong>Using OAuth HTTP Server (with ngrok)</strong></summary>

#### OAuth HTTP Server

This mode uses an HTTP server instead of Socket Mode, which is required for OAuth-based distribution.

1. Install [ngrok](https://ngrok.com/download) and start a tunnel:

```sh
ngrok http 3000
```

2. Copy the `https://*.ngrok-free.app` URL from the ngrok output.

<details><summary><strong>Using Slack CLI</strong></summary>

#### Slack CLI

3. Update `manifest.json` for HTTP mode:
   - Set `socket_mode_enabled` to `false`
   - Replace `ngrok-free.app` with your ngrok domain (e.g. `YOUR_NGROK_SUBDOMAIN.ngrok-free.app`)

4. Create a new local dev app:

```sh
slack install -E local
```

5. _(Slack CLI < v4.1.0 only)_ Enable MCP for your app:
   - Run `slack app settings` to open your app's settings
   - Navigate to **Agents & AI Apps** in the left-side navigation
   - Toggle **Model Context Protocol** on

6. Update your `.env` OAuth environment variables:
   - Run `slack app settings` to open App Settings
   - Copy **Client ID**, **Client Secret**, and **Signing Secret**
   - Update `SLACK_REDIRECT_URI` in `.env` with your ngrok domain

```sh
SLACK_CLIENT_ID=YOUR_CLIENT_ID
SLACK_CLIENT_SECRET=YOUR_CLIENT_SECRET
SLACK_SIGNING_SECRET=YOUR_SIGNING_SECRET
SLACK_REDIRECT_URI=https://YOUR_NGROK_SUBDOMAIN.ngrok-free.app/slack/oauth_redirect
```

7. Start the app:

```sh
slack run app_oauth.py
```

8. Click the install URL printed in the terminal to install the app to your workspace via OAuth.

</details>

<details><summary><strong>Using the Terminal</strong></summary>

#### Terminal

3. Create your Slack app at [api.slack.com/apps/new](https://api.slack.com/apps/new) using [`manifest.json`](./manifest.json). Before pasting the manifest, set `socket_mode_enabled` to `false` and replace `ngrok-free.app` with your ngrok domain.

4. Install the app to your workspace and copy the following values into your `.env`:
   - **Signing Secret** — from _Basic Information_
   - **Bot User OAuth Token** — from _OAuth & Permissions_
   - **Client ID** and **Client Secret** — from _Basic Information_

```sh
SLACK_BOT_TOKEN=xoxb-YOUR_BOT_TOKEN
SLACK_CLIENT_ID=YOUR_CLIENT_ID
SLACK_CLIENT_SECRET=YOUR_CLIENT_SECRET
SLACK_SIGNING_SECRET=YOUR_SIGNING_SECRET
SLACK_REDIRECT_URI=https://YOUR_NGROK_SUBDOMAIN.ngrok-free.app/slack/oauth_redirect
```

Replace `your-subdomain` in `SLACK_REDIRECT_URI` with your ngrok subdomain.

5. Start the app:

```sh
python3 app_oauth.py
```

6. Click the install URL printed in the terminal to install the app to your workspace via OAuth.

</details>

> **Note:** Each time ngrok restarts, it generates a new URL. You'll need to update the ngrok domain in `manifest.json`, `SLACK_REDIRECT_URI` in your `.env`, and re-install the app.

</details>

### Using the App

Once the agent is running, there are several ways to interact:

**App Home** — Open the agent in Slack and click the _Home_ tab. You'll see a welcome message with instructions on how to interact.

**Direct Messages** — Open a DM with the agent. You'll see suggested prompts like _Write a Message_, _Summarize_, and _Brainstorm_ — pick one or type your own message. The agent replies in a thread. Send follow-up messages in the same thread and the agent will maintain the full conversation context.

**Channel @mentions** — Invite the agent to a channel by typing `/invite @agent-name` in the message box, then @mention it followed by your message. The agent responds in a thread so the channel stays clean.

**Assistant Panel** — Click _Add Agent_ in the top-right corner of Slack, select the agent from the list, then pick a suggested prompt or type a message.

### Linting

```sh
# Run ruff check from root directory for linting
ruff check

# Run ruff format from root directory for code formatting
ruff format
```

## Project Structure

### `manifest.json`

`manifest.json` is a configuration for Slack apps. With a manifest, you can create an app with a pre-defined configuration, or adjust the configuration of an existing app.

### `app.py`

`app.py` is the entry point for the application and is the file you'll run to start the server. This project aims to keep this file as thin as possible, primarily using it as a way to route inbound requests.

### `app_oauth.py`

`app_oauth.py` is an alternative entry point that runs the app in HTTP mode instead of Socket Mode. This is intended for deployments that use OAuth for app distribution. See the HTTP Mode section under Development for setup instructions.

### `/listeners`

Every incoming request is routed to a "listener". This directory groups each listener based on the Slack Platform feature used.

**`/listeners/events`** — Handles incoming events:

- `app_home_opened.py` — Publishes the App Home view with a welcome message and MCP status.
- `app_mentioned.py` — Responds to @mentions in channels.
- `message.py` — Responds to direct messages from users.

**`/listeners/actions`** — Handles interactive components:

- `feedback_buttons.py` — Handles thumbs up/down feedback on agent responses.

**`/listeners/views`** — Builds Block Kit views:

- `app_home_builder.py` — Constructs the App Home Block Kit view.
- `feedback_builder.py` — Creates the feedback button block attached to responses.

### `/agent`

The `agent.py` file defines the OpenAI Agents SDK Agent with a system prompt, personality, and tool configuration.

The `deps.py` file defines the `AgentDeps` dataclass passed to the agent at runtime, providing access to the Slack client and conversation context.

The `tools` directory contains one example tool (emoji reaction) that the agent can call during a conversation.

### `/thread_context`

The `store.py` file implements a thread-safe in-memory conversation history store, keyed by channel and thread. This enables multi-turn conversations where the agent remembers previous context within a thread.

## Troubleshooting

### MCP Server connection error: `HTTP error 400 (Bad Request)`

If you see an error like:

```
Failed to connect to MCP server 'streamable_http: https://mcp.slack.com/mcp': HTTP error 400 (Bad Request)
```

This means the Slack MCP feature has not been enabled for your app. There is no manifest property for this yet, so it must be toggled on manually:

1. Run `slack app settings` to open your app's settings page (or visit [api.slack.com/apps](https://api.slack.com/apps) and select your app)
2. Navigate to **Agents & AI Apps** in the left-side navigation
3. Toggle **Slack Model Context Protocol** on
