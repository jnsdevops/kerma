// Kerma — service worker.
//
// Deux roles, et rien d'autre.
//
// 1. Rendre l'application installable. Chrome ne propose « Installer
//    l'application » que si un service worker gere l'evenement fetch.
//
// 2. Servir React depuis ce depot au lieu d'unpkg.com. Le moteur x-dc va
//    chercher React et React-DOM chez unpkg a chaque demarrage, sur le chemin
//    critique, sans repli. Mesure : unpkg injoignable = l'application ne
//    demarre pas. Les copies servies ici sont identiques au bit pres aux
//    paquets npm, donc les empreintes SRI du moteur restent valides.
//
// Ce worker ne met JAMAIS index.html en cache. Kerma est redeploye plusieurs
// fois par jour et son <head> demande no-store ; un cache de page servirait
// une version perimee sans que personne s'en apercoive.

const SHELL = 'kerma-shell-v1';

// Ce que le moteur demande a unpkg, et ou le trouver ici.
const VENDOR = {
  '/react@18.3.1/umd/react.production.min.js':
    './vendor/react.production.min.js',
  '/react-dom@18.3.1/umd/react-dom.production.min.js':
    './vendor/react-dom.production.min.js'
};

// Immuables : ils peuvent vivre en cache sans risque de peremption.
const ASSETS = [
  './vendor/react.production.min.js',
  './vendor/react-dom.production.min.js',
  './manifest.json',
  './icon-192.png',
  './icon-512.png',
  './icon-512-maskable.png',
  './apple-touch-icon.png'
];

self.addEventListener('install', (event) => {
  self.skipWaiting();
  event.waitUntil(
    caches.open(SHELL).then((c) => c.addAll(ASSETS)).catch(() => {})
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => k !== SHELL).map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

async function fromShell(localPath, fallbackRequest) {
  const hit = await caches.match(localPath);
  if (hit) return hit;
  try {
    const fresh = await fetch(localPath);
    if (fresh && fresh.ok) {
      const c = await caches.open(SHELL);
      c.put(localPath, fresh.clone());
      return fresh;
    }
  } catch (e) { /* on retombe sur la requete d'origine */ }
  return fetch(fallbackRequest);
}

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (e) { return; }

  // React et React-DOM : servis depuis le depot, jamais depuis unpkg.
  if (url.host === 'unpkg.com' && VENDOR[url.pathname]) {
    event.respondWith(fromShell(VENDOR[url.pathname], req));
    return;
  }

  const accept = req.headers.get('accept') || '';
  const isDocument = req.mode === 'navigate' || accept.indexOf('text/html') !== -1;

  // Le HTML va toujours au reseau. Jamais de cache, jamais de version vieille.
  if (isDocument) {
    event.respondWith(
      fetch(req).catch(() => new Response(
        '<!DOCTYPE html><meta charset="utf-8">'
        + '<meta name="viewport" content="width=device-width,initial-scale=1">'
        + '<body style="margin:0;padding:30px;background:#faf9f5;color:#111110;'
        + 'font:16px/1.5 -apple-system,BlinkMacSystemFont,sans-serif">'
        + '<h1 style="font-size:19px;letter-spacing:-.3px;margin:0 0 8px">'
        + 'Kerma is offline</h1>'
        + '<p style="margin:0;color:#6B655C">Reconnect and reopen the app. '
        + 'Your list is saved.</p>',
        { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
      ))
    );
    return;
  }

  // Icones et manifeste : le cache suffit, ils ne changent pas.
  if (ASSETS.some((a) => url.pathname.endsWith(a.slice(2)))) {
    event.respondWith(caches.match(req).then((hit) => hit || fetch(req)));
    return;
  }

  // Tout le reste — appels au backend compris — n'est pas intercepte : on ne
  // repond pas, le navigateur fait sa requete comme si le worker n'existait
  // pas. Un defaut ici ne peut donc pas casser l'application.
});
