// ============================================================
//   SMART JOB SYSTEM — Central API Management & Theme Engine (api.js)
//   File: assets/js/api.js
// ============================================================

const BASE_URL = window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost"
  ? "http://127.0.0.1:8000"
  : "https://smartjob-backend-zeua.onrender.com";

// ── 1. THEME MANAGEMENT (DARK / LIGHT MODE) ──
function initTheme() {
  const saved = localStorage.getItem("smartjob_theme") || "light";
  document.documentElement.setAttribute("data-theme", saved);
  updateThemeIcons(saved);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme") || "light";
  const next = current === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  localStorage.setItem("smartjob_theme", next);
  updateThemeIcons(next);
}

function updateThemeIcons(theme) {
  document.querySelectorAll(".theme-toggle-btn").forEach(btn => {
    btn.innerHTML = theme === "dark" ? "☀️" : "🌙";
    btn.title = theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode";
  });
}

// Auto-run on script execution
initTheme();
window.addEventListener("DOMContentLoaded", initTheme);

// ── 2. AUTH HELPERS ──────────────────────────
function getToken()  { return localStorage.getItem("token"); }
function getRole()   { return localStorage.getItem("role");  }
function getName()   { return localStorage.getItem("name");  }
function getEmail()  { return localStorage.getItem("email"); }
function getUserId() { return localStorage.getItem("userId");}

function saveAuth(data) {
  if (data.token)  localStorage.setItem("token",  data.token);
  if (data.role)   localStorage.setItem("role",   data.role);
  if (data.name)   localStorage.setItem("name",   data.name);
  if (data.id)     localStorage.setItem("userId", data.id);
}

function clearAuth() {
  localStorage.removeItem("token");
  localStorage.removeItem("role");
  localStorage.removeItem("name");
  localStorage.removeItem("userId");
  localStorage.removeItem("email");
}

// ── 3. CORE ASYNC REQUEST WRAPPER ────────────
async function request(endpoint, method = "GET", body = null) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const options = { method, headers };
  if (body) options.body = JSON.stringify(body);

  try {
    const res = await fetch(BASE_URL + endpoint, options);
    const data = await res.json().catch(() => ({}));
    return { ok: res.ok, status: res.status, data };
  } catch (err) {
    console.warn("Backend not reachable:", err.message);
    return { ok: false, status: 0, data: { detail: err.message } };
  }
}

// ── 4. API MODULES ───────────────────────────
const AuthAPI = {
  register: (name, email, password, role) =>
    request("/api/auth/register", "POST", { name, email, password, role }),

  login: (email, password) =>
    request("/api/auth/login", "POST", { email, password }),
};

const StudentAPI = {
  getProfile: () =>
    request("/api/student/profile"),

  updateProfile: (profileData) =>
    request("/api/student/profile", "PUT", profileData),

  getSkills: () =>
    request("/api/student/skills"),

  updateSkills: (skills, bio = null, location = null) =>
    request("/api/student/skills", "PUT", { skills, bio, location }),

  getRecommendedJobs: () =>
    request("/api/student/jobs/recommended"),

  applyToJob: (jobId) =>
    request(`/api/student/jobs/${jobId}/apply`, "POST"),

  getApplications: () =>
    request("/api/student/applications"),
};

const JobAPI = {
  getRecommended: () =>
    request("/api/student/jobs/recommended"),

  applyToJob: (jobId) =>
    request(`/api/student/jobs/${jobId}/apply`, "POST"),
};

const RecruiterAPI = {
  postJob: (jobData) =>
    request("/api/recruiter/jobs", "POST", jobData),

  getMyJobs: () =>
    request("/api/recruiter/jobs"),

  updateJob: (jobId, data) =>
    request(`/api/recruiter/jobs/${jobId}`, "PUT", data),

  deleteJob: (jobId) =>
    request(`/api/recruiter/jobs/${jobId}`, "DELETE"),

  getApplicants: (jobId) =>
    request(`/api/recruiter/jobs/${jobId}/applicants`),

  updateApplicationStatus: (appId, status) =>
    request(`/api/recruiter/applications/${appId}/status`, "PUT", { status }),
};

const AdminAPI = {
  getAllUsers: () =>
    request("/api/admin/users"),

  deleteUser: (userId) =>
    request(`/api/admin/users/${userId}`, "DELETE"),

  getAllJobs: () =>
    request("/api/admin/jobs"),

  deleteJob: (jobId) =>
    request(`/api/admin/jobs/${jobId}`, "DELETE"),
};

// ── 5. UI HELPERS ────────────────────────────
function renderMatchBar(percentage) {
  const p = percentage || 0;
  const cls = p >= 75 ? "match-high"
            : p >= 40 ? "match-medium"
            :           "match-low";
  return `
    <div style="margin: 12px 0 6px;">
      <div style="display:flex; justify-content:space-between; font-size:0.8rem; font-weight:700; color:var(--text-muted); margin-bottom:6px;">
        <span>AI Match Score</span>
        <span style="color:var(--accent);">${p}%</span>
      </div>
      <div style="height:7px; background:var(--border); border-radius:999px; overflow:hidden;">
        <div class="match-bar-fill" style="height:100%; width:0%; background:linear-gradient(90deg, var(--accent), #38bdf8, #10b981); border-radius:999px; transition:width 0.8s cubic-bezier(0.16,1,0.3,1);" data-target="${p}"></div>
      </div>
    </div>`;
}

function animateMatchBars() {
  document.querySelectorAll(".match-bar-fill[data-target]").forEach(el => {
    const target = el.getAttribute("data-target");
    setTimeout(() => { el.style.width = target + "%"; }, 100);
  });
}

function requireAuth(expectedRole) {
  const token = getToken();
  const role  = getRole();

  if (!token) {
    window.location.href = "../index.html";
    return false;
  }

  if (expectedRole && role !== expectedRole) {
    alert("Access denied! You are not authorized to view this page.");
    window.location.href = "../index.html";
    return false;
  }
  return true;
}

function setNavbarUser() {
  const name = getName() || "User";
  const initials = name.split(" ").map(n => n[0]).join("").toUpperCase().slice(0, 2);

  const avatarEl = document.getElementById("nav-avatar");
  const nameEl   = document.getElementById("nav-name");

  if (avatarEl) avatarEl.textContent = initials;
  if (nameEl)   nameEl.textContent   = name;
}

function logout() {
  clearAuth();
  window.location.href = "../index.html";
}

function showFormAlert(elementId, message, type = "info") {
  const el = document.getElementById(elementId);
  if (!el) return;

  const typeMap = {
    "success": "alert-success",
    "error":   "alert-error",
    "info":    "alert-info",
    "warning": "alert-warning"
  };

  el.className = `alert-box ${typeMap[type] || "alert-info"}`;
  el.textContent = message;
  el.style.display = "flex";

  setTimeout(() => { el.style.display = "none"; }, 5000);
}

function formatDate(dateStr) {
  if (!dateStr) return "—";
  const date = new Date(dateStr);
  return date.toLocaleDateString("en-IN", {
    day:   "2-digit",
    month: "short",
    year:  "numeric"
  });
}