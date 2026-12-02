'use strict';
// Only the harmless theme preference is kept in browser storage.
const themeButton = document.getElementById('theme');
function setTheme(dark) {
    document.body.classList.toggle('dark', dark);
    themeButton.setAttribute('aria-pressed', String(dark));
    themeButton.textContent = dark ? '☀️' : '🌙';
}
setTheme(localStorage.getItem('theme') === 'dark');
themeButton.addEventListener('click', () => {
    const dark = !document.body.classList.contains('dark');
    setTheme(dark);
    localStorage.setItem('theme', dark ? 'dark' : 'light');
});
