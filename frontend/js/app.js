window.AppMain = (() => {
  let activeView = "dashboard";
  let shellInitialized = false;

  function showToast(message, type = "success") {
    const container = document.getElementById("toast-container");
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3800);
  }

  async function switchView(viewName) {
    activeView = viewName;
    document.querySelectorAll(".view-section").forEach((sec) => {
      sec.classList.toggle("active", sec.id === `view-${viewName}`);
    });
    document.querySelectorAll(".menu-item-btn, .nav-quick-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.nav === viewName);
    });

    const filterBar = document.getElementById("global-filter-bar");
    const hideFiltersOn = viewName === "prediction" || viewName === "upload" || viewName === "entry";
    filterBar.classList.toggle("hidden", hideFiltersOn);
    document.body.classList.remove("mobile-menu-open");

    await renderActiveView();
  }

  async function renderActiveView() {
    const filters = window.AppFilters.getActiveFilters();
    try {
      if (activeView === "dashboard") await window.AppDashboard.render(filters);
      else if (activeView === "analytics") await window.AppAnalytics.render(filters);
      else if (activeView === "map") await window.AppMap.render(filters);
      else if (activeView === "prediction") await window.AppPrediction.render();
      else if (activeView === "entry") await window.AppEntry.render();
      else if (activeView === "upload") await window.AppUpload.render();
      else if (activeView === "reports") await window.AppReports.render(filters);
    } catch (err) {
      showToast(err.message || "Failed to load view data.", "error");
    }
  }

  function applyUserHeader(user) {
    document.getElementById("nav-user-name").textContent = user.full_name;
    document.getElementById("nav-user-role").textContent = user.role;
    document.getElementById("nav-user-avatar").textContent = window.AppAuth.getInitials(user.full_name);
    document.getElementById("dropdown-user-name").textContent = user.full_name;
    document.getElementById("dropdown-user-dept").textContent = `${user.role} · ${user.department || "Crime Analytics"}`;
  }

  async function enterApp(user) {
    document.getElementById("login-screen").classList.add("hidden");
    document.getElementById("app-shell").classList.remove("hidden");
    applyUserHeader(user);

    if (!shellInitialized) {
      shellInitialized = true;

      document.querySelectorAll("[data-nav]").forEach((el) => {
        el.addEventListener("click", (e) => {
          e.preventDefault();
          const target = el.dataset.nav;
          document.getElementById("user-dropdown").classList.add("hidden");
          switchView(target);
        });
      });

      document.getElementById("sidebar-toggle-btn").addEventListener("click", () => {
        if (window.innerWidth <= 920) {
          document.body.classList.toggle("mobile-menu-open");
        } else {
          document.body.classList.toggle("sidebar-collapsed");
        }
      });

      const userMenuBtn = document.getElementById("user-menu-btn");
      const userDropdown = document.getElementById("user-dropdown");
      userMenuBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        userDropdown.classList.toggle("hidden");
      });
      document.addEventListener("click", () => userDropdown.classList.add("hidden"));

      document.getElementById("alerts-bell-btn").addEventListener("click", () => {
        showToast("High-risk clusters detected in New Delhi, Mumbai & Bengaluru.", "success");
      });

      document.getElementById("logout-btn").addEventListener("click", () => {
        window.AppAuth.clearSession();
        document.getElementById("app-shell").classList.add("hidden");
        document.getElementById("login-screen").classList.remove("hidden");
        showToast("Signed out cleanly.", "success");
      });

      window.AppAnalytics.init();
      window.AppMap.init();
      window.AppPrediction.init();
      window.AppReports.init();
      window.AppEntry.init(async () => {
        await window.AppFilters.init(() => {
          window.AppReports.resetPage();
          renderActiveView();
        });
      });
      window.AppUpload.init(async () => {
        await window.AppFilters.init(() => {
          window.AppReports.resetPage();
          renderActiveView();
        });
        await renderActiveView();
      });
    }

    await window.AppFilters.init(() => {
      window.AppReports.resetPage();
      renderActiveView();
    });
    await switchView("dashboard");
  }

  async function bootstrap() {
    window.AppLogin.init((user) => enterApp(user));
    const existing = window.AppAuth.getUser();
    if (existing && window.AppAuth.isAuthenticated()) {
      await enterApp(existing);
    }
  }

  document.addEventListener("DOMContentLoaded", bootstrap);

  return {
    showToast,
    switchView,
  };
})();
