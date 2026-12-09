window.AppDashboard = (() => {
  function riskClass(sev) {
    const s = String(sev || "Medium").toLowerCase();
    if (s === "critical") return "risk-critical";
    if (s === "high") return "risk-high";
    if (s === "low") return "risk-low";
    return "risk-medium";
  }

  async function render(filters) {
    const data = await window.AppAPI.getDashboard(filters);
    const { summary, trends, hotspots, categories, recent_records, ml_metrics } = data;

    document.getElementById("kpi-total-crimes").textContent = summary.total_crimes.toLocaleString();
    const yoySign = summary.yoy_growth >= 0 ? "+" : "";
    document.getElementById("kpi-yoy-growth").textContent = `YoY Change: ${yoySign}${summary.yoy_growth}% · ${summary.active_cities} cities`;
    document.getElementById("kpi-clearance").textContent = `${summary.avg_clearance}%`;
    document.getElementById("kpi-records-count").textContent = `${summary.total_records.toLocaleString()} records analyzed`;
    document.getElementById("kpi-top-category").textContent = summary.top_category;
    document.getElementById("kpi-peak-month").textContent = `Peak month: ${summary.peak_month}`;
    document.getElementById("kpi-high-risk").textContent = String(summary.high_risk_cities);
    document.getElementById("kpi-top-state").textContent = `Highest state: ${summary.top_state}`;

    const scopeParts = [
      filters.state !== "All" ? filters.state : "All States",
      filters.city !== "All" ? filters.city : "All Cities",
      filters.category !== "All" ? filters.category : "All Categories",
      filters.year ? `Year ${filters.year}` : "2020–2025",
    ];
    document.getElementById("dashboard-scope-text").textContent = `Active Scope: ${scopeParts.join(" · ")}`;

    if (ml_metrics) {
      document.getElementById("sidebar-r2").textContent = ml_metrics.r2_score ?? "--";
      document.getElementById("sidebar-acc").textContent = ml_metrics.classifier_accuracy ? `${ml_metrics.classifier_accuracy}%` : "--";
    }

    const monthly = trends.monthly || [];
    window.AppCharts.renderLineChart(
      "dash-trend-chart",
      monthly.map((m) => m.label),
      [
        {
          label: "Reported Crimes",
          data: monthly.map((m) => m.crime_count),
          color: "#20CFAF",
          fillColor: "rgba(32, 207, 175, 0.16)",
        },
      ]
    );

    const catItems = categories.categories || [];
    window.AppCharts.renderDoughnutChart(
      "dash-category-chart",
      catItems.map((c) => c.category),
      catItems.map((c) => c.total_crimes)
    );

    const topCities = hotspots.slice(0, 8);
    window.AppCharts.renderBarChart(
      "dash-city-chart",
      topCities.map((h) => h.city),
      [
        {
          label: "Total Crimes",
          data: topCities.map((h) => h.total_crimes),
          backgroundColor: topCities.map((h) =>
            h.risk_level === "Critical"
              ? "#EF4444"
              : h.risk_level === "High"
              ? "#F59E0B"
              : "#39C779"
          ),
        },
      ],
      true
    );

    const tbody = document.getElementById("dash-recent-tbody");
    tbody.innerHTML = recent_records.length
      ? recent_records
          .map(
            (r) => `
          <tr>
            <td>${r.incident_date}</td>
            <td><strong>${r.city}</strong><br><small style="color:var(--text-muted);">${r.state}</small></td>
            <td>${r.category}</td>
            <td><strong>${r.crime_count}</strong></td>
            <td><span class="risk-pill ${riskClass(r.severity)}">${r.severity}</span></td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="5" style="text-align:center; color:var(--text-muted);">No matching records found.</td></tr>`;

    // Update high-risk alert count badge
    const criticalCount = hotspots.filter((h) => h.risk_level === "Critical" || h.risk_level === "High").length;
    const badgeEl = document.getElementById("alert-badge-count");
    if (badgeEl) badgeEl.textContent = String(criticalCount);
  }

  return { render };
})();
