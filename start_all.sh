#!/bin/bash
echo ""
echo "╔══════════════════════════════════════╗"
echo "║    ARC CARDIO — Booting Agents...    ║"
echo "╚══════════════════════════════════════╝"
echo ""

uvicorn healthcare_agent.app:a2a_app --host 0.0.0.0 --port 8001 --reload &
sleep 1
uvicorn general_agent.app:a2a_app --host 0.0.0.0 --port 8002 --reload &
sleep 1
uvicorn ada_agent.app:a2a_app --host 0.0.0.0 --port 8004 --reload &
sleep 1
uvicorn pharmacist_agent.app:a2a_app --host 0.0.0.0 --port 8005 --reload &
sleep 1
uvicorn insurance_agent.app:a2a_app --host 0.0.0.0 --port 8006 --reload &
sleep 1
uvicorn medical_coder_agent.app:a2a_app --host 0.0.0.0 --port 8007 --reload &
sleep 1
uvicorn orchestrator.app:a2a_app --host 0.0.0.0 --port 8003 --reload &

echo ""
echo "All agents running. Open: http://localhost:8000 (after: adk web .)"
echo "Press Ctrl+C to stop all agents."
wait
