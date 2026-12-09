const chatLog = document.getElementById("chatLog");
const askForm = document.getElementById("askForm");
const questionInput = document.getElementById("questionInput");
const submitBtn = document.getElementById("submitBtn");
const statusEl = document.getElementById("status");

function appendMessage(role, text, isError = false) {
  if (!chatLog) return;

  const box = document.createElement("div");
  box.className = `msg ${isError ? "error" : role}`;

  const meta = document.createElement("div");
  meta.className = "msg-meta";
  meta.textContent = role === "user" ? "나" : "코칭 챗봇";

  const body = document.createElement("div");
  body.textContent = text;

  box.appendChild(meta);
  box.appendChild(body);
  chatLog.appendChild(box);
  chatLog.scrollTop = chatLog.scrollHeight;
}

async function sendQuestion(question) {
  const trimmed = question.trim();
  if (!trimmed) return;

  appendMessage("user", trimmed);
  if (questionInput) {
    questionInput.value = "";
    questionInput.focus();
  }
  if (submitBtn) submitBtn.disabled = true;
  if (statusEl) statusEl.textContent = "다중 관점 유사도 검색 및 답변 생성 중...";

  try {
    const res = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: trimmed }),
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || `요청 실패 (${res.status})`);
    }
    appendMessage("bot", data.answer || "응답 내용이 비어 있습니다.");
  } catch (err) {
    appendMessage("bot", `오류가 발생했습니다: ${err.message}`, true);
  } finally {
    if (submitBtn) submitBtn.disabled = false;
    if (statusEl) statusEl.textContent = "";
  }
}

if (askForm) {
  askForm.addEventListener("submit", (e) => {
    e.preventDefault();
    if (questionInput) {
      sendQuestion(questionInput.value);
    }
  });
}

document.querySelectorAll(".sample-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const q = btn.dataset.q || btn.textContent || "";
    sendQuestion(q);
  });
});