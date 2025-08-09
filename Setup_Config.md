# AI Tutor Agent – Setup and Network Configuration Guide

This guide outlines the steps required to set up and run the AI Tutor Agent across machines in a local network, with frontend and backend hosted separately.

---

## ✅ Prerequisites

- Python 3.8+ and `http.server` for the frontend.
- FastAPI and `uvicorn` for the backend.
- A supported LLM model running in LM Studio (e.g., `gemma`, `phi`, etc.).
- `.env` configured properly with LM Studio URL.
- Access to modify firewall rules on the host machine.

---

## 🧠 Project Structure

```
math_ai_agent/
│
├── backend/
│   ├── api.py
│   ├── config.py
│   ├── prompt_loader.py
│   ├── prompt_templates.yaml
│   └── .env
│
└── frontend/
    ├── index.html
    ├── script.js
```

---

## ⚙️ Backend Setup

1. Activate your virtual environment:

```bash
source ai_agent_venv/bin/activate
cd math_ai_agent/backend
```

2. Set up your `.env` file (`backend/.env`):

```env
LM_STUDIO_URL="http://192.168.1.84:1234/v1/chat/completions"
LLM_MODEL_NAME="gemma-3-4b-it"
```

3. Run the backend server:

```bash
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

✅ This will expose your FastAPI backend at: `http://192.168.1.84:8000/docs`

---

## 🌐 Frontend Setup

1. In a new terminal:

```bash
cd math_ai_agent/frontend
python3 -m http.server 8080 --bind 0.0.0.0
```

✅ This will serve your frontend at: `http://192.168.1.84:8080`

---

## 🔥 Firewall Configuration (if using Windows + WSL)

If you are running your backend inside WSL and want to access it from another machine:

1. Enable port forwarding:

```cmd
netsh interface portproxy add v4tov4 listenport=8000 listenaddress=0.0.0.0 connectport=8000 connectaddress=172.19.236.83
netsh interface portproxy add v4tov4 listenport=8080 listenaddress=0.0.0.0 connectport=8080 connectaddress=172.19.236.83
```

2. Allow ports 8000 and 8080 through firewall manually.

💡 If ESET or any other endpoint security is active, you may need to manually allow incoming TCP connections on these ports.

---

## 🧪 Verifying

- Access `http://192.168.1.84:8080` from another device to view the frontend.
- Access `http://192.168.1.84:8000/docs` from the same device to view FastAPI docs.
- Use the frontend interface to load models or ask questions.

---

## 🛠️ Troubleshooting

| Issue | Fix |
|------|------|
| Frontend loads, but can't reach backend | Check firewall rules, port proxy, and ensure backend is running |
| 404 on `/load_model` | Confirm URL is correct, and FastAPI is started with `--host 0.0.0.0` |
| Model not loading | Ensure LM Studio is accessible at the IP/port mentioned in `.env` |

---

## ✅ Done!

You're now running a full-stack AI tutor agent accessible from other machines in your network.