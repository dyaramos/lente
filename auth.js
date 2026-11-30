/* ==================================================
   auth.js — shared login-state helper (frontend only)
   Include this on EVERY page that has the header:
     <script src="auth.js"></script>
================================================== */
(function () {
    'use strict';

    const user = localStorage.getItem('lente_user');

    /* ---------- 1. Profile icon: dynamic href ---------- */
    function wireProfileIcon() {
        const icon = document.getElementById('profileNavIcon');
        if (!icon) return;
        icon.setAttribute('href', user ? 'profile.html' : 'login.html');
        icon.classList.toggle('active-profile', !!user);
    }

    /* ---------- 2. Guard: profile.html requires login ---------- */
    function guardProfilePage() {
        const isProfilePage = /profile\.html$/i.test(location.pathname);
        if (isProfilePage && !user) {
            location.replace(
                'login.html?return=' + encodeURIComponent('profile.html')
            );
        }
    }

    /* ---------- 3. Guard: login.html when already logged in ---------- */
    function guardLoginPage() {
        const isLoginPage = /login\.html$/i.test(location.pathname);
        if (isLoginPage && user) {
            const params = new URLSearchParams(location.search);
            const ret = params.get('return');
            location.replace(ret || 'index.html');
        }
    }

    document.addEventListener('DOMContentLoaded', () => {
        wireProfileIcon();
        guardProfilePage();
        guardLoginPage();
        if (window.lucide) lucide.createIcons();
    });
})();