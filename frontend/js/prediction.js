window.AppPrediction = (() => {
  let initialized = false;

  function syncCitySelect(options) {
    const stateSel = document.getElementById("pred-state");
    const citySel = document.getElementById("pred-city");
    const chosenState = stateSel.value;
    const cities = options.cities_by_state[chosenState] || options.cities || [];
    citySel.innerHTML = cities.map((c) => `<option value="${c}">${c}</option>`).join("");
  }

  function populateDropdowns() {
    const options = window.AppFilters.getOptions();
    const stateSel = document.getElementById("pred-state");
    const catSel = document.getElementById("pred-category");

    stateSel.innerHTML = (options.states || []).map((s) => `<option value="${s}">${s}</option>`).join("");
    catSel.innerHTML = (options.categories || []).map((c) => `<option value="${c}">${c}</option>`).join("");
    syncCitySelect(options);

    if (!initialized) {
      stateSel.addEventListener("change", () => syncCitySelect(window.AppFilters.getOptions()));
      initialized = true;
    }
  }

  async function runPrediction() {
    const state = document.getElementById("pred-state").value;
    const city = document.getElementById("pred-city").value;
    const category = document.getElementById("pred-category").value;
    const year = Number(document.getElementById("pred-year").value);
    const month = Number(document.getElementById("pred-month").value);

    const err = window.AppValidation.validatePredictionInput({ state, city, year, month, category });
    if (err) {
      window.AppMain.showToast(err, "error");
      return;
    }

    const btn = document.getElementById("run-predict-btn");
    btn.disabled = true;
    btn.textContent = "Computing ML Forecast...";

    try {
      const res = await window.AppAPI.predictCrime({ state, city, year, month, category });
      document.getElementById("pred-out-count").textContent = `${res.predicted_count} cases`;
      document.getElementById("pred-out-risk").innerHTML = `<span class="risk-pill risk-${res.risk_level.toLowerCase()}">${res.risk_level}</span>`;
      document.getElementById("pred-out-trend").textContent = `${res.confidence}% · ${res.trend_direction} (${res.delta_pct >= 0 ? "+" : ""}${res.delta_pct}%)`;

      const m = res.model_metrics || {};
      document.getElementById("ml-metric-r2").textContent = m.r2_score ?? "--";
      document.getElementById("ml-metric-mae").textContent = m.mae ?? "--";
      document.getElementById("ml-metric-acc").textContent = m.classifier_accuracy ? `${m.classifier_accuracy}%` : "--";
      document.getElementById("ml-metric-rows").textContent = m.trained_rows ?? "--";

      const forecast = res.forecast_6m || [];
      window.AppCharts.renderLineChart(
        "pred-forecast-chart",
        forecast.map((f) => f.label),
        [
          {
            label: "Predicted Crime Volume",
            data: forecast.map((f) => f.predicted_count),
            color: "#20CFAF",
            fillColor: "rgba(32, 207, 175, 0.18)",
          },
        ]
      );

      const catOutlook = res.category_outlook || [];
      window.AppCharts.renderBarChart(
        "pred-category-chart",
        catOutlook.map((c) => c.category),
        [
          {
            label: "Predicted Cases",
            data: catOutlook.map((c) => c.predicted_count),
            backgroundColor: "#39C779",
          },
        ],
        true
      );

      document.getElementById("pred-recommendations").innerHTML = (res.recommendations || [])
        .map((rec) => `<li>${rec}</li>`)
        .join("");
    } catch (e) {
      window.AppMain.showToast(e.message || "Prediction failed.", "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Generate Prediction";
    }
  }

  function init() {
    document.getElementById("prediction-form").addEventListener("submit", (e) => {
      e.preventDefault();
      runPrediction();
    });
  }

  async function render() {
    populateDropdowns();
    await runPrediction();
  }

  return { init, render };
})();
