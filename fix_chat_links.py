import json, sys
P = "index.html"
src = open(P, encoding="utf-8").read()
i = src.find('"<!DOCTYPE'); tpl, end = json.JSONDecoder().raw_decode(src[i:])
head, tail = src[:i], src[i+end:]
if "openLink" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

E = []

E.append(("""                     changes: (d.proposed_changes && d.proposed_changes.length)""",
          """                     links: (d.links && d.links.length) ? d.links : null,
                     changes: (d.proposed_changes && d.proposed_changes.length)"""))

E.append(("""  optionsInChat = async (need) => {""",
"""  // Ouvrir hors de l'application : la recette appartient au site qui l'a
  // ecrite, et Kerma n'a pas a la recopier.
  openLink = (url) => {
    if (!/^https?:\\/\\//.test(String(url || ''))) return;
    try { window.open(url, '_blank', 'noopener'); } catch (e) {}
  };
  optionsInChat = async (need) => {"""))

E.append(("""        hasOptions: !!(m.options && m.options.length),""",
"""        hasLinks: !!(m.links && m.links.length),
        linkList: (m.links || []).map(l => ({
          title: String(l.title || l.url || '').slice(0, 80),
          host: String(l.url || '').replace(/^https?:\\/\\//, '').split('/')[0],
          open: () => this.openLink(l.url),
        })),
        hasOptions: !!(m.options && m.options.length),"""))

E.append(("""                    <sc-if value="{{ m.hasOptions }}" hint-placeholder-val="{{ false }}">""",
"""                    <sc-if value="{{ m.hasLinks }}" hint-placeholder-val="{{ false }}">
                      <div style="margin-top:10px;display:flex;flex-direction:column;gap:6px">
                        <sc-for list="{{ m.linkList }}" as="lk" hint-placeholder-count="2">
                          <button onclick="{{ lk.open }}" style="width:100%;text-align:left;display:flex;align-items:center;gap:9px;background:#FAF9F5;border:1px solid rgba(10,43,32,.1);border-radius:12px;padding:9px 11px">
                            <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="#0B7A53" stroke-width="1.6" stroke-linecap="round" style="flex:none"><path d="M9 3h4v4M13 3 7.5 8.5"></path><path d="M12 10v3H3V4h3"></path></svg>
                            <span style="flex:1;min-width:0">
                              <span style="display:block;font-size:13px;font-weight:600;color:#0A2B20;line-height:1.3">{{ lk.title }}</span>
                              <span style="display:block;font-size:11px;font-weight:500;color:#8A9A92;margin-top:1px">{{ lk.host }}</span>
                            </span>
                          </button>
                        </sc-for>
                      </div>
                    </sc-if>
                    <sc-if value="{{ m.hasOptions }}" hint-placeholder-val="{{ false }}">"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK")
for s in ("openLink", "m.hasLinks", "m.linkList"):
    print("   %-14s %d" % (s, tpl.count(s)))
print("   <div> %d/%d   <sc-if> %d/%d   <sc-for> %d/%d" % (
  mk.count("<div"), mk.count("</div>"), mk.count("<sc-if"), mk.count("</sc-if>"),
  mk.count("<sc-for"), mk.count("</sc-for>")))
