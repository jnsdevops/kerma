import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "pa.timeText" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

A1 = "      whyNot: a.why_not || ''"
B1 = ("      // Les minutes a cote du montant : ta planche 13 veut les deux\n"
      "      // visibles, jamais l'un converti dans l'autre.\n"
      "      timeText: (a.minutes != null && Number(a.minutes) > 0)\n"
      "        ? (Math.round(Number(a.minutes)) + ' min') : '',\n"
      "      hasTime: (a.minutes != null && Number(a.minutes) > 0),\n"
      + A1)

A2 = '<div style="font-size:14.5px;font-weight:700;color:#2A2722;font-variant-numeric:tabular-nums;flex:none">{{ pa.amount }}</div>'
B2 = ('<div style="display:flex;flex-direction:column;align-items:flex-end;gap:2px;flex:none">\n'
      '                  <div style="font-size:14.5px;font-weight:700;color:#2A2722;font-variant-numeric:tabular-nums">{{ pa.amount }}</div>\n'
      '                  <sc-if value="{{ pa.hasTime }}" hint-placeholder-val="{{ false }}">\n'
      '                  <div style="font-size:12px;color:#5F5A54;font-variant-numeric:tabular-nums">{{ pa.timeText }}</div>\n'
      '                  </sc-if>\n'
      '                </div>')

for lab, a in (("A1", A1), ("A2", A2)):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %s trouvee %d fois - RIEN MODIFIE" % (lab, tpl.count(a)))
        sys.exit(1)

tpl = tpl.replace(A1, B1, 1).replace(A2, B2, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit")
for s in ("pa.timeText", "pa.hasTime", "timeText:"):
    print("   %-16s %d" % (s, tpl.count(s)))
print("   <div>   %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if> %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
