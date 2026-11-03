// Site analytics: sends a few events to the same Amplitude project as the app (see the app repo's
// docs/analytics-tracking-plan.md, §4.8). Cookieless on purpose: identityStorage "none" means nothing is
// stored in the browser and every page load is a new anonymous device, so no consent banner is needed.
// IP address is not collected, matching the app. Off posewise.app (localhost, *.pages.dev previews) events
// are tagged build_type = debug so dashboards that exclude QA traffic leave them out.
(function () {
  var amp = window.amplitude;
  if (!amp) return;
  var live = location.hostname === 'posewise.app';
  var clean = function (v) { return (v || '').toLowerCase().replace(/[^a-z0-9_.-]/g, '').slice(0, 60); };

  // The SDK otherwise keeps unsent events and a remote config in localStorage; hold both in memory instead.
  var noop = function () { return Promise.resolve(undefined); };
  amp.init('3973e39be89efc44c40792c4a471ddb6', {
    serverZone: 'US',
    identityStorage: 'none',
    storageProvider: { isEnabled: function () { return Promise.resolve(true); }, get: noop, getRaw: noop, set: noop, remove: noop, reset: noop },
    fetchRemoteConfig: false,
    autocapture: false,
    transport: 'beacon',
    trackingOptions: { ipAddress: false },
    logLevel: live ? 0 : 3
  });
  amp.identify(new amp.Identify().set('build_type', live ? 'web' : 'debug'));

  var page = location.pathname.replace(/\.html$/, '').replace(/\/index$/, '/') || '/';
  var q = new URLSearchParams(location.search);
  var viewed = { page: page };
  ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content'].forEach(function (k) {
    var v = clean(q.get(k));
    if (v) viewed[k] = v;
  });
  try {
    var ref = document.referrer && new URL(document.referrer).hostname;
    if (ref && ref !== location.hostname) viewed.referrer_domain = clean(ref);
  } catch (e) {}
  amp.track('Site Page Viewed', viewed);

  // The ad or link that first brought this visitor in, kept by the signup script on the home page.
  var source = function () {
    try { var s = JSON.parse(localStorage.getItem('pw_source') || 'null'); return s ? s.s : 'direct'; }
    catch (e) { return 'direct'; }
  };

  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href*="testflight.apple.com"]');
    if (!a) return;
    amp.track('Site TestFlight Clicked', { page: page, button: a.id || 'link', source: source() });
    amp.flush();
  });

  document.addEventListener('submit', function (e) {
    if (!/formsubmit\.co/.test(e.target.action)) return;
    amp.track('Site Beta Signup Submitted', { page: page, source: source() });
    amp.flush();
  });
})();
