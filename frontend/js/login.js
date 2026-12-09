window.AppLogin = (() => {
  let mode = "signin";
  let selectedRole = "Analyst";

  function init(onLoginSuccess) {
    const tabSignin = document.getElementById("tab-signin");
    const tabRegister = document.getElementById("tab-register");
    const registerFields = document.getElementById("register-only-fields");
    const heading = document.getElementById("auth-heading");
    const subtext = document.getElementById("auth-subtext");
    const submitBtn = document.getElementById("auth-submit-btn");
    const errorBox = document.getElementById("auth-error-box");
    const form = document.getElementById("auth-form");
    const passwordInput = document.getElementById("auth-password");
    const togglePassBtn = document.getElementById("toggle-password-btn");

    function setMode(nextMode) {
      mode = nextMode;
      errorBox.classList.add("hidden");
      if (mode === "register") {
        tabRegister.classList.add("active");
        tabSignin.classList.remove("active");
        registerFields.classList.remove("hidden");
        heading.textContent = "Create Command Account";
        subtext.textContent = "Register as Citizen, Police, Analyst, or Administrator.";
        submitBtn.textContent = "Create Account";
      } else {
        tabSignin.classList.add("active");
        tabRegister.classList.remove("active");
        registerFields.classList.add("hidden");
        heading.textContent = "Welcome Back";
        subtext.textContent = "Sign in to access the crime analytics dashboard and forecasting workspace.";
        submitBtn.textContent = "Sign In to Dashboard";
      }
    }

    tabSignin.addEventListener("click", () => setMode("signin"));
    tabRegister.addEventListener("click", () => setMode("register"));

    togglePassBtn.addEventListener("click", () => {
      const isHidden = passwordInput.type === "password";
      passwordInput.type = isHidden ? "text" : "password";
      togglePassBtn.textContent = isHidden ? "Hide" : "Show";
    });

    document.querySelectorAll("#role-selector .role-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        document.querySelectorAll("#role-selector .role-chip").forEach((c) => c.classList.remove("active"));
        chip.classList.add("active");
        selectedRole = chip.dataset.role;
      });
    });

    document.querySelectorAll(".demo-fill-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        setMode("signin");
        document.getElementById("auth-email").value = btn.dataset.email;
        document.getElementById("auth-password").value = btn.dataset.pass;
        selectedRole = btn.dataset.role;
        document.querySelectorAll("#role-selector .role-chip").forEach((c) => {
          c.classList.toggle("active", c.dataset.role === selectedRole);
        });
        form.requestSubmit();
      });
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      errorBox.classList.add("hidden");

      const fullName = document.getElementById("auth-fullname").value.trim();
      const department = document.getElementById("auth-department").value.trim() || "Crime Analytics Division";
      const email = document.getElementById("auth-email").value.trim();
      const password = passwordInput.value;

      const validationErr = window.AppValidation.validateAuthForm({ mode, fullName, email, password });
      if (validationErr) {
        errorBox.textContent = validationErr;
        errorBox.classList.remove("hidden");
        return;
      }

      submitBtn.disabled = true;
      submitBtn.textContent = mode === "register" ? "Creating Account..." : "Signing In...";

      try {
        const res =
          mode === "register"
            ? await window.AppAPI.register({ full_name: fullName, email, password, role: selectedRole, department })
            : await window.AppAPI.login({ email, password, role: selectedRole });

        window.AppAuth.saveSession(res.token, res.user);
        onLoginSuccess(res.user);
      } catch (err) {
        errorBox.textContent = err.message || "Authentication failed.";
        errorBox.classList.remove("hidden");
      } finally {
        submitBtn.disabled = false;
        setMode(mode);
      }
    });
  }

  return { init };
})();
