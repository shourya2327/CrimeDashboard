window.AppUpload = (() => {
  let pendingFile = null;

  function handleSelectedFile(file) {
    if (!file || !file.name.toLowerCase().endsWith(".csv")) {
      window.AppMain.showToast("Please select a valid .csv file.", "error");
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const check = window.AppValidation.parseAndValidateCSVPreview(String(reader.result || ""));
      if (!check.valid) {
        window.AppMain.showToast(check.error, "error");
        return;
      }
      pendingFile = file;
      const previewBox = document.getElementById("csv-preview-box");
      const previewTitle = document.getElementById("csv-preview-title");
      const table = document.getElementById("csv-preview-table");

      previewTitle.textContent = `${file.name} (${check.totalRows} rows ready)`;
      table.innerHTML = `
        <thead>
          <tr>${check.headers.map((h) => `<th>${h}</th>`).join("")}</tr>
        </thead>
        <tbody>
          ${check.previewRows
            .map((row) => `<tr>${row.map((cell) => `<td>${cell}</td>`).join("")}</tr>`)
            .join("")}
        </tbody>
      `;
      previewBox.classList.remove("hidden");
    };
    reader.readAsText(file);
  }

  async function loadLogs() {
    const res = await window.AppAPI.getUploadLogs();
    const tbody = document.getElementById("upload-logs-tbody");
    const logs = res.logs || [];
    tbody.innerHTML = logs.length
      ? logs
          .map(
            (l) => `
          <tr>
            <td><strong>${l.filename}</strong></td>
            <td>${l.uploaded_by}</td>
            <td>${l.rows_imported}</td>
            <td><span class="risk-pill risk-low">${l.status}</span></td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="4" style="text-align:center; color:var(--text-muted);">No CSV uploads yet. Seed dataset active.</td></tr>`;
  }

  function init(onUploadDone) {
    const dropzone = document.getElementById("csv-dropzone");
    const fileInput = document.getElementById("csv-file-input");
    const browseBtn = document.getElementById("browse-csv-btn");
    const confirmBtn = document.getElementById("confirm-upload-btn");

    browseBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      fileInput.click();
    });

    dropzone.addEventListener("click", () => fileInput.click());

    fileInput.addEventListener("change", () => {
      if (fileInput.files?.[0]) handleSelectedFile(fileInput.files[0]);
    });

    dropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropzone.classList.add("drag-over");
    });

    dropzone.addEventListener("dragleave", () => dropzone.classList.remove("drag-over"));

    dropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzone.classList.remove("drag-over");
      if (e.dataTransfer.files?.[0]) handleSelectedFile(e.dataTransfer.files[0]);
    });

    confirmBtn.addEventListener("click", async () => {
      if (!pendingFile) return;
      confirmBtn.disabled = true;
      confirmBtn.textContent = "Importing & Retraining...";
      try {
        const fd = new FormData();
        fd.append("file", pendingFile);
        const res = await window.AppAPI.uploadCSV(fd);
        window.AppMain.showToast(res.message, "success");
        pendingFile = null;
        document.getElementById("csv-preview-box").classList.add("hidden");
        await loadLogs();
        if (onUploadDone) await onUploadDone();
      } catch (err) {
        window.AppMain.showToast(err.message || "CSV upload failed.", "error");
      } finally {
        confirmBtn.disabled = false;
        confirmBtn.textContent = "Import & Retrain ML";
      }
    });
  }

  async function render() {
    await loadLogs();
  }

  return { init, render };
})();

window.AppEntry = (() => {
  function populateDatalists() {
    const options = window.AppFilters.getOptions();
    const fill = (id, items) => {
      const el = document.getElementById(id);
      if (!el) return;
      el.innerHTML = (items || []).map((val) => `<option value="${val}"></option>`).join("");
    };
    fill("entry-state-list", options.states);
    fill("entry-city-list", options.cities);
    fill("entry-category-list", options.categories);
  }

  async function loadRecentEntries() {
    const res = await window.AppAPI.getRecords({ page: 1, page_size: 12 });
    const tbody = document.getElementById("entry-recent-tbody");
    const items = res.items || [];
    tbody.innerHTML = items.length
      ? items
          .map(
            (r) => `
          <tr>
            <td>${r.incident_date}</td>
            <td><strong>${r.city}</strong><br><small style="color:var(--text-muted);">${r.state}</small></td>
            <td>${r.category}</td>
            <td><strong>${r.crime_count}</strong></td>
            <td style="font-size:0.76rem; color:var(--text-muted);">${Number(r.latitude).toFixed(2)}, ${Number(r.longitude).toFixed(2)}</td>
            <td><span class="risk-pill risk-${String(r.severity || "medium").toLowerCase()}">${r.severity}</span></td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="6" style="text-align:center; color:var(--text-muted);">No records found.</td></tr>`;
  }

  function init(onEntrySaved) {
    const dateInput = document.getElementById("entry-date");
    if (dateInput && !dateInput.value) {
      dateInput.value = new Date().toISOString().slice(0, 10);
    }

    const form = document.getElementById("crime-entry-form");
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const state = document.getElementById("entry-state").value.trim();
      const city = document.getElementById("entry-city").value.trim();
      const category = document.getElementById("entry-category").value.trim();
      const crimeCount = Number(document.getElementById("entry-count").value);
      const incidentDate = document.getElementById("entry-date").value;
      const severity = document.getElementById("entry-severity").value;
      const clearanceRate = Number(document.getElementById("entry-clearance").value || 62.5);
      const status = document.getElementById("entry-status").value;
      const latRaw = document.getElementById("entry-lat").value.trim();
      const lonRaw = document.getElementById("entry-lon").value.trim();

      if (state.length < 2 || city.length < 2 || category.length < 2) {
        window.AppMain.showToast("Please enter valid State, City, and Crime Category.", "error");
        return;
      }
      if (Number.isNaN(crimeCount) || crimeCount < 1) {
        window.AppMain.showToast("Crime count must be at least 1.", "error");
        return;
      }

      const btn = document.getElementById("save-entry-btn");
      btn.disabled = true;
      btn.textContent = "Saving & Updating Model...";

      try {
        const payload = {
          state,
          city,
          category,
          crime_count: crimeCount,
          incident_date: incidentDate || undefined,
          severity: severity || undefined,
          clearance_rate: clearanceRate,
          status,
          latitude: latRaw !== "" ? Number(latRaw) : null,
          longitude: lonRaw !== "" ? Number(lonRaw) : null,
        };
        const res = await window.AppAPI.createRecord(payload);
        window.AppMain.showToast(res.message, "success");
        document.getElementById("entry-lat").value = "";
        document.getElementById("entry-lon").value = "";
        if (onEntrySaved) await onEntrySaved();
        populateDatalists();
        await loadRecentEntries();
      } catch (err) {
        window.AppMain.showToast(err.message || "Failed to save crime entry.", "error");
      } finally {
        btn.disabled = false;
        btn.textContent = "Save Crime Entry";
      }
    });
  }

  async function render() {
    populateDatalists();
    await loadRecentEntries();
  }

  return { init, render };
})();
