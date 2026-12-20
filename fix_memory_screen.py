import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "loadRules" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

METHOD = '''  // /v1/substitutions/rules existait depuis des mois et aucun ecran ne
  // l'appelait. Le foyer doit pouvoir voir ce que Kerma a conclu de lui.
  loadRules = async () => {
    try {
      const token = await this.getToken(); if (!token) return;
      const r = await this._fetchT(this._RAILWAY + '/v1/substitutions/rules',
        { headers: { 'Authorization': 'Bearer ' + token } });
      if (!r.ok) { this.setState({ rulesErr: true }); return; }
      const d = await r.json();
      this.setState({ learnedRules: (d && d.rules) || [],
                      learnedDecisions: (d && d.decisions) || 0,
                      rulesErr: false });
    } catch (e) { this.setState({ rulesErr: true }); }
  };
'''

DERIV = '''    // Le backend calcule confidence = min(1, total/8) : c'est un volume de
    // preuves, pas une confiance. L'afficher en pourcentage serait de la
    // precision non fondee. On montre les comptes reels.
    const _RIG = { strong: 'Rigid \\u2014 I ask before changing this',
                   soft:   'Sometimes flexible \\u2014 I ask when it matters',
                   free:   'Flexible \\u2014 you have accepted changes here' };
    const _lrRaw = Array.isArray(s.learnedRules) ? s.learnedRules : [];
    const _learned = _lrRaw.slice(0, 12).map(r => ({
      what: String((r.category || 'other') + ' \\u00b7 ' + (r.attribute || '')).trim(),
      rigidity: _RIG[r.rigidity] || String(r.rigidity || ''),
      evidence: (r.accepted || 0) + ' accepted \\u00b7 ' + (r.refused || 0) + ' refused'
    }));
    const _decN = Number(s.learnedDecisions) || 0;
'''

A1 = "  removeStockItem = async (name) => {"
B1 = METHOD + A1

A2 = "go(screen){ this.setState({ screen, flow: null }); this.toTop(); }"
B2 = ("go(screen){ this.setState({ screen, flow: null }); this.toTop();\n"
      "    if (screen === 'profile') this.loadRules(); }")

A3 = "    const _swRl = ((s.reconcile || {}).lines) || [];"
B3 = DERIV + A3

A4 = "askSwap: _swOne,"
B4 = ("learned: _learned, hasLearned: _learned.length > 0,\n"
      "      learnedNone: _learned.length === 0,\n"
      "      learnedFoot: _decN + ' decision' + (_decN === 1 ? '' : 's') + ' recorded so far',\n"
      "      " + A4)

A5 = "          <!-- REINITIALISATION : une action destructrice vit avec les"
SECTION = '''          <!-- CE QUE KERMA A APPRIS : une regle inspectable est une regle
               que le foyer peut contester. -->
          <div style="font-size:11px;font-weight:700;letter-spacing:.4px;text-transform:uppercase;color:#8A857D;margin:4px 0 9px 2px">WHAT ASTRIDE HAS LEARNED</div>
          <sc-if value="{{ hasLearned }}" hint-placeholder-val="{{ false }}">
          <div style="background:#fff;border-radius:14px;padding:4px 16px;margin-bottom:9px">
            <sc-for list="{{ learned }}" as="lr" hint-placeholder-count="2">
              <div style="padding:13px 0;border-bottom:1px solid #F4F2EC">
                <div style="font-size:14.5px;font-weight:600;color:#111110;letter-spacing:-.2px;text-transform:capitalize">{{ lr.what }}</div>
                <div style="font-size:12.5px;color:#5F5A54;margin-top:2px;line-height:1.45">{{ lr.rigidity }}</div>
                <div style="font-size:11.5px;color:#8A857D;margin-top:3px;font-variant-numeric:tabular-nums">{{ lr.evidence }}</div>
              </div>
            </sc-for>
            <div style="font-size:11.5px;color:#8A857D;padding:11px 0 13px;font-variant-numeric:tabular-nums">{{ learnedFoot }}</div>
          </div>
          </sc-if>
          <sc-if value="{{ learnedNone }}" hint-placeholder-val="{{ true }}">
          <div style="background:#fff;border-radius:14px;padding:16px;margin-bottom:9px">
            <div style="font-size:14px;font-weight:600;color:#111110;letter-spacing:-.2px">Nothing concluded yet</div>
            <div style="font-size:12.5px;color:#5F5A54;margin-top:4px;line-height:1.5">I wait for three matching decisions on the same attribute before I conclude anything. One acceptance can just mean you were in a hurry.</div>
            <div style="font-size:11.5px;color:#8A857D;margin-top:7px;font-variant-numeric:tabular-nums">{{ learnedFoot }}</div>
          </div>
          </sc-if>
'''
B5 = SECTION + A5

E = [("A1", A1, B1), ("A2", A2, B2), ("A3", A3, B3), ("A4", A4, B4), ("A5", A5, B5)]
for lab, a, b in E:
    if tpl.count(a) != 1:
        print("ERREUR: ancre %s trouvee %d fois - RIEN MODIFIE" % (lab, tpl.count(a)))
        sys.exit(1)
for lab, a, b in E:
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: 5 remplacements ecrits")
for s in ("loadRules", "hasLearned", "learnedNone", "{{ lr.evidence }}", "_learned"):
    print("   %-18s %d" % (s, tpl.count(s)))
print("   <div>   %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if> %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
print("   <sc-for> %d / %d" % (mk.count("<sc-for"), mk.count("</sc-for>")))
