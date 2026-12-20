import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "stageSub" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

E = []

# 1. Un besoin reporte sort du chiffrage. Sans ce filtre, reporter
#    n'aurait rien change au plan : le total serait reste le meme.
E.append((
"const rawItems=(s.items||[]).map(it=>({name:it.name,",
"const rawItems=(s.items||[]).filter(it=>!it.deferred).map(it=>({name:it.name,"))

# 2. Reporte, l'article reste sur la liste mais quitte le plan. Sans cette
#    ligne il aurait l'air chiffre alors qu'il ne l'est plus.
E.append((
"""        sub: o ? o.brand : (unresolved ? 'Tap to choose a type' : i.aisle),
        subColor: unresolved ? G : '#A6A19A', subWeight: unresolved ? '600' : '500',""",
"""        sub: i.deferred ? 'Next week \\u2014 not in this trip'
           : (o ? o.brand : (unresolved ? 'Tap to choose a type' : i.aisle)),
        subColor: i.deferred ? '#8A6D1F' : (unresolved ? G : '#A6A19A'),
        subWeight: (i.deferred || unresolved) ? '600' : '500',"""))

# 3. L'etat est mis en attente, pas applique : « Looks good » l'applique
#    d'un coup et rechiffre une fois.
E.append((
"""          rowBg: ref ? '#FBF1F0' : '#fff',
          rowBd: ref ? '#E0BDB6' : 'rgba(17,17,16,.08)',
          undo: () => this.undoRefuse(x.need),""",
"""          isLater: (s.subLater||{})[x.need] === true,
          isSkipped: (s.subSkip||{})[x.need] === true,
          hasStaged: !!((s.subLater||{})[x.need] || (s.subSkip||{})[x.need]),
          stateLabel: (s.subSkip||{})[x.need] ? 'Dropped from this trip'
                    : ((s.subLater||{})[x.need] ? 'Moved to next week' : ''),
          later: () => this.stageSub(x.need, 'later'),
          skipIt: () => this.stageSub(x.need, 'skip'),
          unstage: () => this.stageSub(x.need, ''),
          rowBg: ((s.subLater||{})[x.need] || (s.subSkip||{})[x.need]) ? '#FAF6EC'
               : (ref ? '#FBF1F0' : '#fff'),
          rowBd: ((s.subLater||{})[x.need] || (s.subSkip||{})[x.need]) ? '#DDCFA8'
               : (ref ? '#E0BDB6' : 'rgba(17,17,16,.08)'),
          undo: () => this.undoRefuse(x.need),"""))

# 4. Reporter ou renoncer change la liste : le total affiche ne vaut plus
#    rien. On applique, puis on rechiffre - jamais un prix garde d'une
#    liste qui n'existe plus.
E.append((
"  confirmSubs = () => {",
"""  stageSub = (need, how) => {
    const later = Object.assign({}, this.state.subLater || {});
    const skip  = Object.assign({}, this.state.subSkip  || {});
    delete later[need]; delete skip[need];
    if (how === 'later') later[need] = true;
    if (how === 'skip')  skip[need]  = true;
    this.setState({ subLater: later, subSkip: skip });
  };
  confirmSubs = () => {""",))

E.append((
"""    (this.state.subs||[]).forEach(s => {
      if (!refused[s.need]) this._sendSub(s.need, 'ignored', null);
    });""",
"""    const later = this.state.subLater || {};
    const skip  = this.state.subSkip  || {};
    (this.state.subs||[]).forEach(s => {
      if (!refused[s.need] && !later[s.need] && !skip[s.need]) {
        this._sendSub(s.need, 'ignored', null);
      }
    });
    const staged = Object.keys(later).length + Object.keys(skip).length;
    if (staged) {
      const items = (this.state.items||[])
        .filter(it => !skip[it.name])
        .map(it => later[it.name] ? Object.assign({}, it, { deferred: true }) : it);
      this.setState({ items, subLater: {}, subSkip: {}, subsDone: true }, () => {
        this.saveList(); this._saveListLocal(); this._replanAfterCorrection();
      });
      return;
    }"""))

# 5. Les deux sorties que la planche 10 exige a cote du remplacement :
#    reporter, ou renoncer. Aucune des deux ne coute un appel.
E.append((
"""                </sc-for>
              </div>
            </div>
            </sc-for>""",
"""                </sc-for>
              </div>

              <sc-if value="{{ sb.hasStaged }}" hint-placeholder-val="{{ false }}">
              <div style="display:flex;align-items:center;justify-content:space-between;margin-top:9px;padding-top:9px;border-top:1px solid rgba(17,17,16,.06)">
                <span style="font-size:12.5px;font-weight:600;color:#8A6D1F">{{ sb.stateLabel }}</span>
                <button onclick="{{ sb.unstage }}" style="background:none;border:none;font-size:12.5px;font-weight:600;color:#0B7A53;padding:0;cursor:pointer">Put it back</button>
              </div>
              </sc-if>

              <div style="display:flex;gap:6px;margin-top:7px">
                <button onclick="{{ sb.later }}" style="flex:1;text-align:center;font-size:12px;font-weight:600;color:#4A463F;background:#fff;border:1px solid rgba(17,17,16,.1);border-radius:10px;padding:7px 8px;cursor:pointer">Next week instead</button>
                <button onclick="{{ sb.skipIt }}" style="flex:1;text-align:center;font-size:12px;font-weight:600;color:#4A463F;background:#fff;border:1px solid rgba(17,17,16,.1);border-radius:10px;padding:7px 8px;cursor:pointer">Don't buy it</button>
              </div>
            </div>
            </sc-for>"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit")
for s in ("stageSub", "sb.later", "sb.skipIt", "sb.unstage", "sb.hasStaged",
          "subLater", "subSkip", "i.deferred", "it.deferred", "_replanAfterCorrection"):
    print("   %-22s %d" % (s, tpl.count(s)))
print("   <div>    %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if>  %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
print("   <sc-for> %d / %d" % (mk.count("<sc-for"), mk.count("</sc-for>")))
