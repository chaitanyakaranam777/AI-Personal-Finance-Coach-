#!/bin/bash
echo "==================================="
echo "   FinCoach AI - Starting Up"
echo "==================================="

# Start backend
cd "$(dirname "$0")/backend"
pip install -r requirements.txt -q
python -m uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!
echo "[✓] Backend started (PID: $BACKEND_PID) → http://localhost:8000"

# Wait for backend
sleep 2

# Start frontend
cd "$(dirname "$0")/frontend"
npm install -s
npm run dev &
FRONTEND_PID=$!
echo "[✓] Frontend started (PID: $FRONTEND_PID) → http://localhost:5173"

echo ""
echo "==================================="
echo " Backend:  http://localhost:8000"
echo " Frontend: http://localhost:5173"
echo "==================================="
echo ""
echo "To seed database:"
echo "  cd backend && python seed_data.py your@email.com password"
echo ""
echo "Press Ctrl+C to stop all servers"
wait
