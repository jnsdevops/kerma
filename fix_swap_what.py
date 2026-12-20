import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "recordSwap" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

A1 = """    this.setState({ swapAnswered: true });
    if (mis.length !== 1 || unp.length !== 1) return;
    const need = mis[0].name || '', got = unp[0].name || '';
    if (!need || !got) return;"""
B1 = """    if (mis.length !== 1 || unp.length !== 1) { this.setState({ swapAnswered: true }); return; }
    const need = mis[0].name || '', got = unp[0].name || '';
    // L'enregistrement attend la concession nommee : sans attribut dans
    // changes, _compute_rules ne tallie rien et l'acceptation n'apprend rien.
    this.setState({ swapAnswered: true,
      swapPair: (remember && need && got) ? { need: need, got: got } : null });
    if (!need || !got) return;"""

A2 = """      if (remember) {
        await this._fetchT(this._RAILWAY + '/v1/substitutions/decide', {
          method:'POST',
          headers:{ 'Content-Type':'application/json', 'Authorization':'Bearer ' + token },
          body: JSON.stringify({ need: need, offered: got, outcome: 'accepted',
            refused_attribute: null, changes: [], category: '',
            store: this._tripStore || '', authority: null })
        });
      }
"""
B2 = ""

METHOD = '''  // La concession, nommee par le foyer. Facultative (spec 8) : sautee,
  // on enregistre quand meme la categorie, qui elle est une donnee.
  recordSwap = async (attribute) => {
    const p = this.state.swapPair;
    this.setState({ swapPair: null });
    if (!p) return;
    try {
      const token = await this.getToken(); if (!token) return;
      await this._fetchT(this._RAILWAY + '/v1/substitutions/decide', {
        method:'POST',
        headers:{ 'Content-Type':'application/json', 'Authorization':'Bearer ' + token },
        body: JSON.stringify({ need: p.need, offered: p.got, outcome: 'accepted',
          refused_attribute: null,
          changes: attribute ? [{ attribute: attribute }] : [],
          category: (this._categoryOf && this._categoryOf(p.need)) || '',
          store: this._tripStore || '', authority: null })
      });
    } catch (e) { console.warn('[Kerma] swap record', e); }
  };
'''
A3 = "  removeStockItem = async (name) => {"
B3 = METHOD + A3

A4 = "    const _swRl = ((s.reconcile || {}).lines) || [];"
B4 = "    const _swPair = s.swapPair || null;\n" + A4

A5 = "askSwap: _swOne,"
B5 = ("askSwapWhat: !!_swPair,\n"
      "      swapWhatNeed: _swPair ? _swPair.need : '',\n"
      "      swapWhatBrand: () => this.recordSwap('brand'),\n"
      "      swapWhatSize: () => this.recordSwap('size'),\n"
      "      swapWhatType: () => this.recordSwap('variant'),\n"
      "      swapWhatSkip: () => this.recordSwap(null),\n"
      "      " + A5)

A6 = '<button onclick="{{ swapNo }}"'
CARD = '''<sc-if value="{{ askSwapWhat }}" hint-placeholder-val="{{ false }}">
          <div style="background:#fff;border-radius:18px;padding:18px;margin-top:10px;box-shadow:0 1px 3px rgba(17,17,16,.05)">
            <div style="font-size:14.5px;font-weight:600;color:#111110;letter-spacing:-.3px;line-height:1.45">What changed, compared with {{ swapWhatNeed }}?</div>
            <div style="font-size:12.5px;color:#5F5A54;margin-top:4px;line-height:1.45">Optional \\u2014 but it is the only way I learn something useful from this.</div>
            <div style="display:flex;gap:8px;margin-top:13px">
              <button onclick="{{ swapWhatBrand }}" style="flex:1;height:44px;border-radius:12px;background:#EAF5F0;font-size:14px;font-weight:700;color:#0B7A53">Brand</button>
              <button onclick="{{ swapWhatSize }}" style="flex:1;height:44px;border-radius:12px;background:#EAF5F0;font-size:14px;font-weight:700;color:#0B7A53">Size</button>
              <button onclick="{{ swapWhatType }}" style="flex:1;height:44px;border-radius:12px;background:#EAF5F0;font-size:14px;font-weight:700;color:#0B7A53">Type</button>
            </div>
            <button onclick="{{ swapWhatSkip }}" style="width:100%;height:42px;border-radius:12px;background:transparent;font-size:13.5px;font-weight:600;color:#8A857D;margin-top:8px">Skip</button>
          </div>
          </sc-if>
          '''

E = [("A1", A1, B1), ("A2", A2, B2), ("A3", A3, B3), ("A4", A4, B4), ("A5", A5, B5)]
for lab, a, b in E:
    if tpl.count(a) != 1:
        print("ERREUR: ancre %s trouvee %d fois - RIEN MODIFIE" % (lab, tpl.count(a)))
        sys.exit(1)
if tpl.count(A6) != 1:
    print("ERREUR: ancre A6 trouvee %d fois - RIEN MODIFIE" % tpl.count(A6)); sys.exit(1)

for lab, a, b in E:
    tpl = tpl.replace(a, b, 1)

k = tpl.index(A6)
k = tpl.index("</sc-if>", k) + len("</sc-if>")
while k < len(tpl) and tpl[k] in "\n\r\t ":
    k += 1
tpl = tpl[:k] + CARD + tpl[k:]

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit")
for s in ("recordSwap", "askSwapWhat", "swapPair", "{{ swapWhatBrand }}",
          "if (remember)", "changes: []"):
    print("   %-20s %d" % (s, tpl.count(s)))
print("   <div>   %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if> %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
