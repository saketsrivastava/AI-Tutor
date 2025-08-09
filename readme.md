
# 🧠 AI Tutor Agent

This project is a local AI-powered tutor agent that allows users to interact with a Large Language Model (LLM) through a custom frontend interface. It supports configurable tutor personas, adjustable generation parameters (max tokens and temperature), and displays a query history for recent interactions.

---

## 📁 Project Structure

```
ai-tutor-agent/
├── backend/
│   ├── ai_venv/              # Python virtual environment
│   ├── api.py                # FastAPI backend server and core logic
│   ├── config.py             # Model config and validation logic
│   ├── prompt_templates.yaml # contains the prompts for various tutor personas
│   ├── prompt+loader.py      # loads different prompts from the templates
│   └── .env                  # LM Studio API base URL and default model
├── frontend/
│   ├── index.html            # Main UI layout
│   ├── styles.css            # Styling for the interface
│   └── script.js             # Handles user interactions and API communication
└── README.md                 # Project instructions and documentation
```

---

## ⚙️ LM Studio Setup Instructions

To use LM Studio as the backend LLM, follow the steps below.

### ✅ Step 1: Download and Launch LM Studio
- Install LM Studio from: [https://lmstudio.ai](https://lmstudio.ai)
- Download your preferred model (e.g., Gemma, Mistral, LLaMA 3, etc.)
- Load the model in **API Server Mode** by:
  - Clicking the rocket icon ("Start Server") on the model page
  - Ensure **"Allow local network access"** is turned on

### ✅ Step 2: Identify the Correct API URL

#### Option A: LM Studio running on Windows, accessed from **WSL**
Use the host machine's IP address to access LM Studio API.

1. Run the following command in **Windows Command Prompt** (not WSL):
   ```bash
   ipconfig
   ```
2. Look under `Ethernet adapter vEthernet (WSL)` or `Wi-Fi`:
   - Note the `IPv4 Address` (e.g., `192.168.1.50`)

3. Set this IP in the `.env` file inside the backend folder:
   ```env
   LM_STUDIO_URL=http://192.168.1.50:1234/v1/chat/completions
   ```

> 📌 LM Studio must have **"Allow local network access"** enabled for this to work.

#### Option B: LM Studio and project running in same environment (Windows only)
Use `http://localhost:1234/v1/chat/completions` directly in `.env`.

---

## 🚀 Running the Project

### 1️⃣ Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

This starts the FastAPI server at `http://localhost:8000`.

### 2️⃣ Frontend Setup
Open `frontend/index.html` in your browser. The frontend will connect to the FastAPI backend and relay queries to LM Studio.

---

## 🔄 Dynamic Model Handling

- The backend detects the currently loaded model in LM Studio and adapts the request format accordingly.
- If you change the model from the frontend dropdown, it will trigger an automatic load via the `/v1/internal/load` endpoint in LM Studio.
- If a mismatch is detected between the active and selected model, a warning is issued.

---

## 🧾 History Feature

- Each question asked and corresponding answer are saved in browser memory (`localStorage`).
- The **"Query History"** panel (left sidebar) displays the last 5–10 interactions.
- Clicking a past query will re-populate the question and response fields for quick review.

---

## 🎛️ Flowgraph

+--------+       +--------------+       +-----------------+       +-------------------+
|  User  | ----> |  Frontend UI | ----> | Backend (/ask)  | ----> |   LM Studio API   |
+--------+       +--------------+       +-----------------+       +-------------------+
     |                  |                      |                            |
     |                  |                      |                            |
     |                  |                      |                            |
     |  User inputs     |                      |                            |
     |  question +      |                      |                            |
     |  chat history -> |                      |                            |
     |                  |                      |                            |
     |           Builds request JSON           |                            |
     |           with question, model,         |                            |
     |           history, preserve_context     |                            |
     |                  | -------------------->|                            |
     |                  |                      |                            |
     |                  |          Parses system prompt                     |
     |                  | <------------------------------------------------ |
     |                  |                      |                            |
     |                  |          Checks model availability                |
     |                  |                      |                            |
     |                  |                      |                            |
     |                  |                      |                            |
     |                  |      Builds messages or prompt based on model     |
     |                  |                      |                            |
     |                  |                      |                            |
     |                  |                      |       Sends request to LM Studio API
     |                  |                      | -------------------------> |
     |                  |                      |                            | 
     |                  |                      |          Receives response |
     |                  |                      | <--------------------------|
     |                  |                      |                            |
     |                  |      Extracts assistant reply text                |
     |                  |      Updates chat history if preserve_context     |
     |                  |                      |                            |
     |                  |           Sends response JSON                     |
     |                  | <------------------------------------------------ |
     |                  |                      |                            |
     |           Receives response JSON (reply, updated history)            |
     |                  |                      |                            |
     |           Updates local chat UI and history                          |
     |                  |                      |                            |
     |                  +----------------------+                            |
     |                                                                      |
     +----------------------------------------------------------------------+

## 🎛️ System Data flow

User
  │
  ▼
Frontend UI
  │
  ├─ Captures user input (question) and current chat history (if any)
  │
  ├─ Sends POST /ask request to Backend with:
  │      • persona
  │      • question
  │      • model name
  │      • temperature, max_tokens
  │      • chat history (if preserve_context = True)
  │      • preserve_context flag
  │
  ▼
Backend (/ask endpoint)
  │
  ├─ Load system prompt based on persona
  │
  ├─ Determine requested model
  │
  ├─ Check model availability & current loaded model
  │
  ├─ Branch based on model type:
  │    ├─ If Chat-style (e.g. Gemma):
  │    │      • Build message list:
  │    │          - System message (first)
  │    │          - Previous chat history (if preserve_context)
  │    │          - Current user question (last)
  │    │      • Estimate token count
  │    │      • Truncate oldest messages if over token limit
  │    │      • Prepare payload with "messages"
  │    │
  │    └─ If Completion-style (e.g. Mistral, LLaMA):
  │           • Build prompt string:
  │               - System message
  │               - Prior chat history formatted
  │               - Current user question
  │               - "Assistant:" suffix
  │           • Estimate tokens
  │           • Truncate oldest history if needed
  │           • Prepare payload with "prompt"
  │
  ├─ Send request to LM Studio API (chat or completion endpoint)
  │
  ├─ Receive response with generated assistant text
  │
  ├─ Extract reply from response JSON
  │
  ├─ Update chat history (if preserve_context):
  │       • Append user question
  │       • Append assistant reply
  │
  └─ Return JSON response to Frontend:
         • assistant reply text
         • truncation flag
         • updated chat history (if preserve_context)
  │
  ▼
Frontend
  │
  ├─ Receives backend response
  │
  ├─ Updates local chat history state (if preserve_context)
  │
  └─ Displays assistant reply to user
  │
  ▼
User reads response and may ask next question
  │
  └─ Loop repeats

## 🎛️ Customization Options

- **Personas**: Choose from predefined tutor roles (e.g., Math, Physics, British English)
- **Max Tokens**: Controls response length (default: 300)
- **Temperature**: Controls creativity/randomness (0 = deterministic, 1 = creative)
- **Model Selector**: Choose from Gemma, Mistral, LLaMA etc., directly from the UI



## 🛠️ Future Improvements

- Server-side query logging and analytics
- User authentication and persona memory
- Export history as JSON or text
- Support for image input when using multimodal models like Gemma 3

