const form = document.getElementById("cropForm");
const resultBox = document.getElementById("result");
const errorBox = document.getElementById("error");
const submitBtn = document.getElementById("submitBtn");

// Load sample crop values
document.getElementById("sampleBtn").addEventListener("click", () => {
  const sample = {
    N: 90,
    P: 42,
    K: 43,
    temperature: 20.8,
    humidity: 82,
    ph: 6.5,
    rainfall: 202.9
  };

  Object.entries(sample).forEach(([key, value]) => {
    document.getElementById(key).value = value;
  });
});

// Handle crop prediction
form.addEventListener("submit", async (event) => {
  event.preventDefault();

  resultBox.classList.add("d-none");
  errorBox.classList.add("d-none");

  if (!form.reportValidity()) return;

  const payload = {};

  new FormData(form).forEach((value, key) => {
    payload[key] = Number(value);
  });

  submitBtn.disabled = true;
  submitBtn.textContent = "Analyzing field data...";

  try {
    const response = await fetch("/api/predict", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });

    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Prediction request failed.");
    }

    resultBox.innerHTML = `
      <div class="small fw-bold text-success mb-1">
        RECOMMENDED CROP
      </div>
      <div class="crop-result">
        ${escapeHtml(data.predicted_crop)}
      </div>
      <p class="mb-0 mt-2">
        ${escapeHtml(data.message)}
      </p>
    `;

    resultBox.classList.remove("d-none");

    await loadHistory();

  } catch (error) {
    errorBox.textContent = error.message;
    errorBox.classList.remove("d-none");

  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Get crop recommendation";
  }
});

// Prevent HTML injection
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, char => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;"
  }[char]));
}

// Check API and model status
async function checkHealth() {
  const status = document.getElementById("healthStatus");

  try {
    const response = await fetch("/api/health");
    const data = await response.json();

    status.textContent = data.model_ready
      ? `● API online · Model ready · PostgreSQL ${data.database_connected ? "connected" : "disconnected"}`
      : `● API online · Model not trained yet · PostgreSQL ${data.database_connected ? "connected" : "disconnected"}`;

    status.className = data.model_ready
      ? "mb-0 text-success"
      : "mb-0 text-warning";

  } catch {
    status.textContent = "API unavailable. Start the FastAPI server.";
    status.className = "mb-0 text-danger";
  }
}

// Format timestamps in Indian Standard Time
function formatIndianTime(timestamp) {
  if (!timestamp) return "Date unavailable";

  // Handle timestamps that include a timezone or UTC marker.
  // If the backend returns a timezone-naive ISO timestamp,
  // treat it as UTC.
  let normalizedTimestamp = timestamp;

  if (
    typeof timestamp === "string" &&
    !/(Z|[+-]\d{2}:\d{2})$/i.test(timestamp)
  ) {
    normalizedTimestamp = timestamp.replace(" ", "T") + "Z";
  }

  const date = new Date(normalizedTimestamp);

  if (Number.isNaN(date.getTime())) {
    return "Invalid date";
  }

  return date.toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: true
  });
}

// Load prediction history
async function loadHistory() {
  const body = document.getElementById("historyBody");

  try {
    const response = await fetch("/api/history?limit=100&offset=0");

    if (!response.ok) {
      throw new Error("Could not load history");
    }

    const rows = await response.json();

    if (!rows.length) {
      body.innerHTML = `
        <tr>
          <td colspan="6" class="text-secondary">
            No recommendations yet.
          </td>
        </tr>
      `;
      return;
    }

    body.innerHTML = rows.map(row => `
      <tr>
        <td>${escapeHtml(formatIndianTime(row.created_at))}</td>
        <td>${row.nitrogen}</td>
        <td>${row.phosphorus}</td>
        <td>${row.potassium}</td>
        <td>${row.temperature}</td>
        <td class="fw-bold text-success text-capitalize">
          ${escapeHtml(row.predicted_crop)}
        </td>
      </tr>
    `).join("");

  } catch (error) {
    body.innerHTML = `
      <tr>
        <td colspan="6" class="text-danger">
          ${escapeHtml(error.message)}
        </td>
      </tr>
    `;
  }
}

// Load model evaluation metrics
async function loadMetrics() {
  const target = document.getElementById("metrics");

  target.textContent = "Loading metrics...";

  try {
    const response = await fetch("/api/metrics");
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.detail || "Metrics unavailable");
    }

    const entries = Object.entries(data.metrics || {});

    target.innerHTML = `
      <p class="small text-secondary">
        Main API model:
        <strong>${escapeHtml(data.model_name)}</strong>
        · ${data.dataset_rows_after_cleaning} cleaned rows
        · ${data.number_of_classes} classes
        · ${escapeHtml(data.split)}
      </p>

      <div class="table-responsive">
        <table class="table table-sm">
          <thead>
            <tr>
              <th>Model</th>
              <th>Accuracy</th>
              <th>Precision</th>
              <th>Recall</th>
              <th>F1</th>
            </tr>
          </thead>
          <tbody>
            ${entries.map(([name, m]) => `
              <tr>
                <td>${escapeHtml(name)}</td>
                <td>${m.accuracy}</td>
                <td>${m.precision_weighted}</td>
                <td>${m.recall_weighted}</td>
                <td>${m.f1_weighted}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;

  } catch (error) {
    target.textContent = error.message;
  }
}

// Event listeners
document.getElementById("refreshHistory")
  .addEventListener("click", loadHistory);

document.getElementById("loadMetrics")
  .addEventListener("click", loadMetrics);

// Initial loading
checkHealth();
loadHistory();
