/* Cookie consent for Google Analytics and Google Ads (Consent Mode v2).
   Each page's <head> sets the defaults before the Google tag loads: cookies off for visitors in the
   UK, EU, EEA and Switzerland until they choose, on for everyone else (Google applies the region).
   This file shows the banner to visitors whose device is set to a European time zone, remembers the
   choice on this device, and adds a "Cookie settings" link to the footer so anyone can change it. */
(function () {
  var KEY = 'tdnConsent';
  function get() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function set(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }
  function apply(v) {
    var s = v === 'granted' ? 'granted' : 'denied';
    if (window.gtag) gtag('consent', 'update', { ad_storage: s, ad_user_data: s, ad_personalization: s, analytics_storage: s });
  }
  var tz = '';
  try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
  var european = /^Europe\//.test(tz) || tz === 'Atlantic/Reykjavik' || tz === 'Atlantic/Canary' || tz === 'Atlantic/Madeira' || tz === 'Atlantic/Azores';

  var css = '.tdn-cc{position:fixed;left:16px;right:16px;bottom:16px;z-index:9999;max-width:560px;margin:0 auto;background:#142328;color:#fff;border-radius:18px;padding:18px 20px;box-shadow:0 18px 40px -12px rgba(0,0,0,.45);font:15px/1.5 Manrope,system-ui,sans-serif}' +
    '.tdn-cc p{margin:0 0 12px}.tdn-cc a{color:#ffb4a2;text-decoration:underline}' +
    '.tdn-cc .b{display:flex;gap:10px;flex-wrap:wrap}.tdn-cc button{font:700 14px/1 Manrope,system-ui,sans-serif;border-radius:999px;padding:11px 18px;cursor:pointer;border:1.5px solid #fff}' +
    '.tdn-cc .y{background:#fff;color:#142328}.tdn-cc .n{background:transparent;color:#fff}' +
    '.tdn-cc button:focus-visible{outline:3px solid #ffb4a2;outline-offset:2px}';

  function show() {
    if (document.querySelector('.tdn-cc')) return;
    if (!document.getElementById('tdnCcCss')) { var st = document.createElement('style'); st.id = 'tdnCcCss'; st.textContent = css; document.head.appendChild(st); }
    var d = document.createElement('div');
    d.className = 'tdn-cc'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-label', 'Cookie choices');
    d.innerHTML = '<p>We use cookies to see how our site is used and to show our ads to people who have visited it. You can say no and the site still works. <a href="/privacy" target="_blank" rel="noopener">Privacy policy</a></p>' +
      '<div class="b"><button type="button" class="y">Accept</button><button type="button" class="n">No thanks</button></div>';
    d.querySelector('.y').onclick = function () { set('granted'); apply('granted'); d.remove(); };
    d.querySelector('.n').onclick = function () { set('denied'); apply('denied'); d.remove(); };
    document.body.appendChild(d);
  }

  function addFooterLink() {
    var f = document.querySelector('footer'); if (!f || f.querySelector('.tdn-cc-link')) return;
    var a = document.createElement('a'); a.href = '#'; a.className = 'tdn-cc-link'; a.textContent = 'Cookie settings';
    a.style.cssText = 'display:inline-block;margin:10px 0 0;font-size:13px;color:inherit;opacity:.8;text-decoration:underline';
    a.onclick = function (e) { e.preventDefault(); show(); };
    var host = f.querySelector('.footer-bottom') || f.querySelector('.shell') || f;
    host.appendChild(a);
  }

  function init() {
    addFooterLink();
    if (!get() && european) show();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
