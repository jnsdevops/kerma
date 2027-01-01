#!/usr/bin/env node
/**
 * Cherche, cote ecran, les mecanismes que rien n'alimente - et surtout
 * l'inverse : les valeurs produites que rien n'affiche.
 *
 * check_render.js verifie deja qu'aucune liaison {{ }} ne manque de
 * valeur. Personne ne verifiait le sens inverse. Le garde-manger
 * calculait `provenance` et ne l'affichait JAMAIS : la valeur etait
 * juste, le foyer voyait une barre verte pleine sur une constante.
 * C'est la meme maladie que cote backend, ou un parametre correctement
 * ecrit n'etait fourni par aucun appelant.
 *
 * Trois questions :
 *   1. quelles cles renderVals produit-il que le balisage n'utilise pas ?
 *   2. quel onclick appelle une methode qui n'existe pas ?
 *   3. quelle methode est definie et n'est appelee de nulle part ?
 *
 * Il ne juge pas : une cle peut etre produite pour un ecran pas encore
 * ecrit. Il pose la question, on repond ligne par ligne.
 */
const fs = require('fs');

const src = fs.readFileSync('index.html', 'utf8');
const i = src.indexOf('"<!DOCTYPE');
if (i < 0) { console.error('  template introuvable'); process.exit(1); }
// Le template est une chaine JSON echappee : les barres obliques y sont
// ecrites \/. Chercher dedans sans decoder rend zero sur des chemins
// pourtant utilises - l'erreur du 30/12.
let tpl;
{
  let depth = 0, end = -1;
  for (let k = i; k < src.length; k++) {
    if (src[k] === '\\') { k++; continue; }
    if (src[k] === '"') { depth++; if (depth === 2) { end = k; break; } }
  }
  tpl = JSON.parse(src.slice(i, end + 1));
}

// ── Ce que le balisage utilise ────────────────────────────────────
const utilisees = new Set();
for (const m of tpl.matchAll(/\{\{\s*([A-Za-z_$][\w$]*)/g)) utilisees.add(m[1]);
for (const m of tpl.matchAll(/<sc-(?:if|for)\b[^>]*?(?:value|list)="\s*([A-Za-z_$][\w$]*)/g))
  utilisees.add(m[1]);
// sc-for expose ses elements sous un alias : ce que la boucle lit
// appartient a l'element, pas a renderVals.
const alias = new Set();
for (const m of tpl.matchAll(/<sc-for\b[^>]*?as="\s*([A-Za-z_$][\w$]*)/g)) alias.add(m[1]);

// ── Ce que renderVals produit, reellement ─────────────────────────
const m = tpl.match(/renderVals\(\)\s*\{[\s\S]*?\n  \}/);
if (!m) { console.error('  renderVals introuvable'); process.exit(1); }
let body = m[0].replace(/^renderVals\(\)\s*\{/, '').replace(/\}\s*$/, '');

const base = {
  session: { email: 'test@kerma.app' }, welcomeSeen: true, items: [],
  screen: 'home', flow: 'decision', scn: {}, storeComparison: [],
  itemsCounted: 0, itemsElsewhere: 0, unmatchedNames: [], placeHints: [],
  stockTab: 'low', scanError: '', authMode: 'login', subs: [], subRefused: {},
  authEmail: '', authPassword: '', authLoading: false, authRemember: false,
  authError: '', pickedOnlineId: null, onboarded: true, doneTrips: [],
  compareBasis: 'true', showWhy: true, pendingSaved: 0, checked: {},
  detected: [], household: 4, obStep: 0, stockPredictions: {},
  addMethod: 'type', typeInput: '', menuText: '',
};
const ctx = {
  _geo: null, _tripStore: '',
  gl: (x) => String(x || 'x')[0],
  savings: () => ({ stat: '$0', word: 'less', statLabel: 'x', projection: null }),
  check12: () => '', check14: () => '', dot: () => '',
  _t: (a) => a, _trail: () => {},
  _lastBasketItems: () => ({ ts: '', all: [], fresh: [] }),
  build: () => ({}), qtyProfile: () => ({ unit: 'ct' }),
  TINT: {}, DB: {}, SIMPLE: {}, AISLE_ORDER: [], BACK_FROM: {}, RECIPES: {},
  // Les vraies constantes de la classe. Sans elles, le proxy rend
  // () => {} et renderVals sort NaN - ce qui m'avait pousse, le 30/12,
  // a recopier la table des portions DANS renderVals pour faire passer
  // ce harnais. Un harnais infidele fabrique du code duplique.
  _HH_KEYS: ['adults', 'teens', 'kids', 'toddlers', 'infants'],
  _HH_PORTIONS: { adults: 1, teens: 1, kids: 0.7, toddlers: 0.4, infants: 0 },
};

// Plusieurs etats, parce qu'un ecran ne produit pas les cles d'un autre.
const etats = [
  {},
  { session: null, welcomeSeen: false, flow: null },
  { screen: 'stock', stockTab: 'low' },
  { screen: 'insights' }, { screen: 'profile' }, { screen: 'chat' },
  { flow: 'online', pickedOnlineId: 'rp' },
  { items: [{ id: 1, name: 'Milk', qty: 1, aisle: 'Dairy', options: null, chosen: 0 }],
    itemsCounted: 1,
    storeComparison: [{ id: 'rp', name: 'Ralphs', city: 'MV', items: 40,
                        coupons: 2, total_miles: 5, priced: true, lines: [] }] },
];

const produites = new Set();
for (const extra of etats) {
  const st = Object.assign({}, base, extra);
  const c = Object.assign({}, ctx, { state: st });
  try {
    const f = new Function('s', 'React', 'with(this){ ' + body + ' }');
    const out = f.call(new Proxy(c, {
      get: (t, k) => (k in t ? t[k] : (typeof k === 'string' ? (() => {}) : undefined)),
    }), st, { createElement: () => '' });
    if (out && typeof out === 'object') Object.keys(out).forEach((k) => produites.add(k));
  } catch (e) { /* check_render.js est le juge des plantages, pas nous */ }
}

// ── Les methodes de la classe, et ce que le balisage appelle ──────
const definies = new Set();
// Trois formes coexistent dans cette classe, et n'en lire qu'une rend le
// rapport faux : la premiere version de cet auditeur declarait 27
// « handlers fantomes » qui etaient tous des proprietes-flechees.
//   1. methode classique            nom(args) {
for (const mm of tpl.matchAll(/\n\s{2}(?:async\s+)?([a-zA-Z_$][\w$]*)\s*\([^)]*\)\s*\{/g))
  definies.add(mm[1]);
//   2. propriete flechee            nom = (args) => {     nom = async (args) =>
for (const mm of tpl.matchAll(/\n\s{2}([a-zA-Z_$][\w$]*)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>/g))
  definies.add(mm[1]);
//   3. fonction affectee            nom = function(args) {
for (const mm of tpl.matchAll(/\n\s{2}([a-zA-Z_$][\w$]*)\s*=\s*(?:async\s+)?function\b/g))
  definies.add(mm[1]);
//   4. flechee sans parentheses     nom = x => {
for (const mm of tpl.matchAll(/\n\s{2}([a-zA-Z_$][\w$]*)\s*=\s*(?:async\s*)?[a-zA-Z_$][\w$]*\s*=>/g))
  definies.add(mm[1]);
//   5. affectation a l'execution     this.nom = uneFonctionLocale
// Oubliee au depart, et elle a produit un faux positif coute cher :
// _metaForFn etait annonce inexistant avec 7 sites d'appel, alors qu'il
// est affecte depuis une fonction locale declaree juste au-dessus. Une
// methode peut naitre ailleurs que dans le corps de la classe.
for (const mm of tpl.matchAll(/\bthis\.([a-zA-Z_$][\w$]*)\s*=\s*[^=]/g))
  definies.add(mm[1]);
// DEUX ensembles, pas un - les confondre a produit deux rapports faux
// d'affilee.
//
// `appelees` : ce qui est INVOQUE. Sert a trouver un handler fantome,
// car appeler ce qui n'existe pas est un bouton mort. N'y mettre que
// des appels : `this.DB` est un champ, pas une methode manquante.
const appelees = new Set();
for (const mm of tpl.matchAll(/on[a-z]+="\s*([a-zA-Z_$][\w$]*)\s*\(/g)) appelees.add(mm[1]);
for (const mm of tpl.matchAll(/this\.([a-zA-Z_$][\w$]*)\s*\(/g)) appelees.add(mm[1]);

// `referencees` : ce qui est NOMME, de quelque facon que ce soit. Sert a
// trouver une methode morte. Le moteur lie les handlers par {{ nom }},
// donc renderVals les expose en « nom: this.nom » SANS parentheses :
// n'exiger que l'appel declarait morte toute methode branchee a un
// bouton.
const referencees = new Set(appelees);
for (const mm of tpl.matchAll(/this\.([a-zA-Z_$][\w$]*)/g)) referencees.add(mm[1]);

const MOTEUR = new Set(['renderVals', 'constructor', 'render', 'componentDidMount',
  'componentWillUnmount', 'componentDidUpdate', 'setState', 'forceUpdate',
  'if', 'for', 'while', 'switch', 'catch', 'function', 'return', 'try']);

const jamaisAffichees = [...produites].filter((k) => !utilisees.has(k)).sort();
// Un appel garde n'est pas un bouton mort : `this.X ? this.X() : ''`
// choisit deliberement la branche vide quand X n'existe pas. C'est du
// code defensif, pas une panne - mais ca veut dire que la branche utile
// n'a JAMAIS servi, et ca merite d'etre dit a part.
const gardes = new Set();
for (const mm of tpl.matchAll(/this\.([a-zA-Z_$][\w$]*)\s*(?:\?|&&)/g)) gardes.add(mm[1]);

const handlersFantomes = [...appelees].filter(
  (k) => !definies.has(k) && !MOTEUR.has(k) && !gardes.has(k)).sort();
const appelsToujoursVides = [...appelees].filter(
  (k) => !definies.has(k) && !MOTEUR.has(k) && gardes.has(k)).sort();
const methodesMortes = [...definies].filter(
  (k) => !referencees.has(k) && !MOTEUR.has(k)).sort();

const L = '='.repeat(70);
console.log(L);
console.log('1. VALEURS PRODUITES QUE LE BALISAGE N\'AFFICHE JAMAIS');
console.log(L);
console.log('   Le garde-manger calculait provenance et ne l\'affichait pas :');
console.log('   la valeur etait juste, le foyer voyait une constante.\n');
jamaisAffichees.slice(0, 60).forEach((k) => console.log('   ' + k));
console.log(`\n   total : ${jamaisAffichees.length} sur ${produites.size} produites`);

console.log('\n' + L);
console.log('2. HANDLERS APPELES QUI N\'EXISTENT PAS');
console.log(L + '\n');
handlersFantomes.slice(0, 40).forEach((k) => console.log('   ' + k));
console.log(`\n   total : ${handlersFantomes.length}`);

console.log('\n' + L);
console.log('2b. APPELS GARDES DONT LA BRANCHE UTILE NE SERT JAMAIS');
console.log(L);
console.log('   `this.X ? this.X() : vide` ou X n\'existe pas : pas une');
console.log('   panne, mais la branche utile n\'a jamais tourne.\n');
appelsToujoursVides.slice(0, 40).forEach((k) => {
  const n = [...tpl.matchAll(new RegExp('this\\.' + k + '\\b', 'g'))].length;
  console.log(`   ${k}   (${n} sites d'appel, tous a vide)`);
});
console.log(`\n   total : ${appelsToujoursVides.length}`);

console.log('\n' + L);
console.log('3. METHODES DEFINIES QUE RIEN N\'APPELLE');
console.log(L + '\n');
methodesMortes.slice(0, 60).forEach((k) => console.log('   ' + k));
console.log(`\n   total : ${methodesMortes.length}`);

const SEUIL_AFFICHE = Number(process.env.SEUIL_AFFICHE || 109);
const SEUIL_MORTES = Number(process.env.SEUIL_MORTES || 0);
if (handlersFantomes.length > 0) {
  console.error('\n  ECHEC : un handler appele sans exister est un bouton mort.');
  process.exit(1);
}
if (jamaisAffichees.length > SEUIL_AFFICHE || methodesMortes.length > SEUIL_MORTES) {
  console.error(`\n  ECHEC : ${jamaisAffichees.length} valeurs jamais affichees `
    + `(seuil ${SEUIL_AFFICHE}), ${methodesMortes.length} methodes mortes `
    + `(seuil ${SEUIL_MORTES}).`);
  process.exit(1);
}
console.log(`\n  OK : ${jamaisAffichees.length}/${SEUIL_AFFICHE} jamais affichees, `
  + `${methodesMortes.length}/${SEUIL_MORTES} mortes, 0 handler fantome`);
