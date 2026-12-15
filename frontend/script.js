const MODES = {
  chat: {
    endpoint: "/api/chat",
    title: "Ask anything",
    hint: "General questions welcome. Smart homes are the specialty.",
    placeholder: "Ask a question",
    examples: [
      "What is the difference between Zigbee and Z-Wave?",
      "Can I wire a smart switch myself in NSW?",
      "Explain how a PID controller works.",
    ],
  },
  recommend: {
    endpoint: "/api/recommend",
    title: "Get recommendations",
    hint: "Describe your home, goals, budget and existing devices.",
    placeholder: "What do you want to automate?",
    examples: [
      "Lighting and motion sensors for a two-bedroom apartment.",
      "Leak detection for a kitchen and laundry.",
    ],
  },
  analyse: {
    endpoint: "/api/analyse",
    title: "Analyse a system",
    hint: "Describe the devices, protocols, controller and network.",
    placeholder: "Describe your system",
    examples: [
      "A Zigbee hub with 30 lights, Wi-Fi cameras, all on one network.",
      "KNX lighting with a Modbus energy meter and a cloud dashboard.",
    ],
  },
};

const $ = (id) => document.getElementById(id);
const el = (tag, className) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  return node;
};

let mode = "chat";
let history = [];
let controller = null;

// Minimal Markdown rendering that never uses innerHTML
function inline(parent, text) {
  for (const part of text.split(/(\*\*[^*]+\*\*|`[^`]+`)/)) {
    if (!part) continue;
    const tag = /^\*\*[^*]+\*\*$/.test(part) ? "strong" : /^`[^`]+`$/.test(part) ? "code" : null;
    if (!tag) {
      parent.append(part);
      continue;
    }
    const node = el(tag);
    const trim = tag === "strong" ? 2 : 1;
    node.textContent = part.slice(trim, -trim);
    parent.append(node);
  }
}

function render(target, text) {
  target.replaceChildren();
  let list = null;
  let code = null;

  for (const line of text.split("\n")) {
    if (line.trim().startsWith("```")) {
      if (code) {
        code = null;
      } else {
        const pre = el("pre");
        code = el("code");
        pre.append(code);
        target.append(pre);
        list = null;
      }
      continue;
    }
    if (code) {
      code.textContent += line + "\n";
      continue;
    }

    const bullet = line.match(/^\s*[-*]\s+(.*)/);
    const numbered = line.match(/^\s*(\d+)[.)]\s+(.*)/);
    const heading = line.match(/^#{1,6}\s+(.*)/);

    if (bullet || numbered) {
      const tag = bullet ? "ul" : "ol";
      if (!list || list.tagName.toLowerCase() !== tag) {
        list = el(tag);
        if (numbered) list.start = Number(numbered[1]);
        target.append(list);
      }
      const item = el("li");
      inline(item, bullet ? bullet[1] : numbered[2]);
      list.append(item);
      continue;
    }

    list = null;
    if (!line.trim()) continue;
    const node = el(heading ? "h3" : "p");
    inline(node, heading ? heading[1] : line);
    target.append(node);
  }
}

function sourceList(sources) {
  const details = el("details");
  const summary = el("summary");
  summary.textContent = `References given to the model (${sources.length})`;
  const list = el("ul");
  for (const { title, source } of sources) {
    const item = el("li");
    if (source && source.startsWith("http")) {
      const link = el("a");
      link.href = source;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = title;
      item.append(link);
    } else {
      item.textContent = `${title} (${source || "unverified note"})`;
    }
    list.append(item);
  }
  details.append(summary, list);
  return details;
}

function addMessage(role) {
  const node = el("div", `msg ${role}`);
  $("log").append(node);
  $("empty").hidden = true;
  return node;
}

function scrollDown(force = false) {
  const box = $("scroll");
  const nearBottom = box.scrollHeight - box.scrollTop - box.clientHeight < 120;
  if (force || nearBottom) box.scrollTop = box.scrollHeight;
}

function setBusy(busy) {
  $("send").textContent = busy ? "Stop" : "Send";
}

async function send(text) {
  const request = new AbortController();
  controller = request;
  setBusy(true);

  addMessage("user").textContent = text;
  const reply = addMessage("assistant pending");
  reply.textContent = "Thinking…";
  scrollDown(true);

  const body = el("div");
  let answer = "";
  let sources = [];
  let failure = "";

  try {
    const response = await fetch(MODES[mode].endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, history: history.slice(-10) }),
      signal: request.signal,
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(typeof error.detail === "string" ? error.detail : `Request failed (${response.status})`);
    }

    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    let finished = false;

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const lines = buffer.split("\n");
      buffer = lines.pop(); // Keep the incomplete line

      for (const line of lines.filter(Boolean)) {
        const event = JSON.parse(line);
        if (event.type === "sources") sources = event.sources;
        if (event.type === "error") failure = event.message;
        if (event.type === "done") finished = true;
        if (event.type === "token") {
          answer += event.text;
          if (!body.isConnected) {
            reply.classList.remove("pending");
            reply.replaceChildren(body);
          }
          render(body, answer);
          scrollDown();
        }
      }
    }
    if (!finished && !failure) failure = "The answer was cut off.";
  } catch (error) {
    if (error.name !== "AbortError") failure = error.message;
  }

  if (controller !== request) return; // A new conversation was started

  reply.classList.remove("pending");
  if (!answer) reply.replaceChildren();
  if (failure || !answer) {
    const note = el("p", failure ? "error" : "");
    note.textContent = failure || "Stopped.";
    reply.append(note);
  }
  if (answer) {
    if (sources.length) reply.append(sourceList(sources));
    history.push({ role: "user", content: text }, { role: "assistant", content: answer });
  }

  controller = null;
  setBusy(false);
  scrollDown();
}

function showMode(name) {
  mode = name;
  const current = MODES[name];
  document.querySelectorAll("[data-mode]").forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.mode === name));
  });
  $("title").textContent = current.title;
  $("hint").textContent = current.hint;
  $("input").placeholder = current.placeholder;
  $("examples").replaceChildren(
    ...current.examples.map((example) => {
      const button = el("button");
      button.type = "button";
      button.textContent = example;
      button.onclick = () => {
        if (!controller) send(example);
      };
      return button;
    })
  );
}

function resize() {
  const input = $("input");
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
}

$("composer").addEventListener("submit", (event) => {
  event.preventDefault();
  if (controller) {
    controller.abort();
    return;
  }
  const text = $("input").value.trim();
  if (!text) return;
  $("input").value = "";
  resize();
  send(text);
});

$("input").addEventListener("input", resize);
$("input").addEventListener("keydown", (event) => {
  // isComposing keeps Vietnamese input methods from sending too early
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    if (!controller) $("composer").requestSubmit();
  }
});

document.querySelectorAll("[data-mode]").forEach((button) => {
  button.onclick = () => showMode(button.dataset.mode);
});

$("new-chat").onclick = () => {
  controller?.abort();
  controller = null;
  history = [];
  $("log").replaceChildren();
  $("empty").hidden = false;
  setBusy(false);
};

async function checkHealth() {
  const status = $("status");
  try {
    const health = await (await fetch("/api/health")).json();
    status.textContent = health.ollama
      ? `${health.model} ready, ${health.chunks} knowledge chunks`
      : "Ollama is not running";
    status.classList.toggle("bad", !health.ollama);
  } catch {
    status.textContent = "Server is not reachable";
    status.classList.add("bad");
  }
}

showMode("chat");
checkHealth();