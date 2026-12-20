import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "_resolveMeta" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

E = []

# 1. « Review plan » dans la carte Astride et « See today's plan » flottant
#    appelaient tous deux optimize. Deux boutons, une action : le flottant
#    s'efface, celui de la maquette reste.
E.append((
"      showOptimizeCta: screen==='home' && !flow,",
"      showOptimizeCta: false,"))

# 2. « Buy again » lisait les memes predictions que la phrase d'Astride, sans
#    regarder la liste. Il proposait d'ajouter ce qui y etait deja : taper
#    dessus aurait cree un doublon. On n'y laisse que ce qui manque.
E.append((
"""    const recentSuggest = predEntries
      .filter(p => { const k=(p.name||'').toLowerCase(); if(!k||_seen.has(k)) return false; _seen.add(k); return true; })""",
"""    const _onList = new Set((s.items||[]).map(
      it => this._mergeKey(it && it.name)).filter(Boolean));
    const recentSuggest = predEntries
      .filter(p => { const k=(p.name||'').toLowerCase(); if(!k||_seen.has(k)) return false; _seen.add(k); return true; })
      .filter(p => !_onList.has(this._mergeKey(p.name)))"""))

# 3. Un article enregistre avant la table a 87 entrees porte « Other » et le
#    chariot gris pour toujours : build() ne tourne qu'a la creation. On
#    resout a l'affichage, la ou _metaFor est a portee.
E.append((
"""    const mkRow = (i)=>{
      const o = (i.options && i.chosen>=0) ? i.options[i.chosen] : null;
      const unresolved = i.options && i.chosen<0;""",
"""    const _resolveMeta = (i) => {
      if (i && i.aisle && i.aisle !== 'Other') return i;
      const m = _metaFor(i && i.name);
      if (!m || m.aisle === 'Other') return i;
      return { ...i, aisle: m.aisle, emoji: m.emoji, tint: m.tint };
    };
    const mkRow = (i0)=>{
      const i = _resolveMeta(i0);
      const o = (i.options && i.chosen>=0) ? i.options[i.chosen] : null;
      const unresolved = i.options && i.chosen<0;"""))

# 4. La vue par rayon groupait sur l'aisle brut : un article reclasse a
#    l'affichage serait reste range sous « Other ».
E.append((
"      items: items.filter(i=>i.aisle===name).map(i => {",
"      items: items.map(_resolveMeta).filter(i=>i.aisle===name).map(i => {"))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit")
for s in ("_resolveMeta", "_onList", "showOptimizeCta: false"):
    print("   %-24s %d" % (s, tpl.count(s)))
print("   <div>    %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if>  %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
