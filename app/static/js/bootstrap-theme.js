(function () {
  var storageKey = "bs-theme";
  var mediaQuery = window.matchMedia("(prefers-color-scheme: dark)");
  var themeOptions = {
    light: { icon: "bi-sun-fill", label: "Light" },
    dark: { icon: "bi-moon-stars-fill", label: "Dark" },
    auto: { icon: "bi-circle-half", label: "Auto" },
  };

  function getStoredTheme() {
    return localStorage.getItem(storageKey) || "auto";
  }

  function resolveTheme(theme) {
    if (theme === "auto") {
      return mediaQuery.matches ? "dark" : "light";
    }
    return theme;
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-bs-theme", resolveTheme(theme));
  }

  function syncThemePicker(theme) {
    var selectElement = document.querySelector("select[data-bs-theme-value]");
    if (selectElement) {
      selectElement.value = theme;
    }

    var activeIcon = document.querySelector(".theme-icon-active");
    var activeLabel = document.querySelector(".theme-label-active");
    if (activeIcon) {
      activeIcon.className = "bi " + themeOptions[theme].icon + " theme-icon-active";
    }
    if (activeLabel) {
      activeLabel.textContent = themeOptions[theme].label;
    }

    var dropdownItems = document.querySelectorAll("[data-bs-theme-value]:not(select)");
    dropdownItems.forEach(function (item) {
      var isActive = item.getAttribute("data-bs-theme-value") === theme;
      item.classList.toggle("active", isActive);
      var checkIcon = item.querySelector(".bi-check2");
      if (checkIcon) {
        checkIcon.classList.toggle("d-none", !isActive);
      }
    });
  }

  function setTheme(theme) {
    localStorage.setItem(storageKey, theme);
    applyTheme(theme);
    syncThemePicker(theme);
  }

  window.addEventListener("DOMContentLoaded", function () {
    var currentTheme = getStoredTheme();
    applyTheme(currentTheme);
    syncThemePicker(currentTheme);

    var themeSelect = document.querySelector("select[data-bs-theme-value]");
    if (themeSelect) {
      themeSelect.addEventListener("change", function (event) {
        setTheme(event.target.value);
      });
    }

    var dropdownItems = document.querySelectorAll("[data-bs-theme-value]:not(select)");
    dropdownItems.forEach(function (item) {
      item.addEventListener("click", function () {
        setTheme(item.getAttribute("data-bs-theme-value"));
      });
    });
  });

  mediaQuery.addEventListener("change", function () {
    if (getStoredTheme() === "auto") {
      applyTheme("auto");
    }
  });
})();
