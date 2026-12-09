window.AppValidation = (() => {
  function isValidEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(email || "").trim());
  }

  function validateAuthForm({ mode, fullName, email, password }) {
    if (mode === "register" && String(fullName || "").trim().length < 2) {
      return "Please enter your full name (at least 2 characters).";
    }
    if (!isValidEmail(email)) {
      return "Please enter a valid email address.";
    }
    if (String(password || "").length < 6) {
      return "Password must be at least 6 characters long.";
    }
    return null;
  }

  function validatePredictionInput({ state, city, year, month, category }) {
    if (!state || !city || !category) {
      return "Please select State, City, and Crime Category.";
    }
    const y = Number(year);
    const m = Number(month);
    if (Number.isNaN(y) || y < 2020 || y > 2035) {
      return "Target year must be between 2020 and 2035.";
    }
    if (Number.isNaN(m) || m < 1 || m > 12) {
      return "Target month must be between 1 and 12.";
    }
    return null;
  }

  function parseAndValidateCSVPreview(text) {
    const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0);
    if (lines.length < 2) {
      return { valid: false, error: "CSV must include a header row and at least one data row." };
    }
    const headers = lines[0].split(",").map((h) => h.trim().toLowerCase());
    const required = ["state", "city", "category", "crime_count"];
    const missing = required.filter((col) => !headers.includes(col));
    if (missing.length > 0) {
      return {
        valid: false,
        error: `Missing required CSV columns: ${missing.join(", ")}`,
      };
    }

    const previewRows = lines.slice(1, 7).map((line) => line.split(",").map((cell) => cell.trim()));
    return {
      valid: true,
      headers,
      previewRows,
      totalRows: lines.length - 1,
    };
  }

  return {
    isValidEmail,
    validateAuthForm,
    validatePredictionInput,
    parseAndValidateCSVPreview,
  };
})();
