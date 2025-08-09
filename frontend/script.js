// frontend/script.js
// Use your FastAPI backend endpoint here, not LM Studio directly
// const LM_API_URL = "http://localhost:8000/ask";
// const LM_LOAD_URL = "http://localhost:8000/load_model";
// const LM_CURRENT_MODEL_URL = "http://localhost:8000/current_model";
const LM_API_URL = "http://192.168.1.84:8000/ask";
const LM_LOAD_URL = "http://192.168.1.84:8000/load_model";
const LM_CURRENT_MODEL_URL = "http://192.168.1.84:8000/current_model";

let queryHistory = []; // Store up to 10 recent queries
let chatHistory = []; // Store conversation context if needed
let preserveContext = true; // Whether to preserve conversation context while making next query

async function submitQuestion() {
  const persona = document.getElementById("persona").value;
  const question = document.getElementById("question").value.trim();
  const maxTokens = parseInt(document.getElementById("max_tokens").value) || 500;
  const temperature = parseFloat(document.getElementById("temperature").value) || 0.7;
  const model = document.getElementById("model_select").value;
  const responseBox = document.getElementById("responseBox");

  // 🧼 Input validation
  if (!question) {
    responseBox.innerHTML = "⚠️ Please enter a question.";
    return;
  }

  responseBox.innerHTML = "⌛ Thinking...";

  // 🔁 Construct payload
  const payload = {
    persona,
    question,
    max_tokens: maxTokens,
    temperature,
    model,
    preserve_context: preserveContext,
    history: preserveContext ? [...chatHistory] : []
  };

  console.log("📤 Payload sent:", JSON.stringify(payload, null, 2));

  try {
    const res = await fetch(LM_API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    const data = await res.json();
    console.log("📥 Response received:", data);

    const reply = data.response || data.error || "⚠️ No response from backend.";
    const formattedReply = reply.replace(/\n/g, "<br>");
    responseBox.innerHTML = `<strong>AI:</strong> ${formattedReply}`;

    // ✅ Update chat history only if reply is present and context is enabled
    if (preserveContext && reply) {
      chatHistory.push({ role: "user", content: question });
      chatHistory.push({ role: "assistant", content: data.response });
    }

    // ⚠️ Context truncation warning
    if (data.truncated) {
      responseBox.innerHTML += `<br><span style="color:red;">⚠️ Context was partially truncated due to token limits.</span>`;
    }

    updateHistory(question, reply);

  } catch (err) {
    console.error("❌ Fetch failed:", err);
    responseBox.innerHTML = "⚠️ Error: Unable to get response from backend.";
  }
}



function updateHistory(question, response) {
  queryHistory.unshift({ question, response });
  if (queryHistory.length > 10) queryHistory.pop();
  localStorage.setItem("aiTutorHistory", JSON.stringify(queryHistory)); // 👈 persist it
  renderHistory();
}

function renderHistory() {
  const historyList = document.getElementById("historyList");
  historyList.innerHTML = "";
  queryHistory.forEach((entry, index) => {
    const li = document.createElement("li");
    li.textContent = entry.question.slice(0, 50) + "...";
    li.onclick = () => {
      document.getElementById("question").value = entry.question; // 👈 fills the textarea
      document.getElementById("responseBox").innerHTML = `
        <strong>Past Question:</strong><br>${entry.question}<br><br>
        <strong>Response:</strong><br>${entry.response}
      `;
    };
    historyList.appendChild(li);
  });
}

async function loadSelectedModel() {
  const model = document.getElementById("model_select").value;
  try {
    const res = await fetch(LM_LOAD_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model })
    });

    const data = await res.json();
    if (data.status === "ok") {
      alert(`✅ Model "${model}" loaded successfully!`);
    } else {
      alert(`⚠️ Failed to load model: ${data.message || 'Unknown error'}`);
    }
  } catch (err) {
    console.error("Model loading failed:", err);
    alert("⚠️ Could not connect to backend to load model.");
  }
}

document.getElementById("temperature").addEventListener("input", function () {
  document.getElementById("tempValue").textContent = this.value;
});

window.onload = () => {
  const stored = localStorage.getItem("aiTutorHistory");
  if (stored) {
    queryHistory = JSON.parse(stored);
    renderHistory();
  }
};

document.getElementById("contextToggle").addEventListener("change", function () {
  preserveContext = this.checked;
  if (!preserveContext) {
    chatHistory = []; // reset context
  }
});
