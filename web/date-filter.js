/**
 * Standalone Date Filter Module (Single Date & Date Range)
 * Hooks into renderFeed() via window.matchesDateFilter(publishedAt).
 */
(function () {
  const container = document.getElementById("date-filter-container");
  if (!container) return;

  container.innerHTML = `
    <div class="date-mode-group">
      <select id="date-filter-mode" aria-label="Date filter mode">
        <option value="all">ทุกวันที่ (All Dates)</option>
        <option value="single">เลือก 1 วัน (Single Date)</option>
        <option value="range">เลือกช่วงวันที่ (Date Range)</option>
      </select>
    </div>
    <div id="date-inputs-single" class="date-inputs hidden">
      <input type="date" id="date-single" aria-label="Select date" />
    </div>
    <div id="date-inputs-range" class="date-inputs hidden">
      <input type="date" id="date-start" aria-label="Start date" />
      <span class="date-sep">ถึง</span>
      <input type="date" id="date-end" aria-label="End date" />
    </div>
    <button type="button" id="date-reset-btn" class="date-reset-btn hidden">ล้างวันที่</button>
  `;

  const modeSel = document.getElementById("date-filter-mode");
  const singleBox = document.getElementById("date-inputs-single");
  const rangeBox = document.getElementById("date-inputs-range");
  const singleInput = document.getElementById("date-single");
  const startInput = document.getElementById("date-start");
  const endInput = document.getElementById("date-end");
  const resetBtn = document.getElementById("date-reset-btn");

  function triggerFeedUpdate() {
    if (typeof renderFeed === "function") {
      renderFeed();
    }
  }

  function updateVisibility() {
    const mode = modeSel.value;
    singleBox.classList.toggle("hidden", mode !== "single");
    rangeBox.classList.toggle("hidden", mode !== "range");
    resetBtn.classList.toggle("hidden", mode === "all");
  }

  modeSel.addEventListener("change", () => {
    updateVisibility();
    triggerFeedUpdate();
  });

  [singleInput, startInput, endInput].forEach((el) => {
    el.addEventListener("change", triggerFeedUpdate);
  });

  resetBtn.addEventListener("click", () => {
    modeSel.value = "all";
    singleInput.value = "";
    startInput.value = "";
    endInput.value = "";
    updateVisibility();
    triggerFeedUpdate();
  });

  window.matchesDateFilter = function (publishedAt) {
    const mode = modeSel.value;
    if (mode === "all") return true;
    if (!publishedAt) return false;

    // Convert ISO UTC timestamp to local YYYY-MM-DD
    const d = new Date(publishedAt);
    if (isNaN(d.getTime())) return false;
    const localDate = [
      d.getFullYear(),
      String(d.getMonth() + 1).padStart(2, "0"),
      String(d.getDate()).padStart(2, "0"),
    ].join("-");

    if (mode === "single") {
      return !singleInput.value || localDate === singleInput.value;
    }

    if (mode === "range") {
      if (startInput.value && localDate < startInput.value) return false;
      if (endInput.value && localDate > endInput.value) return false;
      return true;
    }

    return true;
  };
})();
