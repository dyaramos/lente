/* Same blur + fade as the search overlay, for the mobile menu and filter drawer */
(function () {
    const style = document.createElement('style');
    style.textContent = `
    .menu-backdrop { display: none; }
    @media (min-width: 901px) { .mobile-menu-btn { display: none; } }

    @media (max-width: 900px) {
        .menu-backdrop,
        main .filter-backdrop {
            background: rgba(15, 12, 28, 0.55);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            transition: opacity 0.25s ease, visibility 0.25s ease;
        }
        .menu-backdrop {
            display: block;
            position: fixed;
            inset: 0;
            z-index: 999;          /* just under the header */
            opacity: 0;
            visibility: hidden;
        }
        body.menu-open { overflow: hidden; }
        body.menu-open .menu-backdrop { opacity: 1; visibility: visible; }

        .main-nav {
            transform: translateY(-20px);
            transition: opacity 0.25s ease, transform 0.25s ease, visibility 0.25s ease;
        }
        .main-nav.active { transform: translateY(0); }

        /* keeps the filter above the header while it fades out */
        main { transition: z-index 0s 0.3s; }
        body.filters-open main { transition-delay: 0s; }
    }`;
    document.head.appendChild(style);

    const nav = document.querySelector('.main-nav');

    // Add the hamburger on pages that don't have one yet
    if (!document.querySelector('.mobile-menu-btn')) {
        const menuBtn = document.createElement('button');
        menuBtn.type = 'button';
        menuBtn.className = 'mobile-menu-btn';
        menuBtn.textContent = '☰';
        menuBtn.setAttribute('aria-label', 'Menu');
        menuBtn.addEventListener('click', () => nav.classList.toggle('active'));
        document.querySelector('.main-header').prepend(menuBtn);
    }
    const backdrop = document.createElement('div');
    backdrop.className = 'menu-backdrop';
    document.body.appendChild(backdrop);

    const closeMenu = () => nav.classList.remove('active');
    backdrop.addEventListener('click', closeMenu);
    nav.querySelectorAll('a').forEach(link => link.addEventListener('click', closeMenu));
    document.addEventListener('keydown', e => { if (e.key === 'Escape') closeMenu(); });

    // Blur follows the menu, whichever button opened it
    new MutationObserver(() => {
        document.body.classList.toggle('menu-open', nav.classList.contains('active'));
    }).observe(nav, { attributes: true, attributeFilter: ['class'] });
})();