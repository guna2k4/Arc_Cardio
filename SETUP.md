# Arc Cardio — Setup Guide (VS Code)

## Step 1 — Prerequisites (install once on your machine)

Install these before anything else:

| Tool | Download Link | Why |
|---|---|---|
| Python 3.11+ | https://www.python.org/downloads/ | Runs the agents |
| Git | https://git-scm.com/downloads | Clone the repo |
| VS Code | https://code.visualstudio.com/ | Your editor |

Check they are installed — open VS Code terminal (`Ctrl + `` ` ``) and run:
```bash
python --version   # should say 3.11 or higher
git --version
```

---

## Step 2 — Clone the repo

```bash
git clone https://github.com/guna2k4/Arc_Cardio.git
cd Arc_Cardio
```

Then open in VS Code:
```bash
code .
```

---

## Step 3 — Create a virtual environment

Run this ONCE inside the `Arc_Cardio` folder in VS Code terminal:

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac / Linux
python -m venv venv
source venv/bin/activate
```

You will see `(venv)` appear at the start of your terminal line.
That means the virtual environment is active. ✅

> **Every time you open VS Code again**, you need to activate it again with:
> - Windows: `venv\Scripts\activate`
> - Mac/Linux: `source venv/bin/activate`

---

## Step 4 — Install all packages

```bash
pip install -r requirements.txt
```

This installs everything: Google ADK, A2A SDK, LiteLLM, HTTPX, uvicorn, etc.
Takes about 1-2 minutes the first time.

---

## Step 5 — Set up your API keys

```bash
# Windows
copy .env.example .env

# Mac / Linux
cp .env.example .env
```

Now open `.env` in VS Code and fill in your Google AI Studio key:

```
GOOGLE_API_KEY=AIzaSy...your actual key here...
AGENT_API_KEY=mysecretkey123
```

**Get a free Google AI Studio key:**
Go to https://aistudio.google.com → click "Get API Key" → Create API Key → copy it.

---

## Step 6 — Run the agents

Each agent runs on its own port. Open a **separate terminal** for each one.

### Terminal 1 — ADA Expert Agent (port 8004)
```bash
uvicorn ada_agent.app:a2a_app --host 0.0.0.0 --port 8004 --reload
```

### Terminal 2 — Pharmacist Agent (port 8005)
```bash
uvicorn pharmacist_agent.app:a2a_app --host 0.0.0.0 --port 8005 --reload
```

### Terminal 3 — Healthcare Agent (port 8001)
```bash
uvicorn healthcare_agent.app:a2a_app --host 0.0.0.0 --port 8001 --reload
```

### Terminal 4 — General Agent (port 8002)
```bash
uvicorn general_agent.app:a2a_app --host 0.0.0.0 --port 8002 --reload
```

### Terminal 5 — Orchestrator (port 8003)
```bash
uvicorn orchestrator.app:a2a_app --host 0.0.0.0 --port 8003 --reload
```

> **Tip:** Use VS Code's split terminal (click the split icon) to run multiple terminals side by side.

---

## Step 7 — Test the agents are running

Open your browser and go to these URLs — you should see a JSON agent card:

| Agent | URL to test |
|---|---|
| ADA Expert | http://localhost:8004/.well-known/agent-card.json |
| Pharmacist | http://localhost:8005/.well-known/agent-card.json |
| Healthcare | http://localhost:8001/.well-known/agent-card.json |
| General | http://localhost:8002/.well-known/agent-card.json |
| Orchestrator | http://localhost:8003/.well-known/agent-card.json |

If you see JSON → the agent is running. ✅

---

## Step 8 — Test with ADK Web UI

Google ADK has a built-in browser UI to chat with your agents directly.

Run this in a new terminal:
```bash
adk web .
```

Then open: **http://localhost:8000**

You will see all your agents listed. Click one and start chatting.

**Test the ADA Agent — type this:**
```
Patient has Type 2 diabetes, HbA1c is 8.5%. Doctor wants to prescribe Glipizide.
```

**Test the Pharmacist Agent — type this:**
```
Patient is currently on Warfarin 5mg. Doctor wants to prescribe Bactrim DS for a UTI.
```

---

## Common Errors and Fixes

### Error: `ModuleNotFoundError`
**Cause:** Virtual environment is not activated.
**Fix:**
```bash
# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### Error: `uvicorn: command not found`
**Cause:** Packages not installed or venv not active.
**Fix:**
```bash
pip install -r requirements.txt
```

### Error: `GOOGLE_API_KEY not found` or model errors
**Cause:** `.env` file missing or key not filled in.
**Fix:** Make sure `.env` exists and `GOOGLE_API_KEY=your_actual_key` is set.

### Error: `Address already in use` (port conflict)
**Cause:** Another process is using that port.
**Fix:**
```bash
# Windows — find and kill the process on port 8004
netstat -ano | findstr :8004
taskkill /PID <the number shown> /F

# Mac/Linux
lsof -ti:8004 | xargs kill -9
```

### Error: `ImportError: cannot import name...`
**Cause:** Wrong Python version or corrupted install.
**Fix:** Delete venv and reinstall:
```bash
# Windows
rmdir /s /q venv
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

# Mac/Linux
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

## Quick Reference — All Commands

```bash
# 1. Activate venv (do this every time you open VS Code)
venv\Scripts\activate          # Windows
source venv/bin/activate       # Mac/Linux

# 2. Install packages (do this once)
pip install -r requirements.txt

# 3. Run agents
uvicorn ada_agent.app:a2a_app --port 8004 --reload
uvicorn pharmacist_agent.app:a2a_app --port 8005 --reload
uvicorn healthcare_agent.app:a2a_app --port 8001 --reload
uvicorn general_agent.app:a2a_app --port 8002 --reload
uvicorn orchestrator.app:a2a_app --port 8003 --reload

# 4. Open ADK Web UI
adk web .

# 5. Test agent cards in browser
# http://localhost:8004/.well-known/agent-card.json
# http://localhost:8005/.well-known/agent-card.json
```
