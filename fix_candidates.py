import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "krogerForId" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

A1 = "browseShelf = async (name) => {"
B1 = "browseShelf = async (name, forId) => {"

A2 = """this.setState({ typeInput:'', flow:'krogerPick', krogerLoading:true,
                    krogerResults:[], krogerQuery:v, krogerAddedCount:0 });"""
B2 = """this.setState({ typeInput:'', flow:'krogerPick', krogerLoading:true,
                    krogerResults:[], krogerQuery:v, krogerAddedCount:0,
                    krogerForId: forId || null });"""

S3 = "pickKroger(idx){"
E3 = "  closeKrogerPick = () => {"
B3 = """pickKroger(idx){
    const p = this.state.krogerResults[idx];
    if (!p) return;
    const opt = { label:p.brand||p.name, brand:(p.brand?p.brand+' \\u00b7 ':'')+(p.size||''),
      price:'$'+p.price.toFixed(2), store:(p.store||p.store_name||'Kroger'),
      best:false, image:p.image, source:'kroger', sourcedAt: Date.now() };
    const forId = this.state.krogerForId;
    const target = forId
      ? (this.state.items||[]).filter(it => it && it.id === forId)[0] : null;
    if (target) {
      // Accepter plusieurs references pour UN besoin n'augmente pas la
      // quantite : elles deviennent des candidats de cet article et
      // l'optimiseur choisit parmi eux (spec 7). Creer un article par
      // produit accepte faisait acheter trois pots au lieu d'un.
      this.setState(s => ({
        items: (s.items||[]).map(it => {
          if (!it || it.id !== forId) return it;
          const prev = Array.isArray(it.options) ? it.options : [];
          const first = prev.length === 0;
          return Object.assign({}, it, {
            options: prev.concat([first ? Object.assign({}, opt, {best:true}) : opt]),
            chosen: first ? 0 : ((it.chosen >= 0) ? it.chosen : 0),
            image: it.image || p.image
          });
        }),
        krogerResults: s.krogerResults.filter((_,i)=>i!==idx),
        krogerAddedCount: (s.krogerAddedCount||0)+1,
      }), () => { this.checkAvailability(); this._queueSave(); });
      return;
    }
    const item = { id:this.nid(), name:p.name, qty:1, aisle:'Grocery', emoji:'', tint:'#EFEDE8',
      options:[Object.assign({}, opt, {best:true})], chosen:0, image:p.image };
    this.setState(s => ({
      items:[...s.items, item],
      krogerResults: s.krogerResults.filter((_,i)=>i!==idx),
      krogerAddedCount: (s.krogerAddedCount||0)+1,
    }), () => { this.checkAvailability(); this._queueSave(); });
  }
"""

A4 = "closeKrogerPick = () => { this.setState({ flow:null, krogerResults:[], krogerQuery:'', krogerAddedCount:0 }); };"
B4 = "closeKrogerPick = () => { this.setState({ flow:null, krogerResults:[], krogerQuery:'', krogerAddedCount:0, krogerForId:null }); };"

A5 = "browse:()=>this.browseShelf(it.name) };"
B5 = "browse:()=>this.browseShelf(it.name, it.id) };"

A6 = "krogerAddedLabel: (s.krogerAddedCount||0)+' added',"
B6 = "krogerAddedLabel: (s.krogerAddedCount||0)+(s.krogerForId?' kept as options':' added'),"

A7 = "krogerHasAdded: (s.krogerAddedCount||0)>0,"
B7 = "krogerForNeed: !!s.krogerForId,\n      " + A7

A8 = '>Results for "{{ krogerQueryLabel }}"</div>'
B8 = A8 + '''
          <sc-if value="{{ krogerForNeed }}" hint-placeholder-val="{{ false }}">
          <div style="font-size:12.5px;font-weight:600;color:#0B7A53;margin-bottom:4px;line-height:1.45">Candidates for {{ krogerQueryLabel }} \\u2014 accepting several doesn\\u2019t add quantity.</div>
          </sc-if>'''

E = [("A1", A1, B1), ("A2", A2, B2), ("A4", A4, B4), ("A5", A5, B5),
     ("A6", A6, B6), ("A7", A7, B7), ("A8", A8, B8)]
for lab, a, b in E:
    if tpl.count(a) != 1:
        print("ERREUR: ancre %s trouvee %d fois - RIEN MODIFIE" % (lab, tpl.count(a)))
        sys.exit(1)
for lab, m in (("S3", S3), ("E3", E3)):
    if tpl.count(m) != 1:
        print("ERREUR: marqueur %s trouve %d fois - RIEN MODIFIE" % (lab, tpl.count(m)))
        sys.exit(1)

i3 = tpl.index(S3); j3 = tpl.index(E3)
if j3 < i3:
    print("ERREUR: marqueurs inverses - RIEN MODIFIE"); sys.exit(1)
tpl = tpl[:i3] + B3 + tpl[j3:]

for lab, a, b in E:
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit")
for s in ("krogerForId", "krogerForNeed", "browseShelf(it.name, it.id)",
          "kept as options", "items:[...s.items, item]"):
    print("   %-30s %d" % (s, tpl.count(s)))
print("   <div>   %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if> %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
