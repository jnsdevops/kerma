import json, sys
P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]
if "_metaForFn(k)" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

A = """    const it = (this.state.items || []).filter(
      x => String(x.name || '').toLowerCase().trim() === k)[0];
    return (it && it.intent && it.intent.category) || '';"""
B = """    const it = (this.state.items || []).filter(
      x => String(x.name || '').toLowerCase().trim() === k)[0];
    const declared = (it && it.intent && it.intent.category) || '';
    if (declared) return declared;
    // Une decision de substitution se joue a la reconciliation, quand la
    // course est finie et la liste vidée : l'article n'est plus la, la
    // categorie partait vide, et le serveur rangeait tout sous « Other ».
    // Une regle apprise sur la moutarde s'appliquait alors au shampooing.
    // La table a 87 entrees repond par mot-cle, sans liste.
    const m = this._metaForFn ? this._metaForFn(k) : null;
    return (m && m.aisle && m.aisle !== 'Other') ? m.aisle : '';"""

if tpl.count(A) != 1:
    print("ERREUR: ancre trouvee %d fois" % tpl.count(A)); sys.exit(1)
tpl = tpl.replace(A, B, 1)
open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
print("OK  _metaForFn dans _categoryOf :", tpl.count("_metaForFn"))
