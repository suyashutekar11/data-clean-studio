"""
DataClean Studio — Client-Side Loading System (CSS & JavaScript)
ui/loading/client_scripts.py

Provides client-side CSS and JavaScript for:
1. Shimmer animations across light and dark themes.
2. Slim top progress bar (2-3px teal-to-blue gradient).
3. Page content entrance fade & slide-up.
4. Button loading states (inline spinner, label swap, fixed width, double-submit prevention).
5. Connection status pill "Connecting..." state (amber dot + spinner).
6. Image lazy loading with shimmer placeholder and fade-in.
7. Accessible status announcements (aria-live, aria-busy, prefers-reduced-motion).
"""

from __future__ import annotations

from ui.loading.tokens import LOADING_CSS_VARS, showDelayMs, minDisplayMs, timeoutMs


def get_loading_system_css() -> str:
    """Returns all CSS rules for skeletons, spinners, overlays, buttons, and animations."""
    return f"""
{LOADING_CSS_VARS}

/* ═══════════════════════════════════════════════════════════════════
   1. APP-LEVEL INITIAL BOOT OVERLAY & ANIMATED DATABASE ICON
   ═══════════════════════════════════════════════════════════════════ */
#dc-boot-loader,
.dc-boot-overlay {{
    position: fixed !important;
    top: 0 !important;
    left: 0 !important;
    width: 100vw !important;
    height: 100vh !important;
    background: var(--dc-boot-bg) !important;
    z-index: 999999 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    cursor: pointer;
    animation: dcBootOverlayLifecycle 400ms cubic-bezier(0.4, 0, 0.2, 1) 500ms forwards !important;
}}

@keyframes dcBootOverlayLifecycle {{
    0% {{
        opacity: 1;
        visibility: visible;
        pointer-events: auto;
    }}
    40% {{
        opacity: 1;
        visibility: visible;
        pointer-events: none;
    }}
    85% {{
        opacity: 0;
        visibility: hidden;
        pointer-events: none;
    }}
    100% {{
        opacity: 0;
        visibility: hidden;
        pointer-events: none;
        display: none !important;
        transform: translateY(-99999px) scale(0) !important;
        width: 0 !important;
        height: 0 !important;
    }}
}}

iframe[height="0"],
iframe[width="0"] {{
    display: none !important;
    position: absolute !important;
    height: 0 !important;
    width: 0 !important;
    border: none !important;
    pointer-events: none !important;
}}

.dc-boot-content {{
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    text-align: center !important;
    max-width: 320px !important;
    padding: 24px !important;
}}

.dc-boot-db-icon {{
    margin-bottom: 18px !important;
    filter: drop-shadow(0 8px 24px rgba(15, 118, 110, 0.22)) !important;
}}

.dc-boot-plat-cap {{
    fill: #14B8A6;
    stroke: #0D9488;
    stroke-width: 1.5;
}}

.dc-boot-plat-inner {{
    fill: #0F766E;
}}

.dc-boot-plat-body {{
    fill: #0D9488;
    stroke: #0F766E;
    stroke-width: 1.2;
}}

.dc-boot-plat-bottom {{
    fill: #115E59;
}}

.dc-boot-strip {{
    fill: none;
    stroke: #2DD4BF;
    stroke-width: 2.2;
    filter: drop-shadow(0 0 6px #2DD4BF);
    animation: dcBootPulse 1.6s ease-in-out infinite alternate;
}}

.dc-strip-2 {{
    animation-delay: 0.4s;
}}

@keyframes dcBootPulse {{
    0% {{ stroke: #0D9488; stroke-width: 1.8; opacity: 0.6; }}
    100% {{ stroke: #5EEAD4; stroke-width: 2.6; opacity: 1.0; }}
}}

.dc-boot-brand {{
    font-family: 'Inter', -apple-system, sans-serif !important;
    font-size: 17px !important;
    font-weight: 700 !important;
    color: var(--slate-900, #0F172A) !important;
    letter-spacing: -0.01em !important;
    margin-bottom: 6px !important;
}}

.dc-boot-status {{
    font-family: 'Inter', -apple-system, sans-serif !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    color: var(--slate-600, #475569) !important;
    margin-bottom: 16px !important;
}}

.dc-boot-progress-track {{
    width: 180px !important;
    height: 3px !important;
    background: rgba(15, 118, 110, 0.16) !important;
    border-radius: 9999px !important;
    overflow: hidden !important;
    position: relative !important;
}}

.dc-boot-progress-bar {{
    position: absolute !important;
    top: 0 !important;
    left: 0 !important;
    height: 100% !important;
    width: 45% !important;
    background: var(--dc-progress-bg) !important;
    border-radius: 9999px !important;
    box-shadow: 0 0 8px var(--dc-progress-glow) !important;
    animation: dcBootIndeterminate 1.4s infinite cubic-bezier(0.4, 0, 0.2, 1) !important;
}}

@keyframes dcBootIndeterminate {{
    0% {{ left: -45%; width: 30%; }}
    50% {{ left: 35%; width: 55%; }}
    100% {{ left: 100%; width: 30%; }}
}}

/* ═══════════════════════════════════════════════════════════════════
   2. SLIM TOP PROGRESS BAR (2-3px TEAL-TO-BLUE GRADIENT)
   ═══════════════════════════════════════════════════════════════════ */
#dc-top-progress {{
    position: fixed !important;
    top: 0 !important;
    left: 0 !important;
    width: 0% !important;
    height: 3px !important;
    background: var(--dc-progress-bg) !important;
    box-shadow: 0 0 10px var(--dc-progress-glow) !important;
    z-index: 9999999 !important;
    pointer-events: none !important;
    transition: width 240ms ease-out, opacity 180ms ease !important;
    opacity: 0;
}}

#dc-top-progress.active {{
    opacity: 1 !important;
}}

/* ═══════════════════════════════════════════════════════════════════
   3. SKELETON SCREENS WITH SMOOTH SHIMMER (ZERO CLS)
   ═══════════════════════════════════════════════════════════════════ */
.dc-skeleton {{
    background-color: var(--dc-skel-base) !important;
    background-image: var(--dc-skel-shimmer) !important;
    background-size: 200% 100% !important;
    background-repeat: no-repeat !important;
    border-radius: 6px !important;
    display: block !important;
    position: relative !important;
    overflow: hidden !important;
    animation: dcShimmer var(--dc-shimmer-speed) infinite linear !important;
}}

@keyframes dcShimmer {{
    0% {{ background-position: -200% 0; }}
    100% {{ background-position: 200% 0; }}
}}

/* Page Content Entrance Transition */
.dc-page-mount-enter {{
    animation: dcPageFadeUp 200ms var(--dc-load-easing) forwards !important;
}}

@keyframes dcPageFadeUp {{
    0% {{ opacity: 0; transform: translateY(6px); }}
    100% {{ opacity: 1; transform: translateY(0); }}
}}

/* ═══════════════════════════════════════════════════════════════════
   4. RING SPINNERS (16px, 24px, 40px)
   ═══════════════════════════════════════════════════════════════════ */
.dc-ring-spinner {{
    display: inline-block !important;
    vertical-align: middle !important;
    animation: dcSpin 850ms linear infinite !important;
    transform-origin: center center !important;
}}

.dc-spinner-track {{
    stroke: var(--dc-spinner-track) !important;
}}

.dc-spinner-head {{
    stroke: var(--dc-spinner-head) !important;
}}

@keyframes dcSpin {{
    0% {{ transform: rotate(0deg); }}
    100% {{ transform: rotate(360deg); }}
}}

/* Inline Section Loader */
.dc-section-loader {{
    display: inline-flex !important;
    align-items: center !important;
    gap: 10px !important;
    padding: 14px 18px !important;
    color: var(--slate-700, #334155) !important;
    font-family: 'Inter', -apple-system, sans-serif !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
}}

/* Blocking Overlay Loader */
.dc-blocking-overlay {{
    position: fixed !important;
    top: 0 !important;
    left: 0 !important;
    width: 100vw !important;
    height: 100vh !important;
    background: var(--dc-overlay-bg) !important;
    backdrop-filter: blur(4px) !important;
    -webkit-backdrop-filter: blur(4px) !important;
    z-index: 99999 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    animation: dcOverlayFadeIn 180ms ease forwards !important;
}}

.dc-blocking-modal {{
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 14px !important;
    padding: 24px 32px !important;
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    gap: 14px !important;
    box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.12) !important;
}}

[data-theme="dark"] .dc-blocking-modal,
.dark-theme .dc-blocking-modal {{
    background: #1E293B !important;
    border-color: #334155 !important;
    color: #F8FAFC !important;
}}

.dc-blocking-text {{
    font-family: 'Inter', -apple-system, sans-serif !important;
    font-size: 13.5px !important;
    font-weight: 600 !important;
    color: #0F172A !important;
}}

[data-theme="dark"] .dc-blocking-text,
.dark-theme .dc-blocking-text {{
    color: #F8FAFC !important;
}}

@keyframes dcOverlayFadeIn {{
    0% {{ opacity: 0; }}
    100% {{ opacity: 1; }}
}}

/* ═══════════════════════════════════════════════════════════════════
   5. BUTTON & FORM LOADING STATES
   ═══════════════════════════════════════════════════════════════════ */
/* Button in loading state */
button.dc-btn-loading {{
    position: relative !important;
    pointer-events: none !important;
    opacity: 0.85 !important;
    cursor: not-allowed !important;
}}

.dc-btn-spinner-icon {{
    display: inline-block !important;
    width: 14px !important;
    height: 14px !important;
    border: 2px solid rgba(255, 255, 255, 0.35) !important;
    border-top-color: #FFFFFF !important;
    border-radius: 50% !important;
    animation: dcSpin 700ms linear infinite !important;
    margin-right: 8px !important;
    vertical-align: middle !important;
}}

button.dc-btn-success {{
    background-color: #16A34A !important;
    border-color: #16A34A !important;
    color: #FFFFFF !important;
}}

button.dc-btn-error {{
    background-color: #DC2626 !important;
    border-color: #DC2626 !important;
    color: #FFFFFF !important;
    animation: dcBtnShake 400ms ease !important;
}}

@keyframes dcBtnShake {{
    0%, 100% {{ transform: translateX(0); }}
    20%, 60% {{ transform: translateX(-4px); }}
    40%, 80% {{ transform: translateX(4px); }}
}}

/* ═══════════════════════════════════════════════════════════════════
   6. CONNECTION STATUS PILL ("CONNECTING..." STATE)
   ═══════════════════════════════════════════════════════════════════ */
.landing-status-pill.connecting {{
    background: var(--dc-status-connecting-bg) !important;
    border-color: var(--dc-status-connecting-border) !important;
    color: var(--dc-status-connecting-text) !important;
    transition: all 250ms ease !important;
}}

.landing-status-dot-amber {{
    width: 8px !important;
    height: 8px !important;
    border-radius: 50% !important;
    background: #D97706 !important;
    box-shadow: 0 0 0 2.5px rgba(217, 119, 6, 0.25) !important;
    animation: dcPulseAmber 1.2s infinite ease-in-out !important;
    display: inline-block !important;
    flex-shrink: 0 !important;
}}

@keyframes dcPulseAmber {{
    0% {{ transform: scale(0.95); box-shadow: 0 0 0 1px rgba(217, 119, 6, 0.4); }}
    50% {{ transform: scale(1.15); box-shadow: 0 0 0 4px rgba(217, 119, 6, 0.1); }}
    100% {{ transform: scale(0.95); box-shadow: 0 0 0 1px rgba(217, 119, 6, 0.4); }}
}}

/* ═══════════════════════════════════════════════════════════════════
   7. IMAGE LAZY LOADING WITH SHIMMER PLACEHOLDER & FADE-IN
   ═══════════════════════════════════════════════════════════════════ */
img.dc-lazy-img {{
    opacity: 0;
    transition: opacity 220ms ease-in-out !important;
}}

img.dc-lazy-img.loaded {{
    opacity: 1 !important;
}}

.dc-img-placeholder {{
    background-color: var(--dc-skel-base) !important;
    background-image: var(--dc-skel-shimmer) !important;
    background-size: 200% 100% !important;
    animation: dcShimmer var(--dc-shimmer-speed) infinite linear !important;
}}

/* ═══════════════════════════════════════════════════════════════════
   8. DATA-FETCH EMPTY & ERROR STATE CARDS
   ═══════════════════════════════════════════════════════════════════ */
.dc-empty-state-card {{
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
    padding: 36px 24px !important;
    text-align: center !important;
    display: flex !important;
    flex-direction: column !important;
    align-items: center !important;
    margin: 16px 0 !important;
}}

.dc-empty-state-icon {{
    color: #94A3B8 !important;
    margin-bottom: 12px !important;
}}

.dc-empty-state-title {{
    font-size: 15px !important;
    font-weight: 600 !important;
    color: #1E293B !important;
    margin-bottom: 4px !important;
}}

.dc-empty-state-desc {{
    font-size: 13px !important;
    color: #64748B !important;
    max-width: 360px !important;
    line-height: 1.5 !important;
}}

.dc-error-state-card {{
    background: #FEF2F2 !important;
    border: 1px solid #FECACA !important;
    border-radius: 12px !important;
    padding: 24px !important;
    text-align: center !important;
    margin: 16px 0 !important;
}}

.dc-error-state-icon {{
    color: #DC2626 !important;
    margin-bottom: 8px !important;
}}

.dc-error-state-title {{
    font-size: 15px !important;
    font-weight: 600 !important;
    color: #991B1B !important;
    margin-bottom: 4px !important;
}}

.dc-error-state-desc {{
    font-size: 13px !important;
    color: #B91C1C !important;
    line-height: 1.5 !important;
}}

/* ═══════════════════════════════════════════════════════════════════
   9. ACCESSIBILITY: PREFERS-REDUCED-MOTION
   ═══════════════════════════════════════════════════════════════════ */
@media (prefers-reduced-motion: reduce) {{
    #dc-boot-loader,
    .dc-boot-overlay {{
        display: none !important;
        opacity: 0 !important;
        visibility: hidden !important;
        pointer-events: none !important;
    }}

    .dc-skeleton {{
        animation: none !important;
        background-image: none !important;
        opacity: 0.7 !important;
    }}

    .dc-boot-strip {{
        animation: none !important;
    }}

    .dc-boot-progress-bar {{
        animation: none !important;
        width: 100% !important;
    }}

    .dc-ring-spinner {{
        animation: dcSpinSlow 4s linear infinite !important;
    }}

    @keyframes dcSpinSlow {{
        0% {{ transform: rotate(0deg); }}
        100% {{ transform: rotate(360deg); }}
    }}

    .dc-page-mount-enter {{
        animation: none !important;
    }}
}}
"""


def get_loading_system_js() -> str:
    """Returns client-side JavaScript for handling top progress, buttons, forms, and transitions via parent DOM bridge.

    The script is idempotent: it checks for existing DOM elements before creating
    them, guards the MutationObserver against re-registration, and exposes a
    global cleanup function (__dcDestroyLoadingSystem) that can be called when
    the user logs out to remove JS-created DOM nodes and disconnect observers,
    preventing conflicts with Streamlit's React reconciliation on re-login.
    """
    return """
<script>
(function() {
    "use strict";
    try {
        var rootDoc = document;
        var rootWin = window;
        try {
            if (window.parent && window.parent.document) {
                rootDoc = window.parent.document;
                rootWin = window.parent;
            }
        } catch (e) {
            rootDoc = document;
            rootWin = window;
        }

        /* ── Guard: Disconnect prior observer if script is re-injected on rerun ── */
        if (rootWin.__dcLoadingSystemObserver) {
            try { rootWin.__dcLoadingSystemObserver.disconnect(); } catch (e) {}
            rootWin.__dcLoadingSystemObserver = null;
        }

        /* ── 1. Slim Top Progress Bar Controller ── */
        function ensureTopProgress() {
            var bar = rootDoc.getElementById('dc-top-progress');
            if (!bar) {
                bar = rootDoc.createElement('div');
                bar.id = 'dc-top-progress';
                rootDoc.body.appendChild(bar);
            }
            return bar;
        }

        rootWin.__dcStartProgress = function() {
            try {
                var bar = ensureTopProgress();
                bar.style.width = '0%';
                bar.classList.add('active');
                setTimeout(function() { bar.style.width = '35%'; }, 20);
                setTimeout(function() { bar.style.width = '75%'; }, 220);
            } catch(e) {}
        };

        rootWin.__dcCompleteProgress = function() {
            try {
                var bar = ensureTopProgress();
                bar.style.width = '100%';
                setTimeout(function() {
                    bar.classList.remove('active');
                    setTimeout(function() { bar.style.width = '0%'; }, 200);
                    restoreSyncButtonLoadingState();
                }, 180);
            } catch(e) {}
        };

        function restoreSyncButtonLoadingState() {
            try {
                var progress = rootDoc.getElementById('dc-top-progress');
                if (progress && progress.classList.contains('active')) return;
                var syncButtons = rootDoc.querySelectorAll(
                    '[class*="st-key-src_sync_btn_run_detection"] button'
                );
                syncButtons.forEach(function(btn) {
                    if (!btn.classList.contains('dc-btn-loading')) return;
                    var original = btn.getAttribute('data-dc-orig-text');
                    if (original) btn.innerText = original;
                    btn.classList.remove('dc-btn-loading');
                    btn.removeAttribute('aria-busy');
                    btn.removeAttribute('data-dc-orig-text');
                    btn.style.width = '';
                    btn.style.minWidth = '';
                    btn.style.height = '';
                });
            } catch(e) {}
        }

        rootWin.__dcCompleteProgress();

        /* ── 2. Button Loading States & Double-Submit Protection ── */
        function attachButtonLoadingHandlers() {
            var buttons = rootDoc.querySelectorAll('button:not([data-dc-loading-attached])');
            buttons.forEach(function(btn) {
                btn.setAttribute('data-dc-loading-attached', 'true');

                var txt = (btn.innerText || '').trim();
                if (!txt || txt === '✕' || txt === '+' || txt === '-' || txt === '◀' || txt === '▶') return;

                // Streamlit keeps the clicked button DOM across the sync result
                // render. Leave this button to Streamlit so the label cannot
                // be stranded on the generic Processing... text.
                if (btn.closest('[class*="st-key-src_sync_btn_run_detection"], [class*="st-key-src_sync_btn_apply_pending"]')) {
                    btn.removeAttribute('data-dc-loading-attached');
                    return;
                }

                btn.addEventListener('click', function(e) {
                    if (btn.classList.contains('dc-btn-loading')) {
                        e.preventDefault();
                        e.stopPropagation();
                        return;
                    }

                    if (typeof rootWin.__dcStartProgress === 'function') {
                        rootWin.__dcStartProgress();
                    }

                    var w = btn.offsetWidth;
                    var h = btn.offsetHeight;
                    if (w > 0) {
                        btn.style.width = w + 'px';
                        btn.style.minWidth = w + 'px';
                    }
                    if (h > 0) {
                        btn.style.height = h + 'px';
                    }

                    btn.classList.add('dc-btn-loading');
                    btn.setAttribute('aria-busy', 'true');

                    var oldText = btn.innerText.trim();
                    btn.setAttribute('data-dc-orig-text', oldText);

                    var newText = 'Processing...';
                    var lower = oldText.toLowerCase();
                    if (lower.indexOf('connect') !== -1) newText = 'Connecting...';
                    else if (lower.indexOf('test') !== -1) newText = 'Testing...';
                    else if (lower.indexOf('save') !== -1) newText = 'Saving...';
                    else if (lower.indexOf('profile') !== -1) newText = 'Profiling...';
                    else if (lower.indexOf('clean') !== -1) newText = 'Cleaning...';
                    else if (lower.indexOf('scan') !== -1) newText = 'Scanning...';
                    else if (lower.indexOf('apply') !== -1) newText = 'Applying...';
                    else if (lower.indexOf('export') !== -1) newText = 'Exporting...';
                    else if (lower.indexOf('generate') !== -1) newText = 'Generating...';

                    btn.innerHTML = '<span class="dc-btn-spinner-icon"></span>' + newText;

                    // Streamlit may preserve a clicked button's DOM while other
                    // result widgets update. Restore the label after the rerun
                    // settles so the loading text cannot become permanent.
                    var restoreButton = function() {
                        if (!btn.isConnected) return;
                        var currentText = (btn.innerText || '').trim();
                        if (currentText === newText || btn.classList.contains('dc-btn-loading')) {
                            btn.innerText = oldText;
                        }
                        btn.classList.remove('dc-btn-loading');
                        btn.removeAttribute('aria-busy');
                        btn.removeAttribute('data-dc-orig-text');
                        btn.style.width = '';
                        btn.style.minWidth = '';
                        btn.style.height = '';
                    };
                    // A sync check may outlive the initial rerun. Poll briefly
                    // until Streamlit clears its running state, then restore.
                    var restoreAttempts = 0;
                    var restoreTimer = setInterval(function() {
                        restoreAttempts += 1;
                        var appBusy = rootDoc.querySelector('[data-testid="stAppViewContainer"] [data-testid="stStatusWidget"] [data-testid="stSpinner"]');
                        if (!appBusy || restoreAttempts >= 120) {
                            clearInterval(restoreTimer);
                            restoreButton();
                        }
                    }, 250);
                });
            });
        }

        /* ── 3. Lazy Image Fade-In Controller ── */
        function attachLazyImageHandlers() {
            var imgs = rootDoc.querySelectorAll('img:not([data-dc-lazy-attached])');
            imgs.forEach(function(img) {
                img.setAttribute('data-dc-lazy-attached', 'true');
                if (img.complete && img.naturalWidth > 0) {
                    img.classList.add('loaded');
                } else {
                    img.classList.add('dc-lazy-img');
                    img.addEventListener('load', function() {
                        img.classList.add('loaded');
                    });
                    img.addEventListener('error', function() {
                        img.classList.add('error');
                    });
                }
            });
        }

        /* ── 0. Boot Loader Failsafe Dismissal Guard ── */
        function dismissBootLoader() {
            try {
                var loader = rootDoc.getElementById('dc-boot-loader') || document.getElementById('dc-boot-loader');
                if (!loader) return;
                if (rootWin.sessionStorage && rootWin.sessionStorage.getItem('dc_boot_seen')) {
                    loader.style.display = 'none';
                    loader.style.opacity = '0';
                    loader.style.visibility = 'hidden';
                    loader.style.pointerEvents = 'none';
                    try { if (loader.parentNode) loader.parentNode.removeChild(loader); } catch(e) {}
                    return;
                }
                if (rootWin.sessionStorage) {
                    rootWin.sessionStorage.setItem('dc_boot_seen', 'true');
                }
                setTimeout(function() {
                    var el = rootDoc.getElementById('dc-boot-loader') || document.getElementById('dc-boot-loader');
                    if (el) {
                        el.style.transition = 'opacity 300ms ease, visibility 300ms ease';
                        el.style.opacity = '0';
                        el.style.visibility = 'hidden';
                        el.style.pointerEvents = 'none';
                        setTimeout(function() {
                            try { if (el.parentNode) el.parentNode.removeChild(el); } catch(e) {}
                        }, 350);
                    }
                }, 450);
            } catch(e) {}
        }

        /* ── 4. Sidebar Collapse Button Controller ── */
        function attachSidebarCollapseHandler() {
            // Expanded state button inside sidebar brand row
            var colBtn = rootDoc.querySelector('.sb-brand-toggle-btn:not([data-dc-collapse-attached])') ||
                         rootDoc.querySelector('.sb-collapse-btn:not([data-dc-collapse-attached])');
            if (colBtn) {
                colBtn.setAttribute('data-dc-collapse-attached', 'true');
                colBtn.addEventListener('click', function(e) {
                    e.preventDefault();
                    e.stopPropagation();
                    var nativeCol = rootDoc.querySelector('[data-testid="stSidebarCollapseButton"] button') ||
                                    rootDoc.querySelector('[data-testid="stSidebarCollapseButton"]') ||
                                    rootDoc.querySelector('button[kind="header"]');
                    if (nativeCol) {
                        nativeCol.click();
                    }
                });
            }

            // Collapsed state button control
            var expBtn = rootDoc.querySelector('[data-testid="stExpandSidebarButton"]') ||
                         rootDoc.querySelector('[data-testid="stSidebarCollapsedControl"] button') ||
                         rootDoc.querySelector('[data-testid="stSidebarCollapsedControl"]');
            if (expBtn && !expBtn.getAttribute('title')) {
                expBtn.setAttribute('title', 'Expand Sidebar');
                expBtn.setAttribute('aria-label', 'Expand Sidebar');
            }
        }

        var observer = null;

        function initSystem() {
            dismissBootLoader();
            restoreSyncButtonLoadingState();
            attachButtonLoadingHandlers();
            attachLazyImageHandlers();
            attachSidebarCollapseHandler();

            try {
                rootDoc.addEventListener('keydown', function(e) {
                    if (e.key === 'Escape') {
                        var el = rootDoc.getElementById('dc-boot-loader');
                        if (el) { el.style.display = 'none'; try { el.remove(); } catch(err) {} }
                    }
                });
            } catch(e) {}

            observer = new MutationObserver(function() {
                dismissBootLoader();
                restoreSyncButtonLoadingState();
                attachButtonLoadingHandlers();
                attachLazyImageHandlers();
                attachSidebarCollapseHandler();
            });

            if (rootDoc.body) {
                observer.observe(rootDoc.body, { childList: true, subtree: true });
            }
            rootWin.__dcLoadingSystemObserver = observer;
        }

        initSystem();

        /* ── Cleanup: remove JS-created DOM nodes and disconnect observer ── */
        rootWin.__dcDestroyLoadingSystem = function() {
            try {
                if (observer) {
                    observer.disconnect();
                    observer = null;
                }
                var bar = rootDoc.getElementById('dc-top-progress');
                if (bar && bar.parentNode) {
                    bar.parentNode.removeChild(bar);
                }
                // Remove loading state classes/attributes from buttons
                var btns = rootDoc.querySelectorAll('button[data-dc-loading-attached]');
                btns.forEach(function(btn) {
                    btn.removeAttribute('data-dc-loading-attached');
                    btn.classList.remove('dc-btn-loading');
                    btn.removeAttribute('aria-busy');
                    btn.removeAttribute('data-dc-orig-text');
                    if (btn.dataset && btn.dataset.dcOrigText) {
                        btn.innerText = btn.dataset.dcOrigText;
                    }
                    btn.style.width = '';
                    btn.style.minWidth = '';
                    btn.style.height = '';
                });
                var imgs = rootDoc.querySelectorAll('img[data-dc-lazy-attached]');
                imgs.forEach(function(img) {
                    img.removeAttribute('data-dc-lazy-attached');
                    img.classList.remove('dc-lazy-img', 'loaded', 'error');
                });
                var colBtns = rootDoc.querySelectorAll('[data-dc-collapse-attached]');
                colBtns.forEach(function(btn) {
                    btn.removeAttribute('data-dc-collapse-attached');
                    btn.removeEventListener('click', null); // best effort
                });
                rootWin.__dcLoadingSystemInitialized = false;
            } catch(e) {
                console.warn("Loading system cleanup error:", e);
            }
        };
    } catch(err) {
        console.warn("Loading system bridge error:", err);
    }
})();
</script>
"""
