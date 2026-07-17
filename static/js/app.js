/**
 * NutriBot — AI Nutrition Agent | app.js
 * Handles: chat, BMI, dashboard, meal plan, family profiles, dark mode
 */

/* ═══════════════════════════════════════════════════════════════
   Utility helpers
═══════════════════════════════════════════════════════════════ */
const $ = id => document.getElementById(id);
const qs = sel => document.querySelector(sel);

function showToast(msg, type = "info") {
  const el = $("toastMsg");
  const body = $("toastBody");
  if (!el || !body) return;
  body.textContent = msg;
  el.className = `toast align-items-center text-bg-${type === "error" ? "danger" : type === "success" ? "success" : "secondary"} border-0`;
  bootstrap.Toast.getOrCreateInstance(el, { delay: 3000 }).show();
}

/**
 * Convert Markdown-like text to HTML.
 * Handles: **bold**, *italic*, `code`, # headings, - lists, | tables, \n newlines
 */
function markdownToHtml(text) {
  // Escape raw HTML first to prevent XSS
  let html = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");

  // Tables: convert | header | rows |
  html = html.replace(/(\|.+\|\n)((?:\|.+\|\n?)+)/g, (match) => {
    const rows = match.trim().split("\n").filter(r => r.includes("|"));
    if (rows.length < 2) return match;
    const headers = rows[0].split("|").filter(c => c.trim()).map(c => `<th>${c.trim()}</th>`).join("");
    const bodyRows = rows.slice(2).map(r => {
      const cells = r.split("|").filter(c => c.trim() !== undefined && c !== "").map(c => `<td>${c.trim()}</td>`).join("");
      return `<tr>${cells}</tr>`;
    }).join("");
    return `<table class="msg-table"><thead><tr>${headers}</tr></thead><tbody>${bodyRows}</tbody></table>`;
  });

  // Headings
  html = html.replace(/^#{1,3}\s+(.+)$/gm, "<strong class='msg-heading'>$1</strong>");

  // Bold + italic
  html = html
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>")
    .replace(/`(.+?)`/g, "<code>$1</code>");

  // Unordered lists — convert contiguous "- item" lines to <ul>
  html = html.replace(/((?:^- .+\n?)+)/gm, (block) => {
    const items = block.trim().split("\n").map(line =>
      `<li>${line.replace(/^- /, "").trim()}</li>`
    ).join("");
    return `<ul>${items}</ul>`;
  });

  // Horizontal rules
  html = html.replace(/^---+$/gm, "<hr>");

  // Line breaks (remaining \n that are not already block elements)
  html = html.replace(/\n/g, "<br>");

  return html;
}

/* ═══════════════════════════════════════════════════════════════
   Tab navigation
═══════════════════════════════════════════════════════════════ */
document.querySelectorAll(".nav-tab-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(t => t.classList.remove("active"));
    btn.classList.add("active");
    const tab = $("tab-" + btn.dataset.tab);
    if (tab) tab.classList.add("active");
  });
});

/* ═══════════════════════════════════════════════════════════════
   Dark / light theme toggle
═══════════════════════════════════════════════════════════════ */
const themeToggle = $("themeToggle");
const themeIcon   = $("themeIcon");
const htmlEl      = document.documentElement;

function applyTheme(dark) {
  htmlEl.setAttribute("data-theme", dark ? "dark" : "light");
  if (themeIcon) themeIcon.className = dark ? "bi bi-sun-fill" : "bi bi-moon-fill";
  localStorage.setItem("nutribot-theme", dark ? "dark" : "light");
}

themeToggle?.addEventListener("click", () => {
  applyTheme(htmlEl.getAttribute("data-theme") !== "dark");
});

// Restore saved theme
applyTheme(localStorage.getItem("nutribot-theme") === "dark");

/* ═══════════════════════════════════════════════════════════════
   Health check / status indicator
═══════════════════════════════════════════════════════════════ */
async function checkHealth() {
  try {
    const res  = await fetch("/api/health");
    const data = await res.json();
    const dot  = $("statusDot");
    const lbl  = $("statusLabel");
    if (data.watsonx_configured) {
      dot.classList.add("online");
      if (lbl) lbl.textContent = "Watsonx.ai Online";
    } else {
      dot.classList.add("offline");
      if (lbl) lbl.textContent = "Demo Mode";
    }
  } catch {
    const dot = $("statusDot");
    if (dot) dot.classList.add("offline");
    const lbl = $("statusLabel");
    if (lbl) lbl.textContent = "Offline";
  }
}
checkHealth();

/* ═══════════════════════════════════════════════════════════════
   CHAT MODULE
═══════════════════════════════════════════════════════════════ */
const chatMessages = $("chatMessages");
const chatInput    = $("chatInput");
const sendBtn      = $("sendBtn");
let   isSending    = false;

// Welcome message
function showWelcome() {
  chatMessages.innerHTML = "";

  const banner = document.createElement("div");
  banner.className = "welcome-banner";
  banner.innerHTML = `
    <h5>👋 Welcome to NutriBot AI!</h5>
    <p>Your personal nutrition assistant powered by <strong>IBM Watsonx.ai</strong> (Granite Models).<br>
    Ask me anything about food, calories, meal plans, or your health goals!</p>
  `;
  chatMessages.appendChild(banner);

  appendBotMessage(
    "Hello! I'm **NutriBot** 🥗, your AI nutrition expert powered by IBM Watsonx.ai.\n\n"
    + "To give you the most personalized advice, could you share a few details?\n\n"
    + "1️⃣ **Your name & age**\n"
    + "2️⃣ **Gender** (Male / Female / Other)\n"
    + "3️⃣ **Height & Weight** (e.g., 165 cm, 65 kg)\n"
    + "4️⃣ **Activity level** (Sedentary / Light / Moderate / Active / Very Active)\n"
    + "5️⃣ **Goal** — Weight Loss / Weight Gain / Muscle Gain / Maintenance\n"
    + "6️⃣ **Diet preference** — Veg / Non-Veg / Vegan\n"
    + "7️⃣ **Any medical conditions?** (Diabetes, PCOS, Thyroid, BP, etc.)\n"
    + "8️⃣ **Any food allergies?**\n"
    + "9️⃣ **Your city / country** (for regional food recommendations)\n\n"
    + "Or just ask me anything — I'm here to help you eat better! 🌱",
    new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
  );
}

function appendUserMessage(text, time) {
  const row = document.createElement("div");
  row.className = "message-row user";
  row.innerHTML = `
    <div class="d-flex flex-column align-items-end">
      <div class="msg-bubble user">${escapeHtml(text)}</div>
      <span class="msg-time">${time}</span>
    </div>
    <div class="msg-avatar user"><i class="bi bi-person-fill"></i></div>
  `;
  chatMessages.appendChild(row);
  scrollChat();
}

function appendBotMessage(text, time, data = null) {
  const row = document.createElement("div");
  row.className = "message-row";

  // Image banner (only if image_key present and not default)
  const imgKey = data?.image_key;
  const imgBanner = imgKey && imgKey !== "healthy_plate"
    ? `<div class="msg-img-banner">
         <img src="/static/images/${imgKey}.png"
              alt="${imgKey.replace(/_/g,' ')}"
              onerror="this.parentElement.style.display='none'" />
       </div>`
    : "";

  row.innerHTML = `
    <div class="msg-avatar bot">🥗</div>
    <div class="d-flex flex-column flex-grow-1" style="min-width:0">
      ${imgBanner}
      <div class="msg-bubble bot">${markdownToHtml(text)}</div>
      ${_renderCards(data?.cards)}
      ${_renderProgressBars(data?.progress)}
      ${_renderQuickActions(data?.quick_actions)}
      <span class="msg-time">${time}</span>
    </div>
  `;
  chatMessages.appendChild(row);
  scrollChat();
}

/** Render metric cards from API response */
function _renderCards(cards) {
  if (!cards || !cards.length) return "";
  const items = cards.map(c => `
    <div class="metric-card" style="border-top: 3px solid ${c.color || '#3b82f6'}">
      <div class="metric-icon" style="color:${c.color || '#3b82f6'}">
        <i class="bi ${c.icon || 'bi-bar-chart-fill'}"></i>
      </div>
      <div class="metric-value" style="color:${c.color || '#3b82f6'}">${c.value}</div>
      <div class="metric-title">${c.title}</div>
      <div class="metric-sub">${c.subtitle || ""}</div>
    </div>
  `).join("");
  return `<div class="msg-cards">${items}</div>`;
}

/** Render macro progress bars */
function _renderProgressBars(progress) {
  if (!progress) return "";
  const p = progress.protein || 25;
  const c = progress.carbs   || 52;
  const f = progress.fat     || 23;
  return `
    <div class="msg-macros">
      <div class="macro-mini-row">
        <span class="macro-mini-label">🥩 Protein</span>
        <div class="macro-mini-track"><div class="macro-mini-fill bar-protein" style="width:${p}%"></div></div>
        <span class="macro-mini-pct">${p}%</span>
      </div>
      <div class="macro-mini-row">
        <span class="macro-mini-label">🌾 Carbs</span>
        <div class="macro-mini-track"><div class="macro-mini-fill bar-carbs" style="width:${c}%"></div></div>
        <span class="macro-mini-pct">${c}%</span>
      </div>
      <div class="macro-mini-row">
        <span class="macro-mini-label">🫒 Fat</span>
        <div class="macro-mini-track"><div class="macro-mini-fill bar-fat" style="width:${f}%"></div></div>
        <span class="macro-mini-pct">${f}%</span>
      </div>
    </div>`;
}

/** Render quick-action suggestion buttons */
function _renderQuickActions(actions) {
  if (!actions || !actions.length) return "";
  const btns = actions.map(a => `
    <button class="quick-action-btn" data-prompt="${escapeHtml(a.replace(/^[^\s]+\s/, ''))}">${a}</button>
  `).join("");
  return `<div class="msg-quick-actions">${btns}</div>`;
}

function showTyping() {
  const el = document.createElement("div");
  el.id = "typingIndicator";
  el.className = "typing-row";
  el.innerHTML = `
    <div class="msg-avatar bot">🥗</div>
    <div class="typing-bubble">
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
      <div class="typing-dot"></div>
    </div>
  `;
  chatMessages.appendChild(el);
  scrollChat();
}

function hideTyping() {
  $("typingIndicator")?.remove();
}

function scrollChat() {
  if (chatMessages) chatMessages.scrollTop = chatMessages.scrollHeight;
}

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

async function sendMessage() {
  if (!chatInput) return;
  const text = chatInput.value.trim();
  if (!text || isSending) return;

  isSending = true;
  if (sendBtn) {
    sendBtn.disabled = true;
    sendBtn.innerHTML = '<div class="spinner-sm"></div>';
  }
  chatInput.value = "";
  chatInput.style.height = "auto";

  const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  appendUserMessage(text, time);
  showTyping();

  try {
    const res  = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });
    const data = await res.json();
    hideTyping();
    appendBotMessage(data.response || "Sorry, something went wrong.", data.timestamp || time, data);
  } catch {
    hideTyping();
    appendBotMessage("⚠️ Connection error. Please check your server and try again.", time, null);
  } finally {
    isSending = false;
    if (sendBtn) {
      sendBtn.disabled = false;
      sendBtn.innerHTML = '<i class="bi bi-send-fill"></i>';
    }
    chatInput.focus();
  }
}

sendBtn?.addEventListener("click", sendMessage);

chatInput?.addEventListener("keydown", e => {
  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
    e.preventDefault();
    sendMessage();
  }
});

// Auto-resize textarea
chatInput?.addEventListener("input", () => {
  chatInput.style.height = "auto";
  chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + "px";
});

// Clear chat
$("clearChatBtn")?.addEventListener("click", async () => {
  await fetch("/api/clear", { method: "POST" });
  showWelcome();
  showToast("Chat cleared", "success");
});

// Quick prompts (sidebar buttons + mobile chips)
document.querySelectorAll(".qp-btn, .qp-chip").forEach(btn => {
  btn.addEventListener("click", () => {
    if (!chatInput) return;
    chatInput.value = btn.dataset.prompt;
    // Switch to chat tab
    qs('[data-tab="chat"]')?.click();
    sendMessage();
  });
});

// Initialize chat
showWelcome();

/* ═══════════════════════════════════════════════════════════════
   DASHBOARD MODULE
═══════════════════════════════════════════════════════════════ */
$("calcDashboard")?.addEventListener("click", async () => {
  const w  = parseFloat($("d_weight")?.value);
  const h  = parseFloat($("d_height")?.value);
  const a  = parseInt($("d_age")?.value);
  const g  = $("d_gender")?.value;
  const ac = $("d_activity")?.value;

  if (!w || !h || !a || w < 20 || h < 100 || a < 5) {
    showToast("Please fill in all fields with valid values.", "error"); return;
  }

  try {
    const res  = await fetch("/api/tdee", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ weight: w, height: h, age: a, gender: g, activity: ac }),
    });
    const d = await res.json();
    if (d.error) { showToast(d.error, "error"); return; }

    $("r_tdee").textContent = d.tdee + " kcal";
    $("r_loss").textContent = d.weight_loss + " kcal";
    $("r_gain").textContent = d.weight_gain + " kcal";
    $("r_bmr").textContent  = d.bmr + " kcal";
    $("r_protein").textContent = d.protein_g + "g";
    $("r_carbs").textContent   = d.carbs_g   + "g";
    $("r_fat").textContent     = d.fat_g     + "g";

    // Animate macro bars using real percentage values from API
    const pPct = d.protein_pct || 25;
    const cPct = d.carbs_pct   || 52;
    const fPct = d.fat_pct     || 23;
    setTimeout(() => {
      if ($("barProtein")) $("barProtein").style.width = pPct + "%";
      if ($("barCarbs"))   $("barCarbs").style.width   = cPct + "%";
      if ($("barFat"))     $("barFat").style.width     = fPct + "%";
    }, 80);

    const results = $("dashboardResults");
    if (results) {
      results.style.display = "block";
      results.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
    showToast("Nutrition targets calculated!", "success");
  } catch {
    showToast("Calculation failed. Please try again.", "error");
  }
});

// Ask AI button in dashboard
$("askAiDashboard")?.addEventListener("click", () => {
  if (!chatInput) return;
  const w  = $("d_weight")?.value  || "?";
  const h  = $("d_height")?.value  || "?";
  const a  = $("d_age")?.value     || "?";
  const g  = $("d_gender")?.value  || "unknown";
  const ac = $("d_activity")?.value || "moderate";
  const cal = $("r_tdee")?.textContent || "unknown";
  chatInput.value = `I am ${a} years old, ${g}, ${w}kg, ${h}cm, ${ac} activity level. My TDEE is ${cal}. Please create a personalized Indian diet plan for me with full meal breakdown including breakfast, snacks, lunch, and dinner with calories and macros.`;
  qs('[data-tab="chat"]')?.click();
  sendMessage();
});

/* ═══════════════════════════════════════════════════════════════
   MEAL PLAN MODULE
═══════════════════════════════════════════════════════════════ */
$("generateMealPlan")?.addEventListener("click", async () => {
  const goal = $("mp_goal")?.value;
  const cal  = parseInt($("mp_calories")?.value);
  const diet = $("mp_diet")?.value;

  if (!cal || cal < 1000 || cal > 4000) {
    showToast("Please enter calories between 1000 and 4000.", "error"); return;
  }

  const btn = $("generateMealPlan");
  btn.innerHTML = '<div class="spinner-sm"></div> Generating…';
  btn.disabled = true;

  try {
    const res  = await fetch("/api/meal-plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ goal, calories: cal, diet_type: diet }),
    });
    const d = await res.json();

    // Breakfast
    $("mc_b_name").textContent = d.breakfast.meal;
    $("mc_b_cal").textContent  = d.breakfast.calories + " kcal";

    // Morning snack (new slot)
    if ($("mc_ms_name") && d.morning_snack) {
      $("mc_ms_name").textContent = d.morning_snack.meal;
      $("mc_ms_cal").textContent  = d.morning_snack.calories + " kcal";
      const msCard = $("mc_morning_snack");
      if (msCard) msCard.style.display = "block";
    }

    // Lunch
    $("mc_l_name").textContent = d.lunch.meal;
    $("mc_l_cal").textContent  = d.lunch.calories + " kcal";

    // Evening snack
    const snackName = d.evening_snack?.meal || d.snack?.meal || "";
    const snackCal  = (d.evening_snack?.calories || d.snack?.calories || 0) + " kcal";
    $("mc_s_name").textContent = snackName;
    $("mc_s_cal").textContent  = snackCal;

    // Dinner
    $("mc_d_name").textContent = d.dinner.meal;
    $("mc_d_cal").textContent  = d.dinner.calories + " kcal";

    $("mp_total_cal").textContent = d.total_calories;
    $("mp_goal_badge").textContent = d.goal.replace(/_/g, " ");

    const tipsList = $("mp_tips");
    if (tipsList) {
      tipsList.innerHTML = "";
      (d.tips || []).forEach(t => {
        const li = document.createElement("li");
        li.textContent = t;
        tipsList.appendChild(li);
      });
    }

    const result = $("mealPlanResult");
    if (result) {
      result.style.display = "block";
      result.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
    showToast("Meal plan generated!", "success");
  } catch {
    showToast("Failed to generate meal plan.", "error");
  } finally {
    btn.innerHTML = '<i class="bi bi-magic"></i> Generate Plan';
    btn.disabled = false;
  }
});

$("askAiMealPlan")?.addEventListener("click", () => {
  if (!chatInput) return;
  const goal = $("mp_goal")?.value || "maintenance";
  const cal  = $("mp_calories")?.value || "1800";
  const diet = $("mp_diet")?.value || "indian_veg";
  chatInput.value = `Create a detailed ${cal} kcal ${goal.replace(/_/g," ")} meal plan for a ${diet.replace(/_/g," ")} diet using Indian foods. Include breakfast, mid-morning snack, lunch, evening snack, and dinner with individual calories and macros (protein/carbs/fat). Also include water intake recommendation and 5 health tips.`;
  qs('[data-tab="chat"]')?.click();
  sendMessage();
});

/* ═══════════════════════════════════════════════════════════════
   BMI CALCULATOR MODULE
═══════════════════════════════════════════════════════════════ */
$("calcBmi")?.addEventListener("click", async () => {
  const w = parseFloat($("bmi_weight")?.value);
  const h = parseFloat($("bmi_height")?.value);

  if (!w || !h || w < 20 || h < 100) {
    showToast("Please enter valid weight (≥20 kg) and height (≥100 cm).", "error"); return;
  }

  try {
    const res = await fetch("/api/bmi", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ weight: w, height: h }),
    });
    const d = await res.json();

    $("bmiValue").textContent    = d.bmi;
    $("bmiCategory").textContent = d.category;
    $("bmiCategory").style.color = d.color;
    $("bmiIdeal").textContent    = `Healthy weight range: ${d.ideal_min}–${d.ideal_max} kg`;
    $("bmiRing").style.borderColor = d.color;

    const bmiResult = $("bmiResult");
    if (bmiResult) {
      bmiResult.style.display = "block";
      bmiResult.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
    showToast("BMI calculated!", "success");
  } catch {
    showToast("BMI calculation failed.", "error");
  }
});

$("askAiBmi")?.addEventListener("click", () => {
  if (!chatInput) return;
  const bmi = $("bmiValue")?.textContent    || "unknown";
  const cat = $("bmiCategory")?.textContent || "unknown";
  const w   = $("bmi_weight")?.value        || "?";
  const h   = $("bmi_height")?.value        || "?";
  chatInput.value = `My BMI is ${bmi} (${cat}). I am ${w}kg and ${h}cm tall. What specific diet and lifestyle changes do you recommend for me? Please include Indian food suggestions, exercise tips, and a sample meal plan tailored to my BMI category.`;
  qs('[data-tab="chat"]')?.click();
  sendMessage();
});

/* ═══════════════════════════════════════════════════════════════
   FAMILY PROFILES MODULE
═══════════════════════════════════════════════════════════════ */
let familyMembers = JSON.parse(localStorage.getItem("nutribot-family") || "[]");

function renderFamilyList() {
  const container = $("familyList");
  if (!container) return;
  container.innerHTML = "";

  if (!familyMembers.length) {
    container.innerHTML = `<p class="text-muted text-center py-4"><i class="bi bi-people" style="font-size:2rem;display:block;margin-bottom:8px;"></i>No family members added yet.</p>`;
    const analyzeBtn = $("analyzeFamilyBtn");
    if (analyzeBtn) analyzeBtn.style.display = "none";
    return;
  }

  familyMembers.forEach((m, i) => {
    const card = document.createElement("div");
    card.className = "family-member-card";
    card.innerHTML = `
      <div class="fm-avatar">${m.name.charAt(0).toUpperCase()}</div>
      <div class="fm-info">
        <div class="fm-name">${escapeHtml(m.name)}</div>
        <div class="fm-meta">${m.age} yrs · ${m.gender} · ${m.weight} kg · ${m.height} cm</div>
      </div>
      <button class="fm-remove" data-idx="${i}" title="Remove"><i class="bi bi-x-lg"></i></button>
    `;
    container.appendChild(card);
  });

  document.querySelectorAll(".fm-remove").forEach(btn => {
    btn.addEventListener("click", () => {
      familyMembers.splice(parseInt(btn.dataset.idx), 1);
      saveFamilyMembers();
      renderFamilyList();
      const summary = $("familySummary");
      if (summary) summary.innerHTML = "";
      showToast("Member removed", "info");
    });
  });

  const analyzeBtn = $("analyzeFamilyBtn");
  if (analyzeBtn) analyzeBtn.style.display = "block";
}

function saveFamilyMembers() {
  localStorage.setItem("nutribot-family", JSON.stringify(familyMembers));
}

$("addFamilyMember")?.addEventListener("click", () => {
  const name   = $("fm_name")?.value.trim();
  const age    = parseInt($("fm_age")?.value);
  const gender = $("fm_gender")?.value;
  const weight = parseFloat($("fm_weight")?.value);
  const height = parseFloat($("fm_height")?.value);

  if (!name)                       { showToast("Please enter a name.", "error"); return; }
  if (!age || age < 1 || age > 100){ showToast("Enter a valid age (1–100).", "error"); return; }
  if (!weight || weight < 5)       { showToast("Enter a valid weight.", "error"); return; }
  if (!height || height < 50)      { showToast("Enter a valid height (cm).", "error"); return; }

  familyMembers.push({ name, age, gender, weight, height });
  saveFamilyMembers();
  renderFamilyList();

  // Clear inputs
  ["fm_name", "fm_age", "fm_weight", "fm_height"].forEach(id => {
    const el = $(id);
    if (el) el.value = "";
  });
  showToast(`${name} added to family!`, "success");
});

$("analyzeFamilyBtn")?.addEventListener("click", async () => {
  if (!familyMembers.length) return;

  const btn = $("analyzeFamilyBtn");
  btn.innerHTML = '<div class="spinner-sm"></div> Analyzing…';
  btn.disabled = true;

  try {
    const res  = await fetch("/api/family-profile", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ members: familyMembers }),
    });
    const data = await res.json();
    const summary = $("familySummary");
    if (!summary) return;
    summary.innerHTML = `<h6 class="panel-title mt-3 mb-3"><i class="bi bi-graph-up-arrow"></i> Family Nutrition Summary</h6>`;

    data.family_summary.forEach(m => {
      const card = document.createElement("div");
      card.className = "family-summary-card";
      card.innerHTML = `
        <div class="fsm-name">${escapeHtml(m.name)} <small class="text-muted fw-normal">(${m.age} yrs)</small></div>
        <div class="fsm-stats">
          <span class="fsm-stat">BMI <strong style="color:${m.bmi_color}">${m.bmi} — ${m.bmi_category}</strong></span>
          <span class="fsm-stat">Daily Calories <strong>${m.daily_calories} kcal</strong></span>
          <span class="fsm-stat">Protein <strong>${m.protein_g}g/day</strong></span>
        </div>
      `;
      summary.appendChild(card);
    });

    const askBtn = document.createElement("button");
    askBtn.className = "btn btn-outline-custom w-100 mt-2";
    askBtn.innerHTML = '<i class="bi bi-robot"></i> Ask AI for Family Meal Plan';
    askBtn.addEventListener("click", () => {
      if (!chatInput) return;
      const members = data.family_summary.map(m =>
        `${m.name} (${m.age} yrs, BMI ${m.bmi} — ${m.bmi_category}, needs ${m.daily_calories} kcal/day)`
      ).join("; ");
      chatInput.value = `Please create a personalized Indian healthy meal plan for my family. Members: ${members}. Each person has different nutritional needs. Provide individual meal guidance for breakfast, lunch, dinner and snacks with calorie targets for each person.`;
      qs('[data-tab="chat"]')?.click();
      sendMessage();
    });
    summary.appendChild(askBtn);

    summary.scrollIntoView({ behavior: "smooth", block: "nearest" });
    showToast("Family nutrition analysis complete!", "success");
  } catch {
    showToast("Analysis failed. Please try again.", "error");
  } finally {
    const btn = $("analyzeFamilyBtn");
    if (btn) {
      btn.innerHTML = '<i class="bi bi-graph-up-arrow"></i> Analyze Family Nutrition';
      btn.disabled = false;
    }
  }
});

// Initialize family list on page load

// ── Quick-action button delegation (dynamically rendered in bot messages) ──
document.addEventListener("click", e => {
  const btn = e.target.closest(".quick-action-btn");
  if (!btn) return;
  const prompt = btn.dataset.prompt;
  if (!prompt || !chatInput) return;
  chatInput.value = prompt;
  qs('[data-tab="chat"]')?.click();
  sendMessage();
});

renderFamilyList();
