"""L'ecran Insights montre des depenses mesurees, plus une economie declaree.

Le bloc precedent annoncait une economie que Kerma ne savait pas calculer :
saving valait 0.0 sur chaque scenario, faute d'une reference a ce que ce
foyer paie d'habitude. On le remplace par ce qui se verifie ligne a ligne
contre les tickets : ce qui a ete depense, ou, et en quoi.

La regle de conception qui commande tout le reste : les categories
somment a ce qu'on sait detailler, jamais au total. La difference est
affichee, en or, a cote du total. Un camembert qui ferait 100 % du total
serait un joli graphique et un mensonge - et c'est exactement ce qu'on
reprochait au 0,00 $ de dimanche.
"""
import json
import re
import sys

PATH = "index.html"

NEW_BLOCK = """<sc-if value="{{ spendHas }}" hint-placeholder-val="{{ false }}">
          <div style="position:relative;background:linear-gradient(158deg,#166B4A 0%,#0C3B2A 100%);border:1px solid rgba(141,230,176,.18);border-radius:26px;padding:24px 22px;color:#fff;overflow:hidden">
            <div style="position:absolute;right:-60px;top:-70px;width:200px;height:200px;border-radius:50%;background:radial-gradient(circle,rgba(141,230,176,.18),transparent 70%);pointer-events:none"></div>
            <div style="position:relative">
              <div style="font-size:12.5px;font-weight:600;color:#9FD9BB;letter-spacing:.4px;text-transform:uppercase">{{ spendPeriod }}</div>
              <div style="font-size:52px;font-weight:700;letter-spacing:-2px;color:#FFFFFF;line-height:1.04;margin-top:6px">{{ spendTotal }}</div>
              <div style="font-size:14.5px;font-weight:500;color:#9FBCAE;margin-top:6px;letter-spacing:-.2px">{{ spendSub }}</div>
              <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:14px">
                <span style="font-size:12px;font-weight:600;color:#DCEFE5;background:rgba(255,255,255,.12);border-radius:9px;padding:6px 11px">{{ spendItemised }}</span>
                <sc-if value="{{ spendHasGap }}" hint-placeholder-val="{{ true }}">
                  <span style="font-size:12px;font-weight:600;color:#F0CE84;background:rgba(240,206,132,.14);border:1px solid rgba(240,206,132,.3);border-radius:9px;padding:6px 11px">{{ spendGap }}</span>
                </sc-if>
              </div>
            </div>
          </div>

          <div style="display:flex;gap:10px;background:#11402F;border:1px solid rgba(141,230,176,.16);border-radius:18px;padding:15px 16px;margin-top:14px">
            <span style="flex:none;margin-top:2px"><svg width="15" height="15" viewBox="0 0 24 24"><path d="M12 2.6 13.9 9 20.4 11 13.9 13 12 19.4 10.1 13 3.6 11 10.1 9 12 2.6Z" fill="#8DE6B0"></path></svg></span>
            <span style="font-size:13.5px;font-weight:500;color:#CFE6DA;letter-spacing:-.1px;line-height:1.5">{{ spendObservation }}</span>
          </div>

          <sc-if value="{{ spendHasCats }}" hint-placeholder-val="{{ true }}">
            <div style="font-size:12px;font-weight:700;color:#9FD9BB;letter-spacing:.4px;text-transform:uppercase;margin:26px 2px 12px">Where it went</div>
            <div style="background:#11402F;border:1px solid rgba(141,230,176,.16);border-radius:20px;padding:18px 18px 8px">
              <sc-for list="{{ spendCats }}" as="c" hint-placeholder-count="4">
                <div style="margin-bottom:15px">
                  <div style="display:flex;justify-content:space-between;align-items:baseline">
                    <span style="font-size:14.5px;font-weight:600;color:#EAF5EF;letter-spacing:-.2px;text-transform:capitalize">{{ c.name }}</span>
                    <span style="font-size:14.5px;font-weight:700;color:#FFFFFF;letter-spacing:-.3px">{{ c.amt }}</span>
                  </div>
                  <div style="height:7px;border-radius:4px;background:rgba(255,255,255,.08);margin-top:7px;overflow:hidden">
                    <div style="height:7px;border-radius:4px;background:#8DE6B0;width:{{ c.w }}"></div>
                  </div>
                </div>
              </sc-for>
            </div>
            <div style="font-size:12.5px;font-weight:500;color:#9FBCAE;letter-spacing:-.1px;line-height:1.45;margin:10px 4px 0">{{ spendCoverNote }}</div>
          </sc-if>

          <sc-if value="{{ spendHasMonths }}" hint-placeholder-val="{{ true }}">
            <div style="font-size:12px;font-weight:700;color:#9FD9BB;letter-spacing:.4px;text-transform:uppercase;margin:26px 2px 12px">Month by month</div>
            <div style="background:#11402F;border:1px solid rgba(141,230,176,.16);border-radius:20px;padding:18px 18px 8px">
              <sc-for list="{{ spendMonths }}" as="m" hint-placeholder-count="3">
                <div style="margin-bottom:15px">
                  <div style="display:flex;justify-content:space-between;align-items:baseline">
                    <span style="font-size:14px;font-weight:600;color:#EAF5EF;letter-spacing:-.2px">{{ m.name }}</span>
                    <span style="font-size:14px;font-weight:700;color:#FFFFFF;letter-spacing:-.3px">{{ m.amt }}</span>
                  </div>
                  <div style="height:7px;border-radius:4px;background:rgba(255,255,255,.08);margin-top:7px;overflow:hidden">
                    <div style="height:7px;border-radius:4px;background:#F0CE84;width:{{ m.w }}"></div>
                  </div>
                </div>
              </sc-for>
            </div>
          </sc-if>

          <sc-if value="{{ spendHasStores }}" hint-placeholder-val="{{ true }}">
            <div style="font-size:12px;font-weight:700;color:#9FD9BB;letter-spacing:.4px;text-transform:uppercase;margin:26px 2px 12px">Where you shopped</div>
            <div style="background:#FFFFFF;border-radius:20px;padding:6px 16px">
              <sc-for list="{{ spendStores }}" as="st" hint-placeholder-count="2">
                <div style="display:flex;justify-content:space-between;align-items:center;padding:13px 0;border-bottom:1px solid rgba(17,17,16,.06)">
                  <span style="font-size:15px;font-weight:600;color:#0A2B20;letter-spacing:-.3px">{{ st.name }}</span>
                  <span style="font-size:15px;font-weight:700;color:#0B7A53;letter-spacing:-.3px">{{ st.amt }}</span>
                </div>
              </sc-for>
            </div>
          </sc-if>

          <sc-if value="{{ spendIncomplete }}" hint-placeholder-val="{{ false }}">
            <div style="font-size:12.5px;font-weight:600;color:#F0CE84;background:rgba(240,206,132,.1);border:1px solid rgba(240,206,132,.24);border-radius:14px;padding:12px 14px;margin-top:18px;line-height:1.45">Some of your history didn&#8217;t load just now, so these numbers may be short. They aren&#8217;t zero &#8212; I just couldn&#8217;t read everything.</div>
          </sc-if>
          </sc-if>"""

VM_ANCHOR = """      // item sheet
      ai
    };"""

VM_NEW = """      // ── Depenses mesurees ────────────────────────────────────
      // Les categories somment a ce qu'on sait detailler, jamais au
      // total : la largeur des barres se calcule sur « itemised », et
      // l'ecart est affiche a part. Repartir ce qu'on ignore ferait un
      // joli graphique et un mensonge.
      ...(() => {
        const sp = s.spending;
        const _m = (v) => '$' + (Number(v) || 0).toFixed(2);
        if (!sp || !sp.trips) {
          return { spendHas: false, spendHasCats: false, spendHasMonths: false,
                   spendHasStores: false, spendHasGap: false,
                   spendIncomplete: false, spendCats: [], spendMonths: [],
                   spendStores: [] };
        }
        const cats = sp.by_category || [];
        const months = sp.by_month || [];
        const stores = sp.by_store || [];
        const catMax = cats.reduce((a, c) => Math.max(a, c.amount || 0), 0);
        const monMax = months.reduce((a, c) => Math.max(a, c.amount || 0), 0);
        const pct = (v, max) => (max > 0
          ? Math.max(3, Math.round(100 * (Number(v) || 0) / max)) : 0) + '%';
        const gap = Number(sp.unexplained) || 0;
        return {
          spendHas: true,
          spendPeriod: 'Spent in the last ' + (sp.days || 90) + ' days',
          spendTotal: _m(sp.total),
          spendSub: sp.trips + (sp.trips > 1 ? ' trips' : ' trip')
                    + ' \\u00b7 ' + _m(sp.basket_average) + ' a basket',
          spendItemised: _m(sp.itemised) + ' itemised',
          spendHasGap: gap > 0.005,
          spendGap: _m(gap) + ' not itemised yet',
          spendObservation: sp.observation || '',
          spendHasCats: cats.length > 0,
          spendCats: cats.map(c => ({ name: c.category, amt: _m(c.amount),
                                      w: pct(c.amount, catMax) })),
          // Un seul mois ne se compare a rien : la barre serait pleine et
          // ne dirait rien de plus que le total deja affiche au-dessus.
          spendHasMonths: months.length > 1,
          spendMonths: months.map(m => ({ name: m.month, amt: _m(m.amount),
                                          w: pct(m.amount, monMax) })),
          spendHasStores: stores.length > 0,
          spendStores: stores.map(st => ({ name: st.store, amt: _m(st.amount) })),
          spendCoverNote: gap > 0.005
            ? ('These add up to ' + _m(sp.itemised) + ', not ' + _m(sp.total)
               + ' \\u2014 the rest is from trips whose receipt I haven\\u2019t read.')
            : 'Every dollar above is itemised from a receipt.',
          spendIncomplete: Array.isArray(sp.incomplete) && sp.incomplete.length > 0,
        };
      })(),
      // item sheet
      ai
    };"""

STATE_OLD = "    flexPolicy: {},\n"
STATE_NEW = (STATE_OLD +
             "    // Les depenses reelles, lues au serveur. null = pas encore\n"
             "    // demande ; un objet a zero course = demande, et vide.\n"
             "    spending: null,\n")

LOADER_ANCHOR = "  _n = 100;\n"
LOADER_NEW = """  loadSpending = async () => {
    try {
      const token = await this.getToken(); if (!token) return;
      const r = await this._fetchT(this._RAILWAY + '/v1/spending?days=90', {
        headers:{ 'Authorization':'Bearer ' + token } });
      if (!r.ok) return;
      const d = await r.json();
      if (d) this.setState({ spending: d });
    } catch(e) { /* un tableau de bord absent n'empeche pas de faire ses courses */ }
  };
  _n = 100;
"""

MOUNT_OLD = "this.loadProfile(); this.loadTrips(); this.loadFlex(); this._consumeJoin();"
MOUNT_NEW = ("this.loadProfile(); this.loadTrips(); this.loadFlex(); "
             "this.loadSpending(); this._consumeJoin();")


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end_j = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    # Le bloc « savings » : on le delimite en comptant les balises, jamais
    # en devinant sa fin.
    start = doc.find('<sc-if value="{{ hasTrips }}"')
    if start < 0:
        print("RIEN MODIFIE : bloc hasTrips introuvable")
        return 1
    depth, stop = 0, -1
    for m in re.finditer(r"<sc-if\b|</sc-if>", doc[start:]):
        depth += 1 if m.group(0).startswith("<sc-if") else -1
        if depth == 0:
            stop = start + m.end()
            break
    if stop < 0:
        print("RIEN MODIFIE : fin du bloc hasTrips introuvable")
        return 1
    if not (3000 < stop - start < 12000):
        print(f"RIEN MODIFIE : bloc de taille inattendue ({stop-start})")
        return 1

    for name, t, want in (("vue", VM_ANCHOR, 1), ("etat", STATE_OLD, 1),
                          ("loader", LOADER_ANCHOR, 1),
                          ("mount", MOUNT_OLD, 2)):
        if doc.count(t) != want:
            print(f"RIEN MODIFIE : {name} trouve {doc.count(t)} fois, "
                  f"attendu {want}")
            return 1

    doc = doc[:start] + NEW_BLOCK + doc[stop:]
    doc = doc.replace(VM_ANCHOR, VM_NEW)
    doc = doc.replace(STATE_OLD, STATE_NEW)
    doc = doc.replace(LOADER_ANCHOR, LOADER_NEW)
    doc = doc.replace(MOUNT_OLD, MOUNT_NEW)

    lines[idx] = json.dumps(doc).replace("/", "\\/") + lines[idx].strip()[end_j:]
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  l'ecran Insights montre des depenses mesurees")
    return 0


if __name__ == "__main__":
    sys.exit(main())
