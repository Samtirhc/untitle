(function () {
  "use strict";

  // Default publication dates for existing citation items (ISO YYYY-MM-DD)
  const DEFAULT_DATES = {
    cite1: "1993-07-01",
    cite2: "2026-09-09",
  };

  function getItemDate(item) {
    if (item.dataset.date) return item.dataset.date;
    const textEl = item.querySelector(".cite-text");
    if (textEl && DEFAULT_DATES[textEl.id]) {
      return DEFAULT_DATES[textEl.id];
    }
    const match = (textEl ? textEl.textContent : item.textContent).match(/\((\d{4})\)/);
    return match ? `${match[1]}-01-01` : "";
  }

  function injectStyles() {
    if (document.getElementById("date-filter-styles")) return;
    const style = document.createElement("style");
    style.id = "date-filter-styles";
    style.textContent = `
      .df-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 10px;
        margin: 0 0 14px;
        padding: 12px;
        background: var(--card, #1d222b);
        border: 1px solid var(--border, #2c3340);
        border-radius: 10px;
        font-size: 0.9rem;
      }
      .df-modes {
        display: inline-flex;
        border: 1px solid var(--border, #2c3340);
        border-radius: 8px;
        overflow: hidden;
      }
      .df-mode-btn {
        background: transparent;
        color: var(--muted, #9aa4b2);
        border: 0;
        padding: 6px 12px;
        cursor: pointer;
        font-size: 0.85rem;
        font-family: inherit;
        transition: background 0.15s, color 0.15s;
      }
      .df-mode-btn.active {
        background: var(--accent-soft, rgba(255, 140, 59, 0.15));
        color: var(--accent, #ff8c3b);
        font-weight: 600;
      }
      .df-inputs {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
      }
      .df-input {
        background: var(--panel, #171a21);
        color: var(--text, #e8ecf2);
        border: 1px solid var(--border, #2c3340);
        border-radius: 8px;
        padding: 6px 10px;
        font-size: 0.85rem;
        font-family: inherit;
        color-scheme: dark;
      }
      .df-input:focus {
        outline: none;
        border-color: var(--accent, #ff8c3b);
      }
      .df-sep {
        color: var(--muted, #9aa4b2);
        font-size: 0.85rem;
      }
      .df-reset-btn {
        background: transparent;
        color: var(--text, #e8ecf2);
        border: 1px solid var(--border, #2c3340);
        border-radius: 8px;
        padding: 6px 12px;
        cursor: pointer;
        font-size: 0.85rem;
        font-family: inherit;
      }
      .df-reset-btn:hover {
        border-color: var(--accent, #ff8c3b);
        color: var(--accent, #ff8c3b);
      }
      .df-status {
        margin-left: auto;
        color: var(--muted, #9aa4b2);
        font-size: 0.82rem;
      }
      .df-empty {
        padding: 14px;
        text-align: center;
        color: var(--muted, #9aa4b2);
        background: var(--card, #1d222b);
        border: 1px dashed var(--border, #2c3340);
        border-radius: 10px;
        font-size: 0.9rem;
        display: none;
      }
    `;
    document.head.appendChild(style);
  }

  function initDateFilter() {
    const firstCite = document.querySelector(".cite-item");
    if (!firstCite) return;
    const section = firstCite.closest("section");
    if (!section) return;

    injectStyles();

    const items = Array.from(section.querySelectorAll(".cite-item"));
    items.forEach((item) => {
      const d = getItemDate(item);
      if (d) item.dataset.date = d;
    });

    const bar = document.createElement("div");
    bar.className = "df-bar";
    bar.innerHTML = `
      <div class="df-modes" role="tablist" aria-label="รูปแบบการกรองวันที่">
        <button type="button" class="df-mode-btn active" data-mode="single">เลือก 1 วัน</button>
        <button type="button" class="df-mode-btn" data-mode="range">เลือกช่วงวันที่</button>
      </div>
      <div class="df-inputs">
        <input type="date" class="df-input" id="dfSingleDate" aria-label="เลือกวันที่" />
        <input type="date" class="df-input" id="dfStartDate" aria-label="วันที่เริ่มต้น" style="display:none" />
        <span class="df-sep" id="dfRangeSep" style="display:none">ถึง</span>
        <input type="date" class="df-input" id="dfEndDate" aria-label="วันที่สิ้นสุด" style="display:none" />
      </div>
      <button type="button" class="df-reset-btn" id="dfResetBtn">ล้างค่า</button>
      <span class="df-status" id="dfStatus"></span>
    `;

    const emptyMsg = document.createElement("div");
    emptyMsg.className = "df-empty";
    emptyMsg.textContent = "ไม่พบรายการอ้างอิงในช่วงวันที่ที่เลือก";

    firstCite.parentNode.insertBefore(bar, firstCite);
    section.appendChild(emptyMsg);

    let mode = "single";
    const modeBtns = bar.querySelectorAll(".df-mode-btn");
    const singleInput = bar.querySelector("#dfSingleDate");
    const startInput = bar.querySelector("#dfStartDate");
    const endInput = bar.querySelector("#dfEndDate");
    const rangeSep = bar.querySelector("#dfRangeSep");
    const resetBtn = bar.querySelector("#dfResetBtn");
    const statusEl = bar.querySelector("#dfStatus");

    function applyFilter() {
      let visibleCount = 0;
      const singleVal = singleInput.value;
      const startVal = startInput.value;
      const endVal = endInput.value;

      items.forEach((item) => {
        const d = item.dataset.date || "";
        let show = true;

        if (mode === "single" && singleVal) {
          show = d === singleVal;
        } else if (mode === "range" && (startVal || endVal)) {
          if (!d) {
            show = false;
          } else {
            if (startVal && d < startVal) show = false;
            if (endVal && d > endVal) show = false;
          }
        }

        item.style.display = show ? "" : "none";
        if (show) visibleCount++;
      });

      statusEl.textContent = `แสดง ${visibleCount} / ${items.length} รายการ`;
      emptyMsg.style.display = visibleCount === 0 ? "block" : "none";
    }

    modeBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        mode = btn.dataset.mode;
        modeBtns.forEach((b) => b.classList.toggle("active", b === btn));
        const isRange = mode === "range";
        singleInput.style.display = isRange ? "none" : "";
        startInput.style.display = isRange ? "" : "none";
        rangeSep.style.display = isRange ? "" : "none";
        endInput.style.display = isRange ? "" : "none";
        applyFilter();
      });
    });

    [singleInput, startInput, endInput].forEach((input) => {
      input.addEventListener("change", applyFilter);
    });

    resetBtn.addEventListener("click", () => {
      singleInput.value = "";
      startInput.value = "";
      endInput.value = "";
      applyFilter();
    });

    applyFilter();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initDateFilter);
  } else {
    initDateFilter();
  }
})();
