"""KERMA — rendre l'application reellement installable, et la faire demarrer
sans dependre d'unpkg.

CE QUE J'AI TROUVE EN EXECUTANT LA VERSION PUBLIEE, PAS EN LA LISANT.

Kerma est deja une PWA a 80 %. Tout existe dans le depot : `manifest.json`
valide, `icon-192.png`, `icon-512.png`, `icon-512-maskable.png`,
`apple-touch-icon.png`. Et le <head> porte le manifeste, l'icone Apple,
theme-color et les metas Apple depuis des semaines.

Pourtant personne n'a jamais vu d'invite « Installer l'application ». Deux
causes, toutes deux mesurees dans un Chromium pilote :

**1. Le moteur x-dc vide le <head> au demarrage.**

Apres le boot il ne reste AUCUN element <link>, et une seule meta : viewport.
Le manifeste, l'icone Apple, theme-color : supprimes. Chrome cherche le
manifeste pour decider s'il propose l'installation, et il a deja disparu.

**2. Il n'y a aucun service worker.**

Ni fichier, ni enregistrement. Or Chrome ne propose l'installation que si un
service worker gere l'evenement fetch.

ET UNE TROISIEME CHOSE, PLUS GRAVE QUE L'ICONE.

Le moteur va chercher React et React-DOM chez **unpkg.com** a chaque
demarrage, sur le chemin critique :

    REACT_URL     = https://unpkg.com/react@18.3.1/umd/react.production.min.js
    REACT_DOM_URL = https://unpkg.com/react-dom@18.3.1/umd/react-dom.production.min.js

Sans repli, sans copie locale. Mesure : **unpkg injoignable = l'application ne
demarre pas du tout.** React absent, rien monte, ecran vide. Dans une allee de
supermarche avec deux barres de reseau, c'est la difference entre une
application qui s'ouvre et une qui tourne dans le vide. Et une panne d'unpkg
eteindrait Kerma chez tous les foyers en meme temps.

(Un troisieme script, @babel/standalone, est charge paresseusement par
`ensureBabel()` et ne se charge jamais au demarrage — verifie. Il n'y a donc
pas 2,8 Mo a heberger.)

CE QUE FAIT CE CORRECTIF.

  1. `sw.js`, qui rend l'application installable **et** sert React depuis le
     depot au lieu d'unpkg.
  2. Un script dans le <head> qui repose les balises PWA apres le boot, et
     enregistre le service worker.

Les deux fichiers de React sont a heberger dans `vendor/`. **Verifie : ils
sont identiques au bit pres aux paquets npm**, donc les empreintes SRI
inscrites dans le moteur les acceptent telles quelles — teste, zero erreur
d'integrite :

    sha384-DGyLxAyjq0f9SPpVevD6IgztCFlnMF6oW/XQGmfe+IsZ8TqEiDrcHkMLKI6fiB/Z
    sha384-gTGxhz21lVGYNMcdJOyq01Edg0jhn/c22nsx0kyqP0TxaV5WVdsSH1fSDUf5YJj1

LE PIEGE EVITE.

Un service worker qui met index.html en cache servirait une version perimee
apres chaque poussee — et le <head> demande deja explicitement no-store.
Celui-ci ne met en cache QUE les icones, le manifeste et les deux fichiers
React, qui sont immuables. Le HTML et les appels au backend vont toujours au
reseau.

`</head>` n'apparait qu'une fois dans les 388 Ko du fichier : le gabarit JSON
n'en contient pas. Ce correctif ne touche donc pas a la chaine de gabarit.

    python3 fix_pwa.py index.html
Rien n'est ecrit si une seule ancre manque.
"""
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
raw = open(path, encoding="utf-8").read()
orig = raw


def die(msg):
    sys.exit("ERREUR: " + msg + " - RIEN MODIFIE")


# --- garde-fous d'entree ---
if raw.count("</head>") != 1:
    die("</head> trouve %d fois, l'ancre n'est pas unique" % raw.count("</head>"))
if 'rel="manifest"' not in raw:
    die("le manifeste n'est pas reference dans le <head>")
if "serviceWorker" in raw:
    die("un service worker est deja enregistre dans ce fichier")

SW = """// Kerma — service worker.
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
"""

REG = """  <script>
    (function () {
      // VERIFIE EN EXECUTION : le moteur x-dc remplace le document au
      // demarrage et vide le <head>. Apres le boot il ne reste aucun <link>
      // et une seule meta, viewport. Le manifeste et l'icone Apple
      // disparaissent donc avant que Chrome ait pu proposer l'installation —
      // c'est la raison pour laquelle le <head> etait equipe depuis des
      // semaines sans qu'aucune invite n'apparaisse jamais.
      var TAGS = [
        ['link', { rel: 'manifest', href: 'manifest.json' }],
        ['link', { rel: 'icon', type: 'image/png', sizes: '192x192',
                   href: 'icon-192.png' }],
        ['link', { rel: 'apple-touch-icon', href: 'apple-touch-icon.png' }],
        ['meta', { name: 'theme-color', content: '#0B7A53' }],
        ['meta', { name: 'apple-mobile-web-app-capable', content: 'yes' }],
        ['meta', { name: 'apple-mobile-web-app-status-bar-style',
                   content: 'black-translucent' }],
        ['meta', { name: 'apple-mobile-web-app-title', content: 'Kerma' }],
        ['meta', { name: 'mobile-web-app-capable', content: 'yes' }]
      ];
      function selectorFor(tag, attrs) {
        return tag + (attrs.rel ? '[rel="' + attrs.rel + '"]'
                                : '[name="' + attrs.name + '"]');
      }
      function ensureTags() {
        if (!document.head) return;
        for (var i = 0; i < TAGS.length; i++) {
          var tag = TAGS[i][0], attrs = TAGS[i][1];
          if (document.head.querySelector(selectorFor(tag, attrs))) continue;
          var el = document.createElement(tag);
          for (var k in attrs) { el.setAttribute(k, attrs[k]); }
          document.head.appendChild(el);
        }
      }
      ensureTags();
      window.addEventListener('load', ensureTags);
      var tries = 0;
      var timer = setInterval(function () {
        ensureTags();
        if (++tries > 20) { clearInterval(timer); }
      }, 500);

      // Sans service worker, Chrome ne propose jamais l'installation, et le
      // moteur va chercher React chez unpkg a chaque demarrage.
      if ('serviceWorker' in navigator) {
        window.addEventListener('load', function () {
          navigator.serviceWorker.register('./sw.js')['catch'](function (err) {
            console.log('[Kerma] service worker non enregistre :',
                        err && err.message);
          });
        });
      }
    })();
  </script>
</head>"""

raw = raw.replace("</head>", REG, 1)


# --- garde-fous de sortie ---
def ck(cond, msg):
    if not cond:
        die(msg)


ck(raw.count("</head>") == 1, "le </head> a ete perdu ou duplique")
ck(raw.count("register('./sw.js')") == 1, "l'enregistrement n'est pas pose une fois")
ck(raw.count("serviceWorker") == 2, "%d occurrences de serviceWorker (attendu 2)"
   % raw.count("serviceWorker"))
ck(raw.count("ensureTags") == 4, "%d occurrences de ensureTags (attendu 4)"
   % raw.count("ensureTags"))
ck(raw.count("rel: 'manifest'") == 1, "la balise de manifeste n'est pas reposee")
ck(len(raw) - len(orig) == len(REG) - len("</head>"),
   "la taille du fichier a change autrement que par l'insertion")
ck(raw.count('"<!DOCTYPE') == orig.count('"<!DOCTYPE'), "le gabarit a bouge")
ck(raw.count("</script>") == orig.count("</script>") + 1,
   "%d -> %d </script> (attendu +1)"
   % (orig.count("</script>"), raw.count("</script>")))
ck('rel="manifest"' in raw and "apple-touch-icon" in raw,
   "le <head> d'origine a perdu le manifeste")

open(path, "w", encoding="utf-8").write(raw)
open("sw.js", "w", encoding="utf-8").write(SW)
print("OK - sw.js ecrit, balises PWA reposees apres le boot, React servi localement")
print("     RAPPEL : vendor/react.production.min.js et")
print("              vendor/react-dom.production.min.js doivent etre dans le depot")
