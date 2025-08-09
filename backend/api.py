# backend/api.py
 
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import httpx 
from config import LM_STUDIO_URL, LLM_MODEL_NAME
from fastapi.middleware.cors import CORSMiddleware
from prompt_loader import get_system_prompt
import yaml
import os
import logging

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Or restrict to your frontend origin like ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Supported models (expand as needed)
SUPPORTED_MODELS = [
    "gemma-3-4b-it",
    "google/gemma-3-12b",
    "meta-llama-3.1-8b-instruct",
    "mistral-7b-instruct-v0.2",
    "phi-4-mini-instruct"
]

# Model-specific context window limits (rough approximations)
MODEL_TOKEN_LIMITS = {
    "gemma": 128000,
    "mistral": 32000,
    "llama": 128000
}

class ChatRequest(BaseModel):
    persona: str
    question: str
    temperature: float = 0.7
    max_tokens: int = 300
    model: str = "gemma-3-4b-it"  # default fallback
    history: list = []  # new: list of prior chat messages
    preserve_context: bool = True  # new: checkbox toggle from frontend

# ------------------------ Utility Functions ------------------------

async def get_loaded_model_name() -> str:
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(LM_STUDIO_URL.replace("/chat/completions", "/models"), timeout=10.0)
            response.raise_for_status()
            models = response.json().get("data", [])
            if not models:
                raise ValueError("No models found.")
            return models[0].get("id", "unknown")
    except Exception as e:
        print(f"Warning: Could not detect active model. Error: {e}")
        return "unknown"

async def is_model_available(model_name: str) -> bool:
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(LM_STUDIO_URL.replace("/chat/completions", "/models"), timeout=10.0)
            response.raise_for_status()
            models = response.json().get("data", [])
            return any(m.get("id") == model_name for m in models)
    except Exception as e:
        print(f"Error checking model availability: {e}")
        return False

# Load prompt templates from YAML file
def load_prompt_templates():
    file_path = os.path.join(os.path.dirname(__file__), "prompt_templates.yaml")
    with open(file_path, "r") as f:
        return yaml.safe_load(f)

def estimate_token_count(messages_or_prompt):
    if isinstance(messages_or_prompt, str):
        return len(messages_or_prompt.split()) * 0.75
    elif isinstance(messages_or_prompt, list):
        return sum(len(m["content"].split()) for m in messages_or_prompt if isinstance(m, dict)) * 0.75
    else:
        return 0


# ------------------------ Endpoints ------------------------

@app.get("/")
def root():
    return {
        "status": "AI Agent backend is running!",
        "supported_models": SUPPORTED_MODELS,
        "lm_studio_url": LM_STUDIO_URL
    }

@app.post("/load_model")
async def load_model(request: Request):
    try:
        body = await request.json()
        model = body.get("model")

        if not model:
            return JSONResponse(status_code=400, content={"status": "error", "message": "Model name not provided."})

        if model not in SUPPORTED_MODELS:
            return JSONResponse(status_code=400, content={
                "status": "error",
                "message": f"Model '{model}' is not in the supported list: {SUPPORTED_MODELS}"
            })

        preload_payload = {
            "model": model,
            "messages": [{"role": "user", "content": "Hello"}],
            "temperature": 0.0,
            "max_tokens": 1
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(LM_STUDIO_URL, json=preload_payload, timeout=30.0)
            response.raise_for_status()

        return {"status": "ok", "message": f"Model '{model}' is being loaded."}

    except httpx.RequestError as e:
        return JSONResponse(status_code=502, content={
            "status": "error",
            "message": f"Could not reach LM Studio at {LM_STUDIO_URL}. Ensure LM Studio is running and accessible.",
            "details": str(e)
        })

    except Exception as e:
        import traceback
        print("Exception in /load_model:\n", traceback.format_exc())
        return JSONResponse(status_code=500, content={
            "status": "error",
            "message": "Internal server error while loading model.",
            "details": str(e)
        })

@app.post("/ask")
async def ask(request: ChatRequest):
    print("DEBUG: Received history:")
    for msg in request.history:
        print(f"  role: {msg['role']}, content: {msg['content'][:100]}")

    try:
        system_message = get_system_prompt(request.persona)
        model_to_use = request.model if request.model else LLM_MODEL_NAME

        model_available = await is_model_available(model_to_use)
        if not model_available:
            print(f"⚠️ Warning: Model '{model_to_use}' is not currently available in LM Studio.")

        model_name = await get_loaded_model_name()
        if model_name != model_to_use:
            print(f"⚠️ Warning: Requested model '{model_to_use}' is not the currently loaded model '{model_name}'.")

        model_lower = model_name.lower()
        truncation_occurred = False

        # ================================
        # 🔹 Chat Models (e.g. Gemma)
        # ================================
        if "gemma" in model_lower:
            messages = []

            # ➕ System prompt at the beginning
            messages.append({"role": "system", "content": system_message})

            # ➕ Add last user + assistant message from history
            if request.preserve_context and request.history:
                last_user_msg = None
                last_assistant_msg = None

                for msg in reversed(request.history):
                    if msg["role"] == "assistant" and last_assistant_msg is None:
                        last_assistant_msg = msg
                    elif msg["role"] == "user" and last_user_msg is None:
                        last_user_msg = msg
                    if last_user_msg and last_assistant_msg:
                        break

                if last_user_msg:
                    messages.append(last_user_msg)
                if last_assistant_msg:
                    messages.append(last_assistant_msg)

            # ➕ Add current user question
            messages.append({"role": "user", "content": request.question})

            # 🔻 Truncate if needed
            model_limit = MODEL_TOKEN_LIMITS.get("gemma", 16384)
            token_estimate = estimate_token_count(messages)

            while token_estimate > model_limit - request.max_tokens and len(messages) > 3:
                messages.pop(1)  # remove oldest context message, preserve system+question
                token_estimate = estimate_token_count(messages)
                truncation_occurred = True

            endpoint = LM_STUDIO_URL
            payload = {
                "model": model_name,
                "messages": messages,
                "temperature": request.temperature,
                "max_tokens": request.max_tokens,
            }

        # ================================
        # 🔸 Completion Models (e.g. Mistral, LLaMA)
        # ================================
        elif "mistral" in model_lower or "llama" in model_lower:
            model_base = "mistral" if "mistral" in model_lower else "llama"
            model_limit = MODEL_TOKEN_LIMITS.get(model_base, 16384)
            prompt_parts = []

            # ➕ System prompt
            prompt_parts.append(f"System: {system_message}")

            # ➕ Prior assistant message if available
            if request.preserve_context and request.history:
                last_msg = request.history[-1]
                if last_msg["role"] == "assistant":
                    prompt_parts.append(f"Assistant: {last_msg['content']}")

            # ➕ User question
            prompt_parts.append(f"User: {request.question}")
            prompt_parts.append("Assistant:")

            # 🔻 Truncate if needed
            full_prompt = "\n".join(prompt_parts)
            logger.debug(f"Estimating tokens for: {type(full_prompt)}")
            token_estimate = estimate_token_count(full_prompt)

            while token_estimate > model_limit - request.max_tokens and len(prompt_parts) > 4:
                del prompt_parts[1:3]  # remove assistant response
                full_prompt = "\n".join(prompt_parts)
                token_estimate = estimate_token_count(full_prompt)
                truncation_occurred = True

            endpoint = LM_STUDIO_URL.replace("/chat/completions", "/completions")
            payload = {
                "model": model_name,
                "prompt": full_prompt,
                "temperature": request.temperature,
                "max_tokens": request.max_tokens,
            }

        else:
            raise ValueError(f"Unsupported or unknown model format: {model_name}")

        # ================================
        # 🚀 Send Request to LM Studio
        # ================================
        async with httpx.AsyncClient() as client:
            response = await client.post(endpoint, json=payload, timeout=90.0)
            response.raise_for_status()
            data = response.json()

            if "gemma" in model_lower:
                reply = data["choices"][0]["message"]["content"]
            else:
                reply = data["choices"][0]["text"]

        # ================================
        # 🔁 Update Message History
        # ================================
        updated_history = []

        if request.preserve_context:
            if request.history:
                updated_history.extend(request.history)

            # Avoid duplicate or misaligned role sequences
            if not updated_history or updated_history[-1]["role"] == "assistant":
                updated_history.append({"role": "user", "content": request.question})

            updated_history.append({"role": "assistant", "content": reply})

        # ================================
        # ✅ Final Return
        # ================================
        return {
            "response": reply,
            "truncated": truncation_occurred,
            "updated_history": updated_history if request.preserve_context else []
        }

    except Exception as e:
        import traceback
        print("Exception occurred while calling LLM:\n", traceback.format_exc())
        return {"error": f"Failed to connect to LLM: {str(e)}"}

    
@app.get("/current_model")
async def current_model():
    model_name = await get_loaded_model_name()
    return {"current_model": model_name}