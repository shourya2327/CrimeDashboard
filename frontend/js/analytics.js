window.AppAnalytics = (() => {
  let currentMode = "monthly";
  let cachedData = null;

  function init() {
    document.querySelectorAll("#analytics-mode-toggle button").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#analytics-mode-toggle button").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        currentMode = btn.dataset.mode;
        if (cachedData) drawTrendMode();
      });
    });
  }

  function drawTrendMode() {
    const titleEl = document.getElementById("analytics-main-title");
    const trends = cachedData.trends || {};

    if (currentMode === "yearly") {
      titleEl.textContent = "Yearly Crime Totals & Clearance Rate";
      const yearly = trends.yearly || [];
      window.AppCharts.renderBarChart(
        "analytics-trend-chart",
        yearly.map((y) => String(y.year)),
        [
          {
            label: "Total Crimes",
            data: yearly.map((y) => y.crime_count),
            backgroundColor: "#39C779",
          },
        ]
      );
    } else if (currentMode === "seasonal") {
      titleEl.textContent = "Average Monthly Seasonality Pattern";
      const seasonal = trends.seasonal_months || [];
      window.AppCharts.renderLineChart(
        "analytics-trend-chart",
        seasonal.map((s) => s.label),
        [
          {
            label: "Avg Cases per Record",
            data: seasonal.map((s) => s.avg_crime_count),
            color: "#20CFAF",
            fillColor: "rgba(32, 207, 175, 0.16)",
          },
        ]
      );
    } else {
      titleEl.textContent = "Monthly Crime Trajectory";
      const monthly = trends.monthly || [];
      window.AppCharts.renderLineChart(
        "analytics-trend-chart",
        monthly.map((m) => m.label),
        [
          {
            label: "Monthly Crime Count",
            data: monthly.map((m) => m.crime_count),
            color: "#20CFAF",
            fillColor: "rgba(32, 207, 175, 0.16)",
          },
        ]
      );
    }
  }

  async function render(filters) {
    cachedData = await window.AppAPI.getAnalytics(filters);
    drawTrendMode();

    const states = cachedData.categories?.states || [];
    const maxStateVal = states.length ? states[0].total_crimes : 1;
    const rankList = document.getElementById("state-ranking-list");
    rankList.innerHTML = states.slice(0, 8).map((s) => {
      const pct = Math.round((s.total_crimes / maxStateVal) * 100);
      return `
        <div class="ranking-row">
          <div class="ranking-meta">
            <span><strong>${s.state}</strong> (${s.cities} cities)</span>
            <span style="color:var(--accent-teal);">${s.total_crimes.toLocaleString()} (${s.share_pct}%)</span>
          </div>
          <div class="ranking-bar-bg">
            <div class="ranking-bar-fill" style="width:${pct}%"></div>
          </div>
        </div>
      `;
    }).join("") || `<p style="color:var(--text-muted);">No state data for current filters.</p>`;

    const cats = cachedData.categories?.categories || [];
    window.AppCharts.renderBarChart(
      "analytics-category-bar",
      cats.map((c) => c.category),
      [
        {
          label: "Total Cases",
          data: cats.map((c) => c.total_crimes),
          backgroundColor: "#20CFAF",
        },
      ]
    );

    const sevs = cachedData.categories?.severities || [];
    window.AppCharts.renderDoughnutChart(
      "analytics-severity-chart",
      sevs.map((s) => s.severity),
      sevs.map((s) => s.total_crimes)
    );
  }

  return { init, render };
})();
