import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "forgetRule" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

METHOD = '''  // Une regle n'est pas stockee : elle se recalcule depuis les decisions.
  // L'oublier, c'est retirer les observations qui la fondent. Le serveur
  // dit quels autres attributs perdent des preuves au passage ; on le
  // repete au foyer plutot que de le laisser le decouvrir.
  forgetRule = async (cat, attr) => {
    if (!cat || !attr) return;
    if (!window.confirm('Forget what I learned about ' + cat + ' / ' + attr
        + '? I delete the decisions behind it.')) return;
    try {
      const token = await this.getToken(); if (!token) return;
      const r = await this._fetchT(this._RAILWAY + '/v1/substitutions/rule?category='
        + encodeURIComponent(cat) + '&attribute=' + encodeURIComponent(attr),
        { method:'DELETE', headers:{ 'Authorization':'Bearer ' + token } });
      if (!r.ok) { window.alert("Couldn't remove that. Nothing was changed."); return; }
      const d = await r.json();
      const also = (d && d.also_affected) || [];
      if (also.length) {
        window.alert('Done. Those same decisions also supported: '
          + also.join(', ') + '. They lost evidence too.');
      }
      await this.loadRules();
    } catch (e) {
      window.alert("Couldn't reach Kerma. Nothing was changed.");
    }
  };
'''

A1 = "  loadRules = async () => {"
B1 = METHOD + A1

A2 = "const _learned = _lrRaw.slice(0, 12).map(r => ({"
B2 = (A2 + "\n      forget: () => this.forgetRule(r.category || 'other', r.attribute || ''),")

A3 = '<div style="font-size:11.5px;color:#8A857D;margin-top:3px;font-variant-numeric:tabular-nums">{{ lr.evidence }}</div>'
B3 = ('<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;margin-top:3px">\n'
      '                  <div style="font-size:11.5px;color:#8A857D;font-variant-numeric:tabular-nums">{{ lr.evidence }}</div>\n'
      '                  <button onclick="{{ lr.forget }}" style="height:30px;padding:0 12px;border-radius:9px;background:#F4F2EC;font-size:12px;font-weight:700;color:#6E6A64;flex:none">Forget</button>\n'
      '                </div>')

E = [("A1", A1, B1), ("A2", A2, B2), ("A3", A3, B3)]
for lab, a, b in E:
    if tpl.count(a) != 1:
        print("ERREUR: ancre %s trouvee %d fois - RIEN MODIFIE" % (lab, tpl.count(a)))
        sys.exit(1)
for lab, a, b in E:
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit")
for s in ("forgetRule", "{{ lr.forget }}", "substitutions/rule?category",
          "also_affected"):
    print("   %-30s %d" % (s, tpl.count(s)))
print("   <div>   %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if> %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
