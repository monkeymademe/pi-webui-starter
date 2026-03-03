const themeStorageKey = "dashboard-theme";

const themeConfig = {
  dark: "dark",
  light: "light",
};

const getPreferredTheme = () => {
  const storedTheme = window.localStorage.getItem(themeStorageKey);
  if (storedTheme && Object.values(themeConfig).includes(storedTheme)) {
    return storedTheme;
  }

  const systemPrefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  return systemPrefersDark ? themeConfig.dark : themeConfig.light;
};

const setTheme = (themeName) => {
  document.documentElement.setAttribute("data-theme", themeName);
  window.localStorage.setItem(themeStorageKey, themeName);
};

const initializeThemeToggle = () => {
  const toggleButton = document.querySelector("[data-theme-toggle]");
  if (!toggleButton) {
    return;
  }

  const applyButtonLabel = () => {
    const currentTheme = document.documentElement.getAttribute("data-theme") || themeConfig.dark;
    toggleButton.textContent = currentTheme === themeConfig.dark ? "Dark" : "Light";
  };

  toggleButton.addEventListener("click", () => {
    const currentTheme = document.documentElement.getAttribute("data-theme") || themeConfig.dark;
    const nextTheme = currentTheme === themeConfig.dark ? themeConfig.light : themeConfig.dark;
    setTheme(nextTheme);
    applyButtonLabel();
  });

  applyButtonLabel();
};

window.addEventListener("DOMContentLoaded", () => {
  setTheme(getPreferredTheme());
  initializeThemeToggle();
});
