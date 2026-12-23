import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]
if "hhComp" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

E = []

# 1. La composition, et sa derivation depuis l'ancien nombre unique.
E.append(("  saveProfile = async () => {",
"""  // Le foyer n'etait qu'un nombre : « 6 ». Astride ne pouvait pas doser,
  // parce qu'un adolescent mange comme un adulte et un bambin non. On garde
  // le total en phase pour tout ce qui lisait s.household.
  _HH_KEYS = ['adults', 'teens', 'kids', 'toddlers'];
  _hhFrom(n){
    const t = Math.max(1, Number(n) || 2);
    return { adults: Math.min(2, t), teens: 0,
             kids: Math.max(0, t - Math.min(2, t)), toddlers: 0 };
  }
  _hhComp(){
    const c = this.state.hhComp;
    if (c && typeof c.adults === 'number') return c;
    return this._hhFrom(this.state.household);
  }
  _hhTotal(c){
    return this._HH_KEYS.reduce((n, k) => n + (Number(c[k]) || 0), 0);
  }
  _hhLabel(c){
    const L = { adults:'adult', teens:'teen', kids:'child', toddlers:'toddler' };
    const P = { adults:'adults', teens:'teens', kids:'children', toddlers:'toddlers' };
    const parts = this._HH_KEYS
      .filter(k => Number(c[k]) > 0)
      .map(k => Number(c[k]) + ' ' + (Number(c[k]) === 1 ? L[k] : P[k]));
    return parts.length ? parts.join(' \\u00b7 ') : 'Not set';
  }
  goPeople = () => {
    this.setState({ screen: 'people', hhComp: this._hhComp() });
    this.toTop();
  };
  bumpHh = (key, d) => {
    const c = Object.assign({}, this._hhComp());
    const floor = (key === 'adults') ? 1 : 0;
    c[key] = Math.max(floor, Math.min(12, (Number(c[key]) || 0) + d));
    this.setState({ hhComp: c, household: this._hhTotal(c) });
  };
  savePeople = () => {
    const c = this._hhComp();
    this.setState({ hhComp: c, household: this._hhTotal(c), screen: 'profile' },
      () => { this.saveProfile(); this.toTop(); });
  };
  saveProfile = async () => {"""))

# 2. Le profil transporte la composition.
E.append(("""    const prefs = { onboarded:true, household:s.household, vehicle:s.vehicle,""",
          """    const prefs = { onboarded:true, household:s.household, members:this._hhComp(),
                    vehicle:s.vehicle,"""))

E.append(("""      if (typeof pr.household === 'number') next.household = pr.household;""",
"""      if (typeof pr.household === 'number') next.household = pr.household;
      // Les comptes d'avant n'ont qu'un nombre : on en deduit une
      // composition plausible plutot que de leur reposer la question.
      next.hhComp = (pr.members && typeof pr.members.adults === 'number')
        ? pr.members : this._hhFrom(pr.household);
      next.household = this._hhTotal(next.hhComp);"""))

# 3. Ce qui part au moteur et a Astride : la vraie composition.
E.append(("""            household: { members: {
              adults: (Number(this.state.household) >= 2 ? 2 : 1),
              kids: (Number(this.state.household) > 2
                     ? Number(this.state.household) - 2 : 0) } } })""",
          """            household: { members: this._hhComp() } })"""))

E.append(("const hh={members:{adults:s.household>=2?2:1,kids:s.household>2?s.household-2:0},",
          "const hh={members:this._hhComp(),"))

# 4. Les valeurs de l'ecran, calculees sur place depuis s.
E.append(("      isChat: screen === 'chat',",
"""      isPeople: screen === 'people',
      goPeople: this.goPeople,
      savePeople: this.savePeople,
      hhRows: (() => {
        const c = (s.hhComp && typeof s.hhComp.adults === 'number')
          ? s.hhComp : this._hhFrom(s.household);
        const META = [
          ['adults',   'Adults',   'Teens eat like adults \\u2014 count them below'],
          ['teens',    'Teens',    'Counted as adult portions'],
          ['kids',     'Children', 'Smaller portions'],
          ['toddlers', 'Toddlers', 'Rarely changes a grocery quantity'],
        ];
        return META.map(([k, label, note]) => ({
          label: label, note: note,
          count: String(Number(c[k]) || 0),
          dim: (Number(c[k]) || 0) === 0 ? '#C4BFB8' : '#0A2B20',
          minus: () => this.bumpHh(k, -1),
          plus: () => this.bumpHh(k, 1),
        }));
      })(),
      hhSummary: this._hhLabel((s.hhComp && typeof s.hhComp.adults === 'number')
        ? s.hhComp : this._hhFrom(s.household)),
      isChat: screen === 'chat',"""))

E.append(("screen==='stock'||screen==='chat'),",
          "screen==='stock'||screen==='chat'||screen==='people'),"))

# 5. La ligne People mene enfin quelque part, et dit la composition reelle.
E.append(("label:'People',value: HOUSEHOLD_LABELS[s.household] || 'Not set',tap:()=>{}}",
          "label:'People',value: this._hhLabel((s.hhComp && typeof s.hhComp.adults==='number') ? s.hhComp : this._hhFrom(s.household)),tap:this.goPeople}"))

# 6. L'ecran.
SCREEN = '''<sc-if value="{{ isPeople }}" hint-placeholder-val="{{ false }}">
        <div style="padding:var(--kerma-top) 18px var(--kerma-bottom)">
          <div style="display:flex;align-items:center;gap:11px;margin-bottom:6px">
            <button onclick="{{ goProfile }}" style="width:34px;height:34px;border-radius:11px;background:#E6E3DB;display:flex;align-items:center;justify-content:center;flex:none">
              <svg width="9" height="15" viewBox="0 0 8 14"><path d="M7 1 2 7l5 6" stroke="#0A2B20" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"></path></svg>
            </button>
            <div style="font-size:26px;font-weight:700;color:#0A2B20;letter-spacing:-.8px">Who eats here</div>
          </div>
          <div style="font-size:13.5px;font-weight:500;color:#6E7D76;line-height:1.5;margin:0 2px 18px">Astride sizes every quantity from this. A teenager eats like an adult &#8212; counting them separately is what stops her from buying for four when six of you sit down.</div>

          <div style="background:#fff;border-radius:22px;overflow:hidden;border:1px solid rgba(10,43,32,.08)">
            <sc-for list="{{ hhRows }}" as="r" hint-placeholder-count="4">
              <div style="display:flex;align-items:center;gap:12px;padding:15px 16px;border-top:1px solid rgba(10,43,32,.06)">
                <div style="flex:1;min-width:0">
                  <div style="font-size:16px;font-weight:600;color:#0A2B20;letter-spacing:-.3px">{{ r.label }}</div>
                  <div style="font-size:12px;font-weight:500;color:#8A9A92;margin-top:2px">{{ r.note }}</div>
                </div>
                <div style="display:flex;align-items:center;gap:10px;flex:none">
                  <button onclick="{{ r.minus }}" style="width:34px;height:34px;border-radius:11px;background:#F1EFE9;font-size:19px;font-weight:700;color:#4A463F;display:flex;align-items:center;justify-content:center">&#8722;</button>
                  <span style="min-width:22px;text-align:center;font-size:18px;font-weight:700;color:{{ r.dim }};font-variant-numeric:tabular-nums">{{ r.count }}</span>
                  <button onclick="{{ r.plus }}" style="width:34px;height:34px;border-radius:11px;background:#DCEFE5;font-size:19px;font-weight:700;color:#0B7A53;display:flex;align-items:center;justify-content:center">+</button>
                </div>
              </div>
            </sc-for>
          </div>

          <div style="font-size:13px;font-weight:600;color:#6E7D76;margin:14px 4px 0">{{ hhSummary }}</div>
          <button onclick="{{ savePeople }}" style="width:100%;margin-top:18px;background:#0B7A53;border-radius:14px;padding:15px;font-size:15.5px;font-weight:700;color:#fff">Save</button>
        </div>
        </sc-if>

        '''
E.append(('<sc-if value="{{ isProfile }}"', SCREEN + '<sc-if value="{{ isProfile }}"'))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK")
for s in ("hhComp", "goPeople", "bumpHh", "hhRows", "isPeople", "_hhLabel"):
    print("   %-12s %d" % (s, tpl.count(s)))
print("   <div> %d/%d   <sc-if> %d/%d   <sc-for> %d/%d" % (
  mk.count("<div"), mk.count("</div>"), mk.count("<sc-if"), mk.count("</sc-if>"),
  mk.count("<sc-for"), mk.count("</sc-for>")))
