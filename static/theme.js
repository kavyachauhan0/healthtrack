"use strict";

// Apply the saved appearance before the stylesheet paints the page.
const themeKey = "healthtrack-theme";
let initialTheme = "light";
try {
  if (localStorage.getItem(themeKey) === "dark") initialTheme = "dark";
} catch {
  // The toggle still works when browser storage is unavailable.
}
document.documentElement.dataset.theme = initialTheme;

function updateThemeColor(theme) {
  document.querySelector('meta[name="theme-color"]').content = theme === "dark" ? "#171c1d" : "#f5f4f0";
}
updateThemeColor(initialTheme);

document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.getElementById("theme-toggle");
  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    const nextMode = theme === "dark" ? "Light mode" : "Dark mode";
    toggle.textContent = nextMode;
    toggle.setAttribute("aria-label", `Switch to ${nextMode.toLowerCase()}`);
    updateThemeColor(theme);
  }
  applyTheme(initialTheme);
  toggle.hidden = false;
  toggle.addEventListener("click", () => {
    const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(theme);
    try {
      localStorage.setItem(themeKey, theme);
    } catch {
      // Keep the selected appearance for this page even if it cannot be saved.
    }
  });
});
