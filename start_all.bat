@echo off
echo.
echo  ╔══════════════════════════════════════╗
echo  ║    ARC CARDIO — Booting Agents...    ║
echo  ╚══════════════════════════════════════╝
echo.

start "Healthcare Agent  (8001)" cmd /k "uvicorn healthcare_agent.app:a2a_app --host 0.0.0.0 --port 8001 --reload"
timeout /t 2 /nobreak >nul

start "General Agent     (8002)" cmd /k "uvicorn general_agent.app:a2a_app --host 0.0.0.0 --port 8002 --reload"
timeout /t 2 /nobreak >nul

start "ADA Expert        (8004)" cmd /k "uvicorn ada_agent.app:a2a_app --host 0.0.0.0 --port 8004 --reload"
timeout /t 2 /nobreak >nul

start "Pharmacist Expert (8005)" cmd /k "uvicorn pharmacist_agent.app:a2a_app --host 0.0.0.0 --port 8005 --reload"
timeout /t 2 /nobreak >nul

start "Insurance Expert  (8006)" cmd /k "uvicorn insurance_agent.app:a2a_app --host 0.0.0.0 --port 8006 --reload"
timeout /t 2 /nobreak >nul

start "Medical Coder     (8007)" cmd /k "uvicorn medical_coder_agent.app:a2a_app --host 0.0.0.0 --port 8007 --reload"
timeout /t 2 /nobreak >nul

start "Orchestrator      (8003)" cmd /k "uvicorn orchestrator.app:a2a_app --host 0.0.0.0 --port 8003 --reload"

echo.
echo  All agents are starting up...
echo.
echo  Agent Cards (test in browser):
echo    Orchestrator  → http://localhost:8003/.well-known/agent-card.json
echo    ADA Expert    → http://localhost:8004/.well-known/agent-card.json
echo    Pharmacist    → http://localhost:8005/.well-known/agent-card.json
echo    Insurance     → http://localhost:8006/.well-known/agent-card.json
echo    Coder         → http://localhost:8007/.well-known/agent-card.json
echo.
echo  ADK Web UI → run: adk web .
echo  Then open  → http://localhost:8000
echo.
