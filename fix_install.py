import json, sys
P = "index.html"
src = open(P, encoding="utf-8").read()
i = src.find('"<!DOCTYPE'); tpl, end = json.JSONDecoder().raw_decode(src[i:])
head, tail = src[:i], src[i+end:]
if "_initInstall" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

E = []

E.append(("  componentDidMount(){",
"""  // Pour janvier : un voisin a qui on envoie un lien ne devinera pas
  // « Partager puis Sur l'ecran d'accueil ». L'invitation disparait des que
  // l'application tourne installee, et ne revient pas si on la ferme.
  _initInstall(){
    try {
      const mm = window.matchMedia && window.matchMedia('(display-mode: standalone)');
      if ((mm && mm.matches) || window.navigator.standalone === true) return;
      if (sessionStorage.getItem('kerma_inst_off') === '1') return;
      const ua = String(navigator.userAgent || '');
      if (/iPhone|iPad|iPod/.test(ua) && /Safari/.test(ua) && !/CriOS|FxiOS/.test(ua)) {
        this.setState({ instState: 'ios' });
      }
      window.addEventListener('beforeinstallprompt', (e) => {
        try { e.preventDefault(); } catch (x) {}
        this._dp = e;
        this.setState({ instState: 'can' });
      });
    } catch (e) { /* pas d'invitation, pas de panne */ }
  }
  doInstall = async () => {
    const p = this._dp;
    if (!p) return;
    this._dp = null;
    this.setState({ instState: '' });
    try { p.prompt(); await p.userChoice; } catch (e) {}
  };
  dismissInstall = () => {
    try { sessionStorage.setItem('kerma_inst_off', '1'); } catch (e) {}
    this.setState({ instState: '' });
  };
  componentDidMount(){
    this._initInstall();"""))

E.append(("      isChat: screen === 'chat',",
"""      showInstall: s.instState === 'can',
      showIosInstall: s.instState === 'ios',
      doInstall: this.doInstall,
      dismissInstall: this.dismissInstall,
      isChat: screen === 'chat',"""))

E.append(("""          <sc-if value="{{ hasShareItems }}" hint-placeholder-val="{{ true }}">
          <button onclick="{{ openShare }}" style="width:100%;display:flex;align-items:center;gap:11px;background:rgba(255,255,255,.06);""",
"""          <sc-if value="{{ showInstall }}" hint-placeholder-val="{{ false }}">
          <div style="display:flex;align-items:center;gap:11px;background:rgba(141,230,176,.1);border:1px solid rgba(141,230,176,.28);border-radius:16px;padding:13px 14px;margin-top:14px">
            <div style="flex:1;min-width:0">
              <div style="font-size:14px;font-weight:700;color:#fff;letter-spacing:-.2px">Keep Kerma on your phone</div>
              <div style="font-size:12px;font-weight:500;color:#9FBCAE;margin-top:2px">Opens like an app, works on your list offline.</div>
            </div>
            <button onclick="{{ doInstall }}" style="background:#8DE6B0;border-radius:11px;padding:9px 14px;font-size:13px;font-weight:700;color:#07301F;flex:none">Install</button>
            <button onclick="{{ dismissInstall }}" style="background:none;color:#7FA394;font-size:18px;line-height:1;padding:0 2px;flex:none">&#215;</button>
          </div>
          </sc-if>
          <sc-if value="{{ showIosInstall }}" hint-placeholder-val="{{ false }}">
          <div style="display:flex;align-items:flex-start;gap:11px;background:rgba(141,230,176,.1);border:1px solid rgba(141,230,176,.28);border-radius:16px;padding:13px 14px;margin-top:14px">
            <span style="flex:none;margin-top:2px"><svg width="15" height="18" viewBox="0 0 15 18" fill="none" stroke="#8DE6B0" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M7.5 11V2M4.5 5 7.5 2l3 3"></path><path d="M3 8H2v8h11V8h-1"></path></svg></span>
            <div style="flex:1;min-width:0">
              <div style="font-size:14px;font-weight:700;color:#fff;letter-spacing:-.2px">Keep Kerma on your phone</div>
              <div style="font-size:12.5px;font-weight:500;color:#9FBCAE;margin-top:3px;line-height:1.45">Tap the Share button below, then <b style="color:#DCEFE5;font-weight:700">Add to Home Screen</b>.</div>
            </div>
            <button onclick="{{ dismissInstall }}" style="background:none;color:#7FA394;font-size:18px;line-height:1;padding:0 2px;flex:none">&#215;</button>
          </div>
          </sc-if>
          <sc-if value="{{ hasShareItems }}" hint-placeholder-val="{{ true }}">
          <button onclick="{{ openShare }}" style="width:100%;display:flex;align-items:center;gap:11px;background:rgba(255,255,255,.06);"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK")
for s in ("_initInstall", "doInstall", "showIosInstall"):
    print("   %-16s %d" % (s, tpl.count(s)))
print("   <div> %d/%d   <sc-if> %d/%d" % (mk.count("<div"), mk.count("</div>"),
                                          mk.count("<sc-if"), mk.count("</sc-if>")))
