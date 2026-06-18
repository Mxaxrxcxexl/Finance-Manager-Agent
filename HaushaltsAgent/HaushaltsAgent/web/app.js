/* Finance Manager Dashboard - Frontend-Logik
 *
 * Laedt Daten ueber die lokale JSON-API (/api/...) und rendert die Tabs
 * Uebersicht, Verlauf, Abos & Vertraege, Buchungen und MyFinances. Der
 * "Aktualisieren"-Button stoesst die komplette Pipeline (Import,
 * Kategorisierung, Abo-Erkennung) an, ohne die Seite neu zu laden.
 */

const RHYTHM_LABELS = {
  weekly: "wöchentlich",
  biweekly: "zweiwöchentlich",
  monthly: "monatlich",
  quarterly: "vierteljährlich",
  yearly: "jährlich",
};

const state = {
  categories: [],
  categoryColors: {},
  categoryIcons: {},
  history: null,
  selectedMonth: null,
  selectedYear: null,
  selectedAccount: "",
  txFilters: { search: "", category: "", month: "" },
  txOffset: 0,
  txLimit: 50,
  txTotal: 0,
  charts: {},
  empfehlungenLoaded: false,
  aiAvailable: null,
  chatHistory: [],
};

const fmtCurrency = new Intl.NumberFormat("de-DE", { style: "currency", currency: "EUR" });
const fmtDate = new Intl.NumberFormat; // placeholder, real formatting below

function formatMoney(value) {
  return fmtCurrency.format(value || 0);
}

function formatDate(iso) {
  if (!iso) return "";
  const [y, m, d] = iso.split("-");
  return `${d}.${m}.${y}`;
}

function monthLabel(ym) {
  const [y, m] = ym.split("-");
  const names = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"];
  return `${names[parseInt(m, 10) - 1]} ${y}`;
}

function accountLabel(account) {
  if (!account) return "Unbekanntes Konto";
  const clean = account.replace(/\s+/g, "");
  if (clean.length > 6) {
    return `Konto •••${clean.slice(-4)}`;
  }
  return account;
}

// Liefert den account-Query-Parameter (inkl. führendem "&"), falls ein
// Konto ausgewählt ist, sonst einen leeren String.
function accountQuery() {
  return state.selectedAccount ? `&account=${encodeURIComponent(state.selectedAccount)}` : "";
}

async function api(path, options) {
  const res = await fetch(path, options);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API-Fehler ${res.status}: ${text}`);
  }
  return res.json();
}

// ---------------------------------------------------------------------------
// Tabs
// ---------------------------------------------------------------------------

function setupTabs() {
  const buttons = document.querySelectorAll(".tab-btn");
  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      buttons.forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`tab-${btn.dataset.tab}`).classList.add("active");
    });
  });
}

// ---------------------------------------------------------------------------
// Theme
// ---------------------------------------------------------------------------

function setupTheme() {
  const toggle = document.getElementById("theme-toggle");
  const saved = localStorage.getItem("haushaltsagent-theme");
  if (saved === "dark") {
    document.documentElement.setAttribute("data-theme", "dark");
    toggle.textContent = "☀️";
  }
  toggle.addEventListener("click", () => {
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    if (isDark) {
      document.documentElement.removeAttribute("data-theme");
      toggle.textContent = "🌙";
      localStorage.setItem("haushaltsagent-theme", "light");
    } else {
      document.documentElement.setAttribute("data-theme", "dark");
      toggle.textContent = "☀️";
      localStorage.setItem("haushaltsagent-theme", "dark");
    }
    // Charts neu zeichnen, damit Farben/Gitterlinien zum Theme passen.
    renderOverview();
    renderHistory();
    updateMyFinancesTotals();
  });
}

// ---------------------------------------------------------------------------
// Letzte Aktualisierung
// ---------------------------------------------------------------------------

function renderMeta(meta) {
  const el = document.getElementById("last-updated");
  if (!meta || !meta.last_updated) {
    el.textContent = "Noch nicht aktualisiert";
    return;
  }
  const d = new Date(meta.last_updated);
  el.textContent = `Letzte Aktualisierung: ${d.toLocaleDateString("de-DE")} ${d.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" })}`;
}

// ---------------------------------------------------------------------------
// Refresh
// ---------------------------------------------------------------------------

function setupRefresh() {
  const btn = document.getElementById("refresh-btn");
  const spinner = document.getElementById("refresh-spinner");
  const label = document.getElementById("refresh-label");

  btn.addEventListener("click", async () => {
    btn.disabled = true;
    spinner.hidden = false;
    label.textContent = "Aktualisiere…";
    try {
      const meta = await api("/api/refresh", { method: "POST" });
      renderMeta(meta);
      await loadAccounts();
      await loadAll();
    } catch (err) {
      alert(`Aktualisierung fehlgeschlagen: ${err.message}`);
    } finally {
      btn.disabled = false;
      spinner.hidden = true;
      label.textContent = "Aktualisieren";
    }
  });
}

// ---------------------------------------------------------------------------
// Kategorien
// ---------------------------------------------------------------------------

async function loadCategories() {
  const data = await api("/api/categories");
  state.categories = data.categories || [];
  state.categoryColors = {};
  state.categoryIcons = {};
  state.categoryDescriptions = {};
  state.categories.forEach((c) => {
    state.categoryColors[c.name] = c.color || "#64748b";
    state.categoryIcons[c.name] = c.icon || "📦";
    state.categoryDescriptions[c.name] = c.description || "";
  });

  const txCategorySelect = document.getElementById("tx-category");
  txCategorySelect.innerHTML = '<option value="">Alle Kategorien</option>';
  state.categories
    .filter((c) => c.type !== "income")
    .forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c.name;
      opt.textContent = `${categoryIcon(c.name)} ${c.name}`;
      txCategorySelect.appendChild(opt);
    });
}

function categoryColor(name) {
  return state.categoryColors[name] || "#64748b";
}

function categoryIcon(name) {
  return state.categoryIcons[name] || "📦";
}

function categoryDescription(name) {
  return state.categoryDescriptions[name] || "";
}

// ---------------------------------------------------------------------------
// Konten
// ---------------------------------------------------------------------------

async function loadAccounts() {
  const data = await api("/api/accounts");
  const accounts = data.accounts || [];

  const select = document.getElementById("account-select");
  select.innerHTML = "";

  const allOpt = document.createElement("option");
  allOpt.value = "";
  allOpt.textContent = "Alle Konten";
  select.appendChild(allOpt);

  accounts.forEach((a) => {
    const opt = document.createElement("option");
    opt.value = a.account;
    opt.textContent = accountLabel(a.account);
    select.appendChild(opt);
  });

  if (!accounts.some((a) => a.account === state.selectedAccount)) {
    state.selectedAccount = "";
  }
  select.value = state.selectedAccount;

  select.onchange = async () => {
    state.selectedAccount = select.value;
    await loadAll();
  };
}

// ---------------------------------------------------------------------------
// Übersicht
// ---------------------------------------------------------------------------

async function populateMonthSelector() {
  const select = document.getElementById("overview-month");
  const currentMonth = new Date().toISOString().slice(0, 7);
  const months = (state.history?.monthly || [])
    .map((m) => m.month)
    .filter((m) => m !== currentMonth);
  select.innerHTML = "";

  const currentOpt = document.createElement("option");
  currentOpt.value = "current";
  currentOpt.textContent = "Aktuell";
  select.appendChild(currentOpt);

  months
    .slice()
    .reverse()
    .forEach((m) => {
      const opt = document.createElement("option");
      opt.value = m;
      opt.textContent = monthLabel(m);
      select.appendChild(opt);
    });

  if (!state.selectedMonth || (state.selectedMonth !== "current" && !months.includes(state.selectedMonth))) {
    state.selectedMonth = "current";
  }
  select.value = state.selectedMonth;
  select.onchange = () => {
    state.selectedMonth = select.value;
    renderOverview();
  };
}

async function renderOverview() {
  const month = state.selectedMonth;
  if (!month) return;
  const data = await api(`/api/overview?month=${encodeURIComponent(month)}${accountQuery()}`);

  document.getElementById("kpi-income-label").textContent = "Einnahmen";
  document.getElementById("kpi-expenses-label").textContent = "Ausgaben";
  document.getElementById("kpi-balance-label").textContent = "Saldo";
  document.getElementById("kpi-count-label").textContent = "Buchungen";

  document.getElementById("kpi-income").textContent = formatMoney(data.income);
  document.getElementById("kpi-expenses").textContent = formatMoney(data.expenses);

  renderCategoryBreakdown("kpi-income-breakdown", data.income_categories, "amount", "Keine Einnahmen in diesem Monat.");
  renderCategoryBreakdown(
    "kpi-expenses-breakdown",
    (data.categories || []).filter((c) => c.spent > 0),
    "spent",
    "Keine Ausgaben in diesem Monat."
  );

  const balanceEl = document.getElementById("kpi-balance");
  const balanceSub = document.getElementById("kpi-balance-sub");
  if (data.balance_available) {
    balanceEl.textContent = formatMoney(data.balance);
    balanceEl.className = "kpi-value " + (data.balance >= 0 ? "income" : "expense");
    if (balanceSub) balanceSub.textContent = `Stand: ${formatDate(data.balance_as_of)}`;
  } else {
    balanceEl.textContent = "–";
    balanceEl.className = "kpi-value";
    if (balanceSub) {
      balanceSub.textContent = state.selectedAccount
        ? "Bitte Kontostand eingeben"
        : "Bitte je Konto Kontostand eingeben";
    }
  }
  document.getElementById("kpi-count").textContent = data.transaction_count;

  renderDonutChart(data.categories);
  renderBudgetList(data.categories);
  renderTopExpenses(data.top_expenses);

  await renderBalanceForm();
}

// Rendert eine kompakte Liste "Kategorie -> Betrag" innerhalb einer
// klickbaren KPI-Karte (Einnahmen/Ausgaben, Reiter Übersicht).
function renderCategoryBreakdown(containerId, items, amountField, emptyMessage) {
  const container = document.getElementById(containerId);
  if (!container) return;
  if (!items || items.length === 0) {
    container.innerHTML = `<div class="kpi-breakdown-empty">${escapeHtml(emptyMessage)}</div>`;
    return;
  }
  container.innerHTML = items
    .map(
      (c) => `
        <div class="kpi-breakdown-row">
          <span class="category-pill"><span class="category-icon">${categoryIcon(c.name)}</span>${escapeHtml(c.name)}</span>
          <span>${formatMoney(c[amountField])}</span>
        </div>`
    )
    .join("");
}

// Macht die Einnahmen-/Ausgaben-KPI-Karten anklickbar: ein Klick blendet die
// Kategorie-Aufschlüsselung ein bzw. aus.
function setupKpiToggles() {
  const incomeCard = document.getElementById("kpi-income-card");
  const expensesCard = document.getElementById("kpi-expenses-card");
  if (incomeCard) {
    incomeCard.addEventListener("click", () => {
      const el = document.getElementById("kpi-income-breakdown");
      if (el) el.hidden = !el.hidden;
    });
  }
  if (expensesCard) {
    expensesCard.addEventListener("click", () => {
      const el = document.getElementById("kpi-expenses-breakdown");
      if (el) el.hidden = !el.hidden;
    });
  }
}

// ---------------------------------------------------------------------------
// Kontostand
// ---------------------------------------------------------------------------

function setupBalanceForm() {
  const btn = document.getElementById("balance-save-btn");
  if (!btn) return;
  btn.addEventListener("click", async () => {
    if (!state.selectedAccount) return;
    const balanceInput = document.getElementById("balance-input");
    const dateInput = document.getElementById("balance-date-input");
    const balance = balanceInput.value;
    const asOf = dateInput.value;
    if (balance === "" || !asOf) {
      alert("Bitte Kontostand und Stichtag angeben.");
      return;
    }
    await api("/api/balance", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        account: state.selectedAccount,
        balance: parseFloat(balance),
        as_of_date: asOf,
      }),
    });
    await renderOverview();
  });
}

async function renderBalanceForm() {
  const form = document.getElementById("balance-form");
  if (!form) return;

  if (!state.selectedAccount) {
    form.hidden = true;
    return;
  }
  form.hidden = false;

  const cfg = await api(`/api/balance?account=${encodeURIComponent(state.selectedAccount)}`);
  const balanceInput = document.getElementById("balance-input");
  const dateInput = document.getElementById("balance-date-input");
  if (document.activeElement !== balanceInput) {
    balanceInput.value = cfg.balance != null ? cfg.balance : "";
  }
  if (document.activeElement !== dateInput) {
    dateInput.value = cfg.as_of_date || "";
  }
}

function renderDonutChart(categories) {
  const withSpend = categories.filter((c) => c.spent > 0);
  const ctx = document.getElementById("chart-donut");
  const labels = withSpend.map((c) => c.name);
  const values = withSpend.map((c) => c.spent);
  const colors = withSpend.map((c) => categoryColor(c.name));

  if (state.charts.donut) state.charts.donut.destroy();

  if (withSpend.length === 0) {
    ctx.getContext("2d").clearRect(0, 0, ctx.width, ctx.height);
    return;
  }

  state.charts.donut = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [{ data: values, backgroundColor: colors, borderWidth: 1 }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "right", labels: { color: getTextColor() } },
        tooltip: {
          callbacks: {
            label: (item) => `${item.label}: ${formatMoney(item.raw)}`,
            afterLabel: (item) => {
              const desc = categoryDescription(item.label);
              if (!desc) return undefined;
              // Lange Beschreibungen fuer die Tooltip-Anzeige umbrechen.
              const words = desc.split(" ");
              const lines = [];
              let line = "";
              words.forEach((word) => {
                if ((line + " " + word).trim().length > 40) {
                  lines.push(line.trim());
                  line = word;
                } else {
                  line = `${line} ${word}`.trim();
                }
              });
              if (line) lines.push(line);
              return lines;
            },
          },
        },
      },
    },
  });
}

// Rendert die Budget-Fortschritt-Liste. Statt fester Werte aus einer
// Konfigurationsdatei kann der Nutzer das Monatsbudget je Kategorie direkt
// hier eintragen - die Eingabe wird per Debounce automatisch gespeichert
// (POST /api/user-budgets) und der Fortschrittsbalken sofort aktualisiert.
function renderBudgetList(categories) {
  const container = document.getElementById("budget-list");
  container.innerHTML = "";

  if (!categories || categories.length === 0) {
    container.innerHTML = '<div class="empty-state">Keine Kategorien vorhanden.</div>';
    return;
  }

  // Kategorien mit Ausgaben zuerst, danach alphabetisch - so bleibt die
  // Reihenfolge nachvollziehbar, auch wenn neue Kategorien ohne Budget/Ausgaben
  // dazukommen.
  const sorted = categories.slice().sort((a, b) => {
    if (a.spent !== b.spent) return b.spent - a.spent;
    return a.name.localeCompare(b.name, "de");
  });

  sorted.forEach((c) => {
    const wrap = document.createElement("div");
    wrap.className = "budget-item";

    const labelRow = document.createElement("div");
    labelRow.className = "budget-item-label";

    const left = document.createElement("span");
    left.className = "category-pill";
    left.innerHTML = `<span class="category-icon">${categoryIcon(c.name)}</span>${escapeHtml(c.name)}`;
    const desc = categoryDescription(c.name);
    if (desc) left.title = desc;

    const right = document.createElement("span");
    right.className = "budget-item-amounts";

    const spentSpan = document.createElement("span");
    spentSpan.className = "budget-spent";
    spentSpan.textContent = formatMoney(c.spent);

    const sep = document.createElement("span");
    sep.className = "budget-sep";
    sep.textContent = "/";

    const input = document.createElement("input");
    input.type = "number";
    input.className = "budget-input";
    input.min = "0";
    input.step = "1";
    input.placeholder = "Budget";
    input.title = `Eigenes Monatsbudget für ${c.name} festlegen`;
    if (c.budget > 0) input.value = c.budget;

    right.appendChild(spentSpan);
    right.appendChild(sep);
    right.appendChild(input);
    right.appendChild(document.createTextNode("€"));

    labelRow.appendChild(left);
    labelRow.appendChild(right);

    const track = document.createElement("div");
    track.className = "budget-bar";
    const fill = document.createElement("div");
    fill.className = "budget-bar-fill";
    track.appendChild(fill);

    const updateBar = (budget) => {
      const pct = budget > 0 ? (c.spent / budget) * 100 : 0;
      fill.style.width = `${Math.min(100, pct)}%`;
      fill.classList.toggle("over", budget > 0 && c.spent > budget);
    };
    updateBar(c.budget);

    let saveTimer;
    input.addEventListener("input", () => {
      const value = parseFloat(input.value.replace(",", ".")) || 0;
      updateBar(value);
      clearTimeout(saveTimer);
      saveTimer = setTimeout(async () => {
        try {
          await api("/api/user-budgets", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ category: c.name, amount: value }),
          });
        } catch (err) {
          console.error(err);
        }
      }, 600);
    });

    wrap.appendChild(labelRow);
    wrap.appendChild(track);
    container.appendChild(wrap);
  });
}

function renderTopExpenses(items) {
  const tbody = document.querySelector("#top-expenses-table tbody");
  tbody.innerHTML = "";
  if (!items || items.length === 0) {
    tbody.innerHTML = '<tr><td colspan="4" class="empty-state">Keine Ausgaben in diesem Monat.</td></tr>';
    return;
  }
  items.forEach((tx) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${formatDate(tx.date)}</td>
      <td>${escapeHtml(tx.payee)}</td>
      <td><span class="category-pill"><span class="category-icon">${categoryIcon(tx.category)}</span>${escapeHtml(tx.category)}</span></td>
      <td class="num amount-negative">${formatMoney(tx.amount)}</td>
    `;
    tbody.appendChild(tr);
  });
}

// ---------------------------------------------------------------------------
// Verlauf
// ---------------------------------------------------------------------------

function getTextColor() {
  return document.documentElement.getAttribute("data-theme") === "dark" ? "#e7e9ee" : "#1f2330";
}

function getGridColor() {
  return document.documentElement.getAttribute("data-theme") === "dark" ? "#323748" : "#e2e4e9";
}

async function renderHistory() {
  const history = state.history;
  if (!history) return;
  const monthly = history.monthly;

  // Linienchart: Einnahmen / Ausgaben / Saldo ueber alle Monate.
  const ctxLine = document.getElementById("chart-history");
  if (state.charts.history) state.charts.history.destroy();
  state.charts.history = new Chart(ctxLine, {
    type: "line",
    data: {
      labels: monthly.map((m) => monthLabel(m.month)),
      datasets: [
        {
          label: "Einnahmen",
          data: monthly.map((m) => m.income),
          borderColor: "#16a34a",
          backgroundColor: "transparent",
          tension: 0.25,
        },
        {
          label: "Ausgaben",
          data: monthly.map((m) => m.expenses),
          borderColor: "#dc2626",
          backgroundColor: "transparent",
          tension: 0.25,
        },
        {
          label: "Saldo",
          data: monthly.map((m) => m.balance),
          borderColor: "#4f46e5",
          backgroundColor: "transparent",
          borderDash: [4, 4],
          tension: 0.25,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { labels: { color: getTextColor() } },
        tooltip: { callbacks: { label: (item) => `${item.dataset.label}: ${formatMoney(item.raw)}` } },
      },
      scales: {
        x: { ticks: { color: getTextColor() }, grid: { color: getGridColor() } },
        y: { ticks: { color: getTextColor(), callback: (v) => formatMoney(v) }, grid: { color: getGridColor() } },
      },
    },
  });

  // Jahresvergleich: Ausgaben pro Kalendermonat, eine Linie pro Jahr.
  const years = {};
  monthly.forEach((m) => {
    const [y, mo] = m.month.split("-");
    years[y] = years[y] || new Array(12).fill(null);
    years[y][parseInt(mo, 10) - 1] = m.expenses;
  });
  const monthNames = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"];
  const palette = ["#4f46e5", "#16a34a", "#f59e0b", "#dc2626", "#0ea5e9", "#a855f7"];

  const ctxYear = document.getElementById("chart-yearcompare");
  if (state.charts.yearcompare) state.charts.yearcompare.destroy();
  state.charts.yearcompare = new Chart(ctxYear, {
    type: "line",
    data: {
      labels: monthNames,
      datasets: Object.keys(years)
        .sort()
        .map((y, i) => ({
          label: y,
          data: years[y],
          borderColor: palette[i % palette.length],
          backgroundColor: "transparent",
          spanGaps: true,
          tension: 0.25,
        })),
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { labels: { color: getTextColor() } },
        tooltip: { callbacks: { label: (item) => `${item.dataset.label}: ${formatMoney(item.raw)}` } },
      },
      scales: {
        x: { ticks: { color: getTextColor() }, grid: { color: getGridColor() } },
        y: { ticks: { color: getTextColor(), callback: (v) => formatMoney(v) }, grid: { color: getGridColor() } },
      },
    },
  });

  await populateYearSelector(years);
  await renderCalendar();
}

async function populateYearSelector(years) {
  const select = document.getElementById("calendar-year");
  const yearKeys = Object.keys(years).sort();
  if (yearKeys.length === 0) {
    yearKeys.push(String(new Date().getFullYear()));
  }
  select.innerHTML = "";
  yearKeys.forEach((y) => {
    const opt = document.createElement("option");
    opt.value = y;
    opt.textContent = y;
    select.appendChild(opt);
  });
  if (!state.selectedYear || !yearKeys.includes(state.selectedYear)) {
    state.selectedYear = yearKeys[yearKeys.length - 1];
  }
  select.value = state.selectedYear;
  select.onchange = () => {
    state.selectedYear = select.value;
    renderCalendar();
  };
}

async function renderCalendar() {
  const year = state.selectedYear;
  if (!year) return;
  const data = await api(`/api/calendar?year=${encodeURIComponent(year)}${accountQuery()}`);
  const days = data.days || {};

  const values = Object.values(days);
  const max = values.length ? Math.max(...values) : 0;

  const container = document.getElementById("calendar-heatmap");
  container.innerHTML = "";

  const start = new Date(`${year}-01-01T00:00:00`);
  const end = new Date(`${year}-12-31T00:00:00`);

  for (let d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
    const iso = d.toISOString().slice(0, 10);
    const value = days[iso] || 0;
    const level = levelForValue(value, max);
    const cell = document.createElement("div");
    cell.className = `cal-day lvl-${level}`;
    cell.title = `${formatDate(iso)}: ${formatMoney(value)}`;
    container.appendChild(cell);
  }
}

function levelForValue(value, max) {
  if (!max || value <= 0) return 0;
  const ratio = value / max;
  if (ratio > 0.75) return 4;
  if (ratio > 0.5) return 3;
  if (ratio > 0.25) return 2;
  return 1;
}

// ---------------------------------------------------------------------------
// Abos & Verträge
// ---------------------------------------------------------------------------

async function renderAbos() {
  const data = await api(`/api/abos?${state.selectedAccount ? `account=${encodeURIComponent(state.selectedAccount)}` : ""}`);
  const abos = data.abos || [];
  document.getElementById("abo-total").textContent = formatMoney(data.total_monthly_cost || 0);

  const tbody = document.querySelector("#abos-table tbody");
  tbody.innerHTML = "";

  if (abos.length === 0) {
    tbody.innerHTML = '<tr><td colspan="9" class="empty-state">Keine wiederkehrenden Buchungen erkannt.</td></tr>';
  } else {
    abos.forEach((abo) => {
      const tr = document.createElement("tr");
      const isManual = !!abo.manual;

      const tdName = document.createElement("td");
      tdName.textContent = abo.display_name;

      const tdCategory = document.createElement("td");
      tdCategory.innerHTML = `<span class="category-pill"><span class="category-icon">${categoryIcon(abo.category)}</span>${escapeHtml(abo.category)}</span>`;

      const tdRhythm = document.createElement("td");
      tdRhythm.textContent = RHYTHM_LABELS[abo.rhythm] || abo.rhythm;

      const tdAmount = document.createElement("td");
      tdAmount.className = "num amount-negative";
      tdAmount.textContent = formatMoney(abo.amount);

      const tdLast = document.createElement("td");
      tdLast.textContent = formatDate(abo.last_date) || "–";

      const tdNext = document.createElement("td");
      tdNext.textContent = formatDate(abo.next_expected_date) || "–";

      const tdFlag = document.createElement("td");
      tdFlag.className = "checkbox-cell";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = !!abo.kuendigen;
      checkbox.addEventListener("change", async () => {
        if (isManual) {
          await api("/api/abos/manual/update", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ id: abo.id, kuendigen: checkbox.checked }),
          });
        } else {
          await api("/api/abos/flag", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ payee_normalized: abo.payee_normalized, kuendigen: checkbox.checked }),
          });
        }
      });
      tdFlag.appendChild(checkbox);

      const tdNote = document.createElement("td");
      const noteInput = document.createElement("input");
      noteInput.type = "text";
      noteInput.className = "note-input";
      noteInput.value = abo.note || "";
      noteInput.placeholder = "Notiz…";
      let noteTimeout;
      noteInput.addEventListener("input", () => {
        clearTimeout(noteTimeout);
        noteTimeout = setTimeout(async () => {
          if (isManual) {
            await api("/api/abos/manual/update", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ id: abo.id, note: noteInput.value }),
            });
          } else {
            await api("/api/abos/flag", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ payee_normalized: abo.payee_normalized, note: noteInput.value }),
            });
          }
        }, 600);
      });
      tdNote.appendChild(noteInput);

      const tdAction = document.createElement("td");
      tdAction.className = "action-cell";
      if (isManual) {
        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "icon-btn abo-delete-btn";
        delBtn.title = "Eintrag löschen";
        delBtn.textContent = "🗑";
        delBtn.addEventListener("click", async () => {
          await api("/api/abos/manual/delete", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ id: abo.id }),
          });
          renderAbos();
        });
        tdAction.appendChild(delBtn);
      }

      tr.appendChild(tdName);
      tr.appendChild(tdCategory);
      tr.appendChild(tdRhythm);
      tr.appendChild(tdAmount);
      tr.appendChild(tdLast);
      tr.appendChild(tdNext);
      tr.appendChild(tdFlag);
      tr.appendChild(tdNote);
      tr.appendChild(tdAction);
      tbody.appendChild(tr);
    });
  }

  renderManualAboAdd();
}

// Zeigt unterhalb der Abo-Tabelle einen "+"-Button an, ueber den der Nutzer
// manuell weitere Abos/Vertraege erfassen kann (z.B. Bargeld-Vertraege, die
// nicht automatisch aus den Kontoauszuegen erkannt werden konnten). Nach dem
// Speichern eines Eintrags wird die Tabelle neu gerendert und der "+"-Button
// erscheint erneut, damit mehrere Eintraege hintereinander angelegt werden
// koennen.
function renderManualAboAdd() {
  const container = document.getElementById("abo-manual-add");
  container.innerHTML = "";

  const addBtn = document.createElement("button");
  addBtn.type = "button";
  addBtn.className = "btn btn-ghost abo-add-btn";
  addBtn.textContent = "+ Eintrag hinzufügen";
  addBtn.addEventListener("click", () => renderManualAboForm());
  container.appendChild(addBtn);
}

function renderManualAboForm() {
  const container = document.getElementById("abo-manual-add");
  container.innerHTML = "";

  const form = document.createElement("div");
  form.className = "abo-manual-form";

  const nameInput = document.createElement("input");
  nameInput.type = "text";
  nameInput.placeholder = "Name (z.B. Garage, Vereinsbeitrag)";
  nameInput.className = "abo-manual-name";

  const categorySelect = document.createElement("select");
  categorySelect.className = "abo-manual-category";
  state.categories.forEach((c) => {
    const opt = document.createElement("option");
    opt.value = c.name;
    opt.textContent = `${categoryIcon(c.name)} ${c.name}`;
    categorySelect.appendChild(opt);
  });

  const rhythmSelect = document.createElement("select");
  rhythmSelect.className = "abo-manual-rhythm";
  Object.entries(RHYTHM_LABELS).forEach(([value, label]) => {
    const opt = document.createElement("option");
    opt.value = value;
    opt.textContent = label;
    if (value === "monthly") opt.selected = true;
    rhythmSelect.appendChild(opt);
  });

  const amountInput = document.createElement("input");
  amountInput.type = "number";
  amountInput.step = "0.01";
  amountInput.min = "0";
  amountInput.placeholder = "Betrag (€)";
  amountInput.className = "abo-manual-amount";

  const noteInput = document.createElement("input");
  noteInput.type = "text";
  noteInput.placeholder = "Notiz (optional)";
  noteInput.className = "abo-manual-note";

  const saveBtn = document.createElement("button");
  saveBtn.type = "button";
  saveBtn.className = "btn btn-primary";
  saveBtn.textContent = "Speichern";

  const cancelBtn = document.createElement("button");
  cancelBtn.type = "button";
  cancelBtn.className = "btn btn-ghost";
  cancelBtn.textContent = "Abbrechen";

  const errorEl = document.createElement("div");
  errorEl.className = "abo-manual-error";

  saveBtn.addEventListener("click", async () => {
    const display_name = nameInput.value.trim();
    const amount = parseFloat(amountInput.value);
    if (!display_name) {
      errorEl.textContent = "Bitte einen Namen angeben.";
      return;
    }
    if (!amountInput.value || Number.isNaN(amount) || amount <= 0) {
      errorEl.textContent = "Bitte einen gueltigen Betrag angeben.";
      return;
    }
    errorEl.textContent = "";
    const result = await api("/api/abos/manual", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        display_name,
        category: categorySelect.value,
        rhythm: rhythmSelect.value,
        amount,
        note: noteInput.value.trim(),
      }),
    });
    if (result && result.error) {
      errorEl.textContent = result.error;
      return;
    }
    await renderAbos();
  });

  cancelBtn.addEventListener("click", () => renderManualAboAdd());

  form.appendChild(nameInput);
  form.appendChild(categorySelect);
  form.appendChild(rhythmSelect);
  form.appendChild(amountInput);
  form.appendChild(noteInput);
  form.appendChild(saveBtn);
  form.appendChild(cancelBtn);
  form.appendChild(errorEl);
  container.appendChild(form);
}

// ---------------------------------------------------------------------------
// Buchungen
// ---------------------------------------------------------------------------

function setupTransactionFilters() {
  const search = document.getElementById("tx-search");
  const category = document.getElementById("tx-category");
  const month = document.getElementById("tx-month");

  let searchTimeout;
  search.addEventListener("input", () => {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(() => {
      state.txFilters.search = search.value.trim();
      state.txOffset = 0;
      renderTransactions();
    }, 300);
  });

  category.addEventListener("change", () => {
    state.txFilters.category = category.value;
    state.txOffset = 0;
    renderTransactions();
  });

  month.addEventListener("change", () => {
    state.txFilters.month = month.value;
    state.txOffset = 0;
    renderTransactions();
  });

  document.getElementById("tx-prev").addEventListener("click", () => {
    if (state.txOffset - state.txLimit >= 0) {
      state.txOffset -= state.txLimit;
      renderTransactions();
    }
  });
  document.getElementById("tx-next").addEventListener("click", () => {
    if (state.txOffset + state.txLimit < state.txTotal) {
      state.txOffset += state.txLimit;
      renderTransactions();
    }
  });
}

function populateTxMonthSelector() {
  const select = document.getElementById("tx-month");
  const months = (state.history?.monthly || []).map((m) => m.month);
  select.innerHTML = '<option value="">Alle Monate</option>';
  months
    .slice()
    .reverse()
    .forEach((m) => {
      const opt = document.createElement("option");
      opt.value = m;
      opt.textContent = monthLabel(m);
      select.appendChild(opt);
    });
}

async function renderTransactions() {
  const params = new URLSearchParams({
    limit: state.txLimit,
    offset: state.txOffset,
  });
  if (state.txFilters.search) params.set("search", state.txFilters.search);
  if (state.txFilters.category) params.set("category", state.txFilters.category);
  if (state.txFilters.month) params.set("month", state.txFilters.month);
  if (state.selectedAccount) params.set("account", state.selectedAccount);

  const data = await api(`/api/transactions?${params.toString()}`);
  state.txTotal = data.total;

  const tbody = document.querySelector("#tx-table tbody");
  tbody.innerHTML = "";

  if (data.transactions.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" class="empty-state">Keine Buchungen gefunden.</td></tr>';
  } else {
    data.transactions.forEach((tx) => {
      const tr = document.createElement("tr");

      const tdDate = document.createElement("td");
      tdDate.textContent = formatDate(tx.booking_date);

      const tdPayee = document.createElement("td");
      tdPayee.textContent = tx.payee || tx.payee_normalized || "";

      const tdPurpose = document.createElement("td");
      tdPurpose.textContent = (tx.purpose || tx.booking_text || "").slice(0, 80);
      tdPurpose.title = tx.purpose || "";

      const tdAmount = document.createElement("td");
      tdAmount.className = "num " + (tx.amount >= 0 ? "amount-positive" : "amount-negative");
      tdAmount.textContent = formatMoney(tx.amount);

      const tdCategory = document.createElement("td");
      const select = document.createElement("select");
      select.className = "tx-category-select";
      state.categories.forEach((c) => {
        const opt = document.createElement("option");
        opt.value = c.name;
        opt.textContent = c.name;
        if (c.name === tx.category) opt.selected = true;
        select.appendChild(opt);
      });
      select.addEventListener("change", async () => {
        await api("/api/transactions/category", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id: tx.id, category: select.value, learn: true }),
        });
      });
      tdCategory.appendChild(select);

      tr.appendChild(tdDate);
      tr.appendChild(tdPayee);
      tr.appendChild(tdPurpose);
      tr.appendChild(tdAmount);
      tr.appendChild(tdCategory);
      tbody.appendChild(tr);
    });
  }

  const from = state.txTotal === 0 ? 0 : state.txOffset + 1;
  const to = Math.min(state.txOffset + state.txLimit, state.txTotal);
  document.getElementById("tx-page-info").textContent = `${from}–${to} von ${state.txTotal}`;
  document.getElementById("tx-prev").disabled = state.txOffset === 0;
  document.getElementById("tx-next").disabled = state.txOffset + state.txLimit >= state.txTotal;
}

// ---------------------------------------------------------------------------
// MyFinances (eigene Haushaltsrechnung)
// ---------------------------------------------------------------------------

const MYFINANCES_FIELDS = {
  income: [
    { key: "gehalt", label: "Gehalt", icon: "💼" },
    { key: "nebeneinkuenfte", label: "Nebeneinkünfte", icon: "🪙" },
    { key: "sonstige_einnahmen", label: "Sonstige Einnahmen", icon: "📥" },
  ],
  expenses: [
    { key: "wohnen", label: "Wohnen & Nebenkosten", icon: "🏠" },
    { key: "lebenshaltung", label: "Lebenshaltung", icon: "🛒" },
    { key: "mobilitaet", label: "Mobilität", icon: "🚗" },
    { key: "abos_sonstiges", label: "Abos, Versicherungen & Sonstiges", icon: "🔁" },
  ],
  savings: { key: "savings", label: "Sparen & Rücklagen", icon: "💰" },
};

const MYFINANCES_INCOME_PALETTE = ["#16a34a", "#0d9488", "#65a30d"];

function buildMyFinancesField(container, key, label, icon) {
  const wrap = document.createElement("div");
  wrap.className = "myfinances-field";
  wrap.innerHTML = `
    <span class="myfinances-field-icon">${icon}</span>
    <span class="myfinances-field-label">${escapeHtml(label)}</span>
    <input type="number" step="0.01" min="0" inputmode="decimal" placeholder="0,00" id="myfinances-input-${key}">
  `;
  container.appendChild(wrap);
}

function setupMyFinances() {
  const incomeContainer = document.getElementById("myfinances-income-fields");
  const expenseContainer = document.getElementById("myfinances-expense-fields");
  const savingsContainer = document.getElementById("myfinances-savings-field");
  if (!incomeContainer || !expenseContainer || !savingsContainer) return;

  MYFINANCES_FIELDS.income.forEach((f) => buildMyFinancesField(incomeContainer, f.key, f.label, f.icon));
  MYFINANCES_FIELDS.expenses.forEach((f) => buildMyFinancesField(expenseContainer, f.key, f.label, f.icon));
  buildMyFinancesField(savingsContainer, MYFINANCES_FIELDS.savings.key, MYFINANCES_FIELDS.savings.label, MYFINANCES_FIELDS.savings.icon);

  const allKeys = [
    ...MYFINANCES_FIELDS.income.map((f) => f.key),
    ...MYFINANCES_FIELDS.expenses.map((f) => f.key),
    MYFINANCES_FIELDS.savings.key,
  ];

  let saveTimeout;
  allKeys.forEach((key) => {
    const input = document.getElementById(`myfinances-input-${key}`);
    input.addEventListener("input", () => {
      updateMyFinancesTotals();
      clearTimeout(saveTimeout);
      saveTimeout = setTimeout(saveMyFinances, 600);
    });
  });
}

function readMyFinancesValues() {
  const income = {};
  MYFINANCES_FIELDS.income.forEach((f) => {
    income[f.key] = parseFloat(document.getElementById(`myfinances-input-${f.key}`).value) || 0;
  });
  const expenses = {};
  MYFINANCES_FIELDS.expenses.forEach((f) => {
    expenses[f.key] = parseFloat(document.getElementById(`myfinances-input-${f.key}`).value) || 0;
  });
  const savings = parseFloat(document.getElementById(`myfinances-input-${MYFINANCES_FIELDS.savings.key}`).value) || 0;
  return { income, expenses, savings };
}

async function saveMyFinances() {
  const data = readMyFinancesValues();
  await api("/api/myfinances", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  const hint = document.getElementById("myfinances-saved-hint");
  if (hint) {
    const now = new Date();
    hint.textContent = `Gespeichert um ${now.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" })}`;
  }
}

function updateMyFinancesTotals() {
  const { income, expenses, savings } = readMyFinancesValues();
  const totalIncome = Object.values(income).reduce((a, b) => a + b, 0);
  const totalExpenses = Object.values(expenses).reduce((a, b) => a + b, 0);
  const rest = totalIncome - totalExpenses - savings;

  document.getElementById("myfinances-total-income").textContent = formatMoney(totalIncome);
  document.getElementById("myfinances-total-expenses").textContent = formatMoney(totalExpenses);
  document.getElementById("myfinances-total-savings").textContent = formatMoney(savings);

  const restEl = document.getElementById("myfinances-rest");
  restEl.textContent = formatMoney(rest);
  restEl.classList.remove("positive", "negative");
  restEl.classList.add(rest >= 0 ? "positive" : "negative");

  renderMyFinancesChart(income);
}

function renderMyFinancesChart(income) {
  const ctx = document.getElementById("chart-myfinances");
  if (!ctx) return;

  const entries = MYFINANCES_FIELDS.income
    .map((f) => ({ label: `${f.icon} ${f.label}`, value: income[f.key] || 0 }))
    .filter((e) => e.value > 0);

  if (state.charts.myfinances) state.charts.myfinances.destroy();

  if (entries.length === 0) {
    ctx.getContext("2d").clearRect(0, 0, ctx.width, ctx.height);
    return;
  }

  state.charts.myfinances = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: entries.map((e) => e.label),
      datasets: [
        {
          data: entries.map((e) => e.value),
          backgroundColor: MYFINANCES_INCOME_PALETTE.slice(0, entries.length),
          borderWidth: 1,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "right", labels: { color: getTextColor() } },
        tooltip: {
          callbacks: {
            label: (item) => `${item.label}: ${formatMoney(item.raw)}`,
          },
        },
      },
    },
  });
}

async function renderMyFinances() {
  const data = await api("/api/myfinances");

  MYFINANCES_FIELDS.income.forEach((f) => {
    const input = document.getElementById(`myfinances-input-${f.key}`);
    if (input && document.activeElement !== input) {
      input.value = data.income?.[f.key] || "";
    }
  });
  MYFINANCES_FIELDS.expenses.forEach((f) => {
    const input = document.getElementById(`myfinances-input-${f.key}`);
    if (input && document.activeElement !== input) {
      input.value = data.expenses?.[f.key] || "";
    }
  });
  const savingsInput = document.getElementById(`myfinances-input-${MYFINANCES_FIELDS.savings.key}`);
  if (savingsInput && document.activeElement !== savingsInput) {
    savingsInput.value = data.savings || "";
  }

  updateMyFinancesTotals();
}

// ---------------------------------------------------------------------------
// Empfehlungen (KI-Spar-Empfehlungen, Geldanlage-Infos, Chatbot)
// ---------------------------------------------------------------------------

// Schaltet die KI-abhaengigen Bereiche (Empfehlungen-Karten, Investment-Hinweis,
// Chat) je nach Verfuegbarkeit eines LLM-Providers sichtbar/unsichtbar. Die
// statischen Geldanlage-Grundlagen (education-grid) bleiben immer sichtbar.
function setEmpfehlungenAvailability(available, reason) {
  state.aiAvailable = available;

  const banner = document.getElementById("empfehlungen-unavailable");
  const bannerText = document.getElementById("empfehlungen-unavailable-text");
  if (available) {
    banner.hidden = true;
  } else {
    banner.hidden = false;
    bannerText.textContent = reason || "KI-Funktionen aktuell nicht verfügbar – bitte API-Key in der .env hinterlegen.";
  }

  const chatInput = document.getElementById("chatbot-input");
  const chatSendBtn = document.getElementById("chatbot-send-btn");
  if (chatInput && chatSendBtn) {
    chatInput.disabled = !available;
    chatSendBtn.disabled = !available;
    chatInput.placeholder = available
      ? "Frage eingeben..."
      : "Chat aktuell nicht verfügbar – bitte API-Key in der .env hinterlegen.";
  }
}

function renderRecommendationsList(recommendations) {
  const container = document.getElementById("recommendations-list");
  container.innerHTML = "";

  if (!recommendations || recommendations.length === 0) {
    container.innerHTML = '<div class="empty-state">Aktuell keine besonderen Hinweise – alles im grünen Bereich.</div>';
    return;
  }

  recommendations.forEach((rec) => {
    const card = document.createElement("div");
    card.className = "recommendation-card";
    card.innerHTML = `
      <div class="recommendation-icon">${escapeHtml(rec.icon || "💡")}</div>
      <div class="recommendation-body">
        <div class="recommendation-title">${escapeHtml(rec.title || "")}</div>
        <div class="recommendation-text">${escapeHtml(rec.text || "")}</div>
      </div>
    `;
    container.appendChild(card);
  });
}

function renderInvestmentNote(note) {
  const el = document.getElementById("investment-note");
  if (!el) return;
  if (note) {
    el.textContent = note;
    el.hidden = false;
  } else {
    el.hidden = true;
    el.textContent = "";
  }
}

function renderRecommendationsMeta(generatedAt) {
  const el = document.getElementById("recommendations-meta");
  if (!el) return;
  if (!generatedAt) {
    el.textContent = "";
    return;
  }
  const d = new Date(generatedAt);
  el.textContent = `Erstellt am ${d.toLocaleDateString("de-DE")} um ${d.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" })}`;
}

async function loadRecommendations() {
  const btn = document.getElementById("recommendations-refresh-btn");
  const spinner = document.getElementById("recommendations-spinner");
  const label = document.getElementById("recommendations-refresh-label");

  btn.disabled = true;
  spinner.hidden = false;
  label.textContent = "Wird erstellt…";

  try {
    const data = await api("/api/recommendations");
    setEmpfehlungenAvailability(!!data.available, data.reason);

    if (data.available) {
      renderRecommendationsList(data.recommendations);
      renderInvestmentNote(data.investment_note);
      renderRecommendationsMeta(data.generated_at);
    } else {
      renderRecommendationsList(null);
      document.getElementById("recommendations-list").innerHTML =
        `<div class="empty-state">${escapeHtml(data.reason || "KI-Funktionen aktuell nicht verfügbar.")}</div>`;
      renderInvestmentNote(null);
      renderRecommendationsMeta(null);
    }
  } catch (err) {
    console.error(err);
    document.getElementById("recommendations-list").innerHTML =
      `<div class="empty-state">Fehler beim Laden der Empfehlungen: ${escapeHtml(err.message)}</div>`;
  } finally {
    btn.disabled = false;
    spinner.hidden = true;
    label.textContent = "Empfehlungen aktualisieren";
  }
}

function setupRecommendations() {
  const btn = document.getElementById("recommendations-refresh-btn");
  if (!btn) return;
  btn.addEventListener("click", () => loadRecommendations());
}

// ---------------------------------------------------------------------------
// Finanz-Chatbot
// ---------------------------------------------------------------------------

function appendChatMessage(role, text) {
  const history = document.getElementById("chatbot-history");
  if (!history) return;
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble chat-${role}`;
  bubble.textContent = text;
  history.appendChild(bubble);
  history.scrollTop = history.scrollHeight;
}

function appendChatNotice(text) {
  const history = document.getElementById("chatbot-history");
  if (!history) return;
  const notice = document.createElement("div");
  notice.className = "chat-notice";
  notice.textContent = text;
  history.appendChild(notice);
  history.scrollTop = history.scrollHeight;
}

async function sendChatMessage(message) {
  appendChatMessage("user", message);

  const input = document.getElementById("chatbot-input");
  const sendBtn = document.getElementById("chatbot-send-btn");
  input.disabled = true;
  sendBtn.disabled = true;

  const thinking = document.createElement("div");
  thinking.className = "chat-bubble chat-assistant chat-thinking";
  thinking.textContent = "…";
  document.getElementById("chatbot-history").appendChild(thinking);
  thinking.scrollIntoView({ block: "nearest" });

  try {
    const data = await api("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, history: state.chatHistory }),
    });

    thinking.remove();

    if (!data.available) {
      appendChatNotice(data.reason || "KI-Funktionen aktuell nicht verfügbar – bitte API-Key in der .env hinterlegen.");
      setEmpfehlungenAvailability(false, data.reason);
      return;
    }

    appendChatMessage("assistant", data.reply);
    state.chatHistory.push({ role: "user", content: message });
    state.chatHistory.push({ role: "assistant", content: data.reply });
  } catch (err) {
    thinking.remove();
    appendChatNotice(`Fehler: ${err.message}`);
  } finally {
    if (state.aiAvailable !== false) {
      input.disabled = false;
      sendBtn.disabled = false;
    }
    input.focus();
  }
}

function setupChatbot() {
  const form = document.getElementById("chatbot-form");
  const input = document.getElementById("chatbot-input");
  if (!form || !input) return;

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const message = input.value.trim();
    if (!message) return;
    input.value = "";
    sendChatMessage(message);
  });
}

// Laedt die Empfehlungen beim ersten Wechsel auf den Empfehlungen-Tab (jede
// Generierung loest einen LLM-Aufruf aus, daher nicht automatisch beim
// Seitenaufruf, sondern erst wenn der Nutzer den Tab oeffnet).
function setupEmpfehlungenTab() {
  const btn = document.querySelector('.tab-btn[data-tab="empfehlungen"]');
  if (!btn) return;
  btn.addEventListener("click", () => {
    if (!state.empfehlungenLoaded) {
      state.empfehlungenLoaded = true;
      loadRecommendations();
    }
  });
}

// ---------------------------------------------------------------------------
// Init
// ---------------------------------------------------------------------------

function escapeHtml(str) {
  if (str == null) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function loadAll() {
  state.history = await api(`/api/history?${state.selectedAccount ? `account=${encodeURIComponent(state.selectedAccount)}` : ""}`);
  await populateMonthSelector();
  populateTxMonthSelector();
  await Promise.all([renderOverview(), renderHistory(), renderAbos(), renderTransactions()]);
}

async function init() {
  setupTabs();
  setupTheme();
  setupRefresh();
  setupTransactionFilters();
  setupBalanceForm();
  setupKpiToggles();
  setupMyFinances();
  setupRecommendations();
  setupChatbot();
  setupEmpfehlungenTab();

  await loadCategories();
  await loadAccounts();
  try {
    const meta = await api("/api/meta");
    renderMeta(meta);
  } catch (err) {
    console.error(err);
  }
  await loadAll();
  await renderMyFinances();
}

init();
