window.AppExport = (() => {
  function downloadCSV(filters) {
    const query = window.AppAPI.buildQuery({ ...filters, format: "csv" });
    window.location.href = `/api/reports/export${query}`;
  }

  function downloadJSON(filters) {
    const query = window.AppAPI.buildQuery({ ...filters, format: "json" });
    fetch(`/api/reports/export${query}`)
      .then((res) => res.blob())
      .then((blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "smart_crime_report.json";
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      });
  }

  function printPDFReport() {
    window.print();
  }

  return {
    downloadCSV,
    downloadJSON,
    printPDFReport,
  };
})();
