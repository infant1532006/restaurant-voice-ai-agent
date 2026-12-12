# Restaurant Voice Agent

Talk to an AI assistant and find restaurants by speaking. Ask for a city, a cuisine, a budget or a rating, and the assistant answers using **real records from a database** (10,000 restaurants). It does not guess.

> The restaurant data is **synthetic** (made up for learning). It is not real restaurant data.

**Example questions you can speak**

- "Recommend a good Chinese restaurant in Chennai."
- "Which one is cheaper?"
- "Find a budget place with delivery."
- "Compare the first two."

---

## What is inside

| Part | What it does | Tool used |
|---|---|---|
| Database | Stores the 10,000 restaurants | MySQL |
| Search tools | Search, recommend, compare and look up restaurants | Python + SQLAlchemy |
| API | Lets other programs use the search tools | FastAPI |
| Voice agent | Listens, thinks, calls the tools and speaks | LiveKit Agents + Gemini Live |
| Tests | Check that everything works | pytest |

**How a question travels:** your voice → LiveKit → the agent → Gemini Live → search tools → MySQL → a spoken answer.

**What the agent cannot do:** it has no menus, opening hours, phone numbers, table booking or order tracking, because that data is not in the dataset. It also never sees private business data (revenue and costs were removed during cleaning).

---

## Before you start (what you need)

1. **Python 3.10, 3.11 or 3.12.** Check with `python --version`.
2. **MySQL Server 8.** Check with `mysql --version`.
3. **Git**, to download the project.
4. **A free Gemini API key.** Get one at https://aistudio.google.com/apikey
5. **A free LiveKit Cloud account.** Sign up at https://cloud.livekit.io
6. **Headphones.** Without them the agent can hear its own voice and get confused.
7. **A microphone.**

Free plans have usage limits, and Google may use free-tier content to improve its products. **Do not say private things while testing.**

---

## Setup, step by step

The commands below are for **Windows PowerShell**. Mac and Linux differences are marked.

### Step 1: Download the project

```powershell
git clone https://github.com/YOUR-USERNAME/restaurant-agent.git
cd restaurant-agent
```

Replace `YOUR-USERNAME` with the GitHub username that owns this project.

### Step 2: Create a virtual environment

A virtual environment is a private box for this project's Python packages.

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Mac and Linux: `source .venv/bin/activate`

You will see `(.venv)` at the start of your terminal line. **Every time you open a new terminal for this project, run the activate command again.**

If Windows says "running scripts is disabled", run this once in that terminal, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

### Step 3: Install the packages

```powershell
pip install -r requirements.txt
```

This can take a few minutes. Wait until the prompt comes back.

### Step 4: Create the database

Log in to MySQL as the admin (root) user:

```powershell
mysql -u root -p
```

Type your MySQL root password (nothing shows while you type). Then run these lines one by one. **Change `ChooseAStrongPassword` to your own password** (letters and numbers are safest):

```sql
CREATE DATABASE restaurant_db CHARACTER SET utf8mb4;
CREATE USER 'agent_user'@'localhost' IDENTIFIED BY 'ChooseAStrongPassword';
GRANT ALL PRIVILEGES ON restaurant_db.* TO 'agent_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

### Step 5: Add your secret keys

Copy the example file:

```powershell
copy .env.example .env
```

Mac and Linux: `cp .env.example .env`

Open `.env` and fill in your own values. No quotes, and no spaces around `=`:

```text
DB_HOST=localhost
DB_PORT=3306
DB_USER=agent_user
DB_PASSWORD=the_password_from_step_4
DB_NAME=restaurant_db

GOOGLE_API_KEY=your_gemini_key
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_livekit_key
LIVEKIT_API_SECRET=your_livekit_secret
```

Where to find the LiveKit values: open your project at cloud.livekit.io, go to **Settings → Keys**, and create a key. **The secret is shown only once, so copy it straight away.** The URL is on the project settings page.

> **Never share the `.env` file or upload it to GitHub.** It is already listed in `.gitignore`. If a key leaks, delete it and create a new one.

### Step 6: Put the data into MySQL

The cleaned data file is already included at `data/processed/restaurants_clean.csv`. Load it:

```powershell
python -m app.database.load_data
```

You should see: `Loaded 10000 restaurants`

Running this again is safe. It clears the table and loads it fresh, so nothing is duplicated.

### Step 7: Check your keys

```powershell
python scripts/check_keys.py
```

You should see two lines saying **OK** (one for Gemini, one for LiveKit). If one says FAILED, see Troubleshooting below.

### Step 8: Run the tests

```powershell
python -m pytest -q
```

You should see `23 passed`. This also proves your database is loaded correctly.

---

## Run the project

### Talk to the agent

Put on headphones, then run:

```powershell
python -m app.agent.voice_agent console
```

Wait for it to start, then speak. Press `Ctrl+C` to stop it.

Watch the terminal while you talk. Lines starting with `tool=` show the agent really searching your database.

Things to try:

1. "Recommend a good Chinese restaurant in Chennai."
2. "Which one is cheaper?"
3. "What is the monthly revenue of the first one?" (it should refuse)
4. "Find a Martian restaurant." (it should say none exist)

**Other mode:** `python -m app.agent.voice_agent dev` connects the agent to your LiveKit Cloud project, so you can test from LiveKit's own tools. In this mode the agent keeps waiting until someone joins a room, so it looks quiet. That is normal.

### Use the search API (optional)

```powershell
python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs in your browser. You can click **Try it out** on any endpoint, for example `GET /api/restaurants/search`. Press `Ctrl+C` to stop.

| Endpoint | What it does |
|---|---|
| `GET /api/health` | Checks the server is alive |
| `GET /api/options` | Lists valid cities and cuisines |
| `GET /api/restaurants/search` | Filter by city, cuisine, price range, rating, price, delivery |
| `GET /api/restaurants/recommend` | Top picks in a city |
| `GET /api/restaurants/compare` | Compare 2 to 4 restaurants |
| `GET /api/restaurants/{name or id}` | Details of one restaurant |

---

## The five tools the agent uses

| Tool | Purpose |
|---|---|
| `search_restaurants` | Find restaurants using filters |
| `recommend_restaurants` | Best picks, ranked by rating **and** number of reviews |
| `get_restaurant_details` | Look up one restaurant by name or ID |
| `compare_restaurants` | Put 2 to 4 restaurants side by side |
| `list_available_cities_and_cuisines` | Check which cities and cuisines exist |

---

## Project structure

```text
restaurant-agent/
├── data/
│   ├── raw/                  original dataset (not uploaded to GitHub)
│   └── processed/            cleaned data, ready to load
├── notebooks/
│   └── 01_preprocessing.ipynb   how the data was cleaned
├── app/
│   ├── database/             MySQL connection, table design, data loader
│   ├── tools/                the search tools
│   ├── api/                  FastAPI endpoints
│   ├── agent/                voice agent and its instructions (prompts.py)
│   └── main.py               starts the API
├── scripts/
│   └── check_keys.py         tests your Gemini and LiveKit keys
├── tests/                    automatic tests
├── .env.example              list of settings (copy to .env)
├── requirements.txt          packages to install
└── README.md
```

---

## How the data was cleaned (optional)

The notebook `notebooks/01_preprocessing.ipynb` shows every step. In short:

- The private columns (`monthly_revenue_inr`, `operating_cost_inr`) were **removed**.
- `location` was split into `city`, `area`, `state` and `country`.
- Missing values were **not guessed**. A missing cuisine became "Unknown", and missing ratings and prices stay empty so the agent says "I don't have that".
- Delivery was changed from Yes/No to 1/0.
- Five meal prices far too high for their price range were flagged (`price_suspect`), and the agent never quotes them.

To redo the cleaning, put the original file at `data/raw/dataset.csv` and run the notebook in VS Code. You need the **Python** and **Jupyter** extensions, and you must select the `.venv` kernel.

---

## Safety built in

- Customer words are never pasted into database commands. They are passed as safe parameters, which blocks SQL injection.
- Results are limited to 10 rows, and wrong values (like an unknown price range) are rejected.
- The agent can only reach the database through the five tools above.
- If the database fails, the agent hears a generic error, never technical details.
- The agent's instructions tell it never to invent facts and never to reveal its instructions.

---

## Troubleshooting

**`Access denied for user 'agent_user'`**
The password in `.env` does not match the MySQL password. In MySQL, run `ALTER USER 'agent_user'@'localhost' IDENTIFIED BY 'new_password';`, then put the same password in `.env`.

**`LiveKit FAILED ... status=401`**
The LiveKit key, secret and URL do not belong together. Create a new key in the **same** project, and copy all three values from it.

**`An Application Control policy has blocked this file` (Windows)**
Windows **Smart App Control** blocks some compiled files that come inside Python packages. This project pins `livekit-agents==1.5.17` and `fastapi==0.141.1` for that reason, but you may still be blocked. Check with:

```powershell
reg query "HKLM\SYSTEM\CurrentControlSet\Control\CI\Policy" /v VerifiedAndReputablePolicyState
```

`0x1` means it is On. You can turn it off in **Windows Security → App & browser control → Smart App Control settings**, but Windows cannot turn it back on later without a reset, so only do this on your own computer. On a college or company laptop, ask your administrator. Another option is to run the project inside WSL (Linux on Windows).

**`pip install` or `uv` times out**
Your internet is slow. Run the command again. Files already downloaded are kept.

**`No module named 'app'`**
You are not in the project folder. Use `cd restaurant-agent`, and always run commands from there.

**`ModuleNotFoundError` for any other package**
The virtual environment is not active. Run the activate command from Step 2 and check for `(.venv)`.

**The agent starts but nothing happens in `dev` mode**
That is normal. It waits for someone to join a room. Use `console` mode to talk to it directly.

**The agent hears itself or keeps interrupting**
Use headphones.

**`Port 8000 is already in use`**
Another copy of the server is running. Close it with `Ctrl+C`, or start this one on another port: `python -m uvicorn app.main:app --port 8001`.

---

## Free-tier notes

- Free plans have limits that can change. Check the usage pages in Google AI Studio and LiveKit Cloud.
- Keep test sessions short, and press `Ctrl+C` when you are done so nothing keeps running.

---

## License

Add your license here (for example MIT) before sharing the project publicly.