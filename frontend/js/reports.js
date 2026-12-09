window.AppReports = (() => {
  let page = 1;
  const pageSize = 15;
  let totalRows = 0;

  function init() {
    document.getElementById("export-csv-btn").addEventListener("click", () => {
      window.AppExport.downloadCSV(window.AppFilters.getActiveFilters());
    });
    document.getElementById("export-json-btn").addEventListener("click", () => {
      window.AppExport.downloadJSON(window.AppFilters.getActiveFilters());
    });
    document.getElementById("export-print-btn").addEventListener("click", () => {
      window.AppExport.printPDFReport();
    });

    document.getElementById("rep-prev-btn").addEventListener("click", () => {
      if (page > 1) {
        page -= 1;
        render(window.AppFilters.getActiveFilters());
      }
    });
    document.getElementById("rep-next-btn").addEventListener("click", () => {
      if (page * pageSize < totalRows) {
        page += 1;
        render(window.AppFilters.getActiveFilters());
      }
    });
  }

  function resetPage() {
    page = 1;
  }

  async function render(filters) {
    const [dashData, recData] = await Promise.all([
      window.AppAPI.getDashboard(filters),
      window.AppAPI.getRecords({ ...filters, page, page_size: pageSize }),
    ]);

    const summary = dashData.summary || {};
    document.getElementById("rep-total-cases").textContent = (summary.total_crimes || 0).toLocaleString();
    document.getElementById("rep-total-rows").textContent = (recData.total || 0).toLocaleString();
    document.getElementById("rep-clearance").textContent = `${summary.avg_clearance ?? 0}%`;
    document.getElementById("rep-top-cat").textContent = summary.top_category || "N/A";

    totalRows = recData.total || 0;
    const totalPages = Math.max(1, Math.ceil(totalRows / pageSize));
    document.getElementById("reports-page-info").textContent = `Page ${page} of ${totalPages} (${totalRows.toLocaleString()} records)`;

    const tbody = document.getElementById("reports-tbody");
    const items = recData.items || [];
    tbody.innerHTML = items.length
      ? items
          .map(
            (r) => `
          <tr>
            <td>#${r.id}</td>
            <td>${r.incident_date}</td>
            <td>${r.state}</td>
            <td><strong>${r.city}</strong></td>
            <td>${r.category}</td>
            <td><strong>${r.crime_count}</strong></td>
            <td><span class="risk-pill risk-${String(r.severity || "medium").toLowerCase()}">${r.severity}</span></td>
            <td>${r.clearance_rate}%</td>
            <td>${r.status}</td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="9" style="text-align:center; color:var(--text-muted);">No matching crime records found.</td></tr>`;
  }

  return { init, render, resetPage };
})();
