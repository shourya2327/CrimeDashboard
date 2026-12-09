window.AppFilters = (() => {
  let options = {
    states: [],
    cities: [],
    cities_by_state: {},
    categories: [],
    years: [],
    severities: ["Low", "Medium", "High", "Critical"],
  };

  const state = {
    state: "All",
    city: "All",
    category: "All",
    year: "",
    severity: "All",
    search: "",
  };

  let onChangeCallback = null;

  function populateSelect(selectEl, items, defaultLabel, defaultValue = "All") {
    if (!selectEl) return;
    const prev = selectEl.value;
    selectEl.innerHTML = `<option value="${defaultValue}">${defaultLabel}</option>`;
    items.forEach((item) => {
      const opt = document.createElement("option");
      opt.value = String(item);
      opt.textContent = String(item);
      selectEl.appendChild(opt);
    });
    if ([...selectEl.options].some((o) => o.value === prev)) {
      selectEl.value = prev;
    }
  }

  function updateCityDropdown() {
    const citySelect = document.getElementById("filter-city");
    const list =
      state.state !== "All" && options.cities_by_state[state.state]
        ? options.cities_by_state[state.state]
        : options.cities;
    populateSelect(citySelect, list, "All Cities", "All");
    if (!list.includes(state.city)) {
      state.city = "All";
      if (citySelect) citySelect.value = "All";
    }
  }

  async function init(onChange) {
    onChangeCallback = onChange;
    options = await window.AppAPI.getFilters();

    populateSelect(document.getElementById("filter-state"), options.states, "All States", "All");
    populateSelect(document.getElementById("filter-city"), options.cities, "All Cities", "All");
    populateSelect(document.getElementById("filter-category"), options.categories, "All Categories", "All");
    populateSelect(document.getElementById("filter-year"), options.years, "All Years", "");
    populateSelect(document.getElementById("filter-severity"), options.severities, "All Severities", "All");

    const bind = (id, key) => {
      const el = document.getElementById(id);
      if (!el) return;
      el.addEventListener("change", () => {
        state[key] = el.value;
        if (key === "state") updateCityDropdown();
        if (onChangeCallback) onChangeCallback(getActiveFilters());
      });
    };

    bind("filter-state", "state");
    bind("filter-city", "city");
    bind("filter-category", "category");
    bind("filter-year", "year");
    bind("filter-severity", "severity");

    const resetBtn = document.getElementById("reset-filters-btn");
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        state.state = "All";
        state.city = "All";
        state.category = "All";
        state.year = "";
        state.severity = "All";
        state.search = "";
        document.getElementById("filter-state").value = "All";
        updateCityDropdown();
        document.getElementById("filter-category").value = "All";
        document.getElementById("filter-year").value = "";
        document.getElementById("filter-severity").value = "All";
        const searchBox = document.getElementById("global-search-input");
        if (searchBox) searchBox.value = "";
        if (onChangeCallback) onChangeCallback(getActiveFilters());
      });
    }

    const searchInput = document.getElementById("global-search-input");
    if (searchInput) {
      searchInput.addEventListener("input", (e) => {
        const q = e.target.value.trim().toLowerCase();
        state.search = q;
        if (!q) return;
        const matchedCity = options.cities.find((c) => c.toLowerCase() === q);
        const matchedState = options.states.find((s) => s.toLowerCase() === q);
        const matchedCat = options.categories.find((c) => c.toLowerCase().includes(q));
        if (matchedCity) {
          state.city = matchedCity;
          document.getElementById("filter-city").value = matchedCity;
          if (onChangeCallback) onChangeCallback(getActiveFilters());
        } else if (matchedState) {
          state.state = matchedState;
          document.getElementById("filter-state").value = matchedState;
          updateCityDropdown();
          if (onChangeCallback) onChangeCallback(getActiveFilters());
        } else if (matchedCat && q.length >= 4) {
          state.category = matchedCat;
          document.getElementById("filter-category").value = matchedCat;
          if (onChangeCallback) onChangeCallback(getActiveFilters());
        }
      });
    }
  }

  function getActiveFilters() {
    return {
      state: state.state,
      city: state.city,
      category: state.category,
      year: state.year,
      severity: state.severity,
    };
  }

  function getOptions() {
    return options;
  }

  return {
    init,
    getActiveFilters,
    getOptions,
  };
})();
