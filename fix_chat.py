import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "acceptChatProposed" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

E = []

# 1. Le fil. askAstride ne gardait que le dernier echange : c'etait un
#    questionnaire. Un fil se garde, se relit et survit a l'onglet.
E.append((
"  askAstride = async (text) => {",
"""  _CHAT_KEY = 'kerma_chat';
  _loadChat(){
    try {
      const raw = localStorage.getItem(this._CHAT_KEY);
      if (!raw) return [];
      const d = JSON.parse(raw);
      if (!d || d.u !== this._tripOwner() || !Array.isArray(d.msgs)) return [];
      return d.msgs;
    } catch (e) { return []; }
  }
  _saveChat(){
    try {
      localStorage.setItem(this._CHAT_KEY, JSON.stringify({
        v: 1, u: this._tripOwner(), msgs: (this.state.chat || []).slice(-60) }));
    } catch (e) { /* navigation privee, quota plein */ }
  }
  goChat = () => {
    const st = { screen: 'chat', flow: null };
    if (!this.state.chat) st.chat = this._loadChat();
    this.setState(st); this.toTop();
  };
  setChatInput = (e) => this.setState({ chatInput: e.target.value });
  chatKey = (e) => { if (e.key === 'Enter') this.sendChat(); };
  _pushChat = (msg, cb) => this.setState(
    s => ({ chat: [...(s.chat || []), msg].slice(-60) }),
    () => { this._saveChat(); this.toBottom(); if (cb) cb(); });
  toBottom(){
    try {
      const el = document.querySelector('.kerma-scroll') || document.scrollingElement;
      if (el) el.scrollTop = el.scrollHeight;
    } catch (e) { /* pas de DOM accessible */ }
  }
  sendChat = () => {
    const v = String(this.state.chatInput || '').trim();
    if (!v || this.state.chatBusy) return;
    this.setState({ chatInput: '' });
    this._pushChat({ role: 'you', text: v }, () => this.askChat(v));
  };
  // Meme route que la feuille de saisie, meme regle : Astride propose,
  // elle n'applique rien. La difference est que la reponse reste au fil.
  askChat = async (text) => {
    this.setState({ chatBusy: true });
    let d = null;
    try {
      const token = await this.getToken();
      if (token) {
        const r = await this._fetchT(this._RAILWAY + '/v1/ask', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
          body: JSON.stringify({ text: text, screen: 'chat',
            items: (this.state.items || []).map(i => i && i.name).filter(Boolean) })
        });
        if (r.ok) d = await r.json();
      }
    } catch (e) { d = null; }
    this.setState({ chatBusy: false });
    if (!d) {
      this._pushChat({ role: 'astride',
        text: "I couldn't reach my server, so I added it to your list word for word. Nothing is lost." });
      this._addVerbatim(text);
      return;
    }
    const rows = (d.intent === 'add_items') ? (d.proposed_items || []) : [];
    const said = d.reply || d.question || '';
    this._pushChat({ role: 'astride', text: said,
                     proposed: rows.length ? rows : null,
                     kind: d.intent || '' });
  };
  acceptChatProposed = (ix) => {
    const m = (this.state.chat || [])[ix];
    if (!m || !m.proposed || !m.proposed.length) return;
    this.setState(s => {
      let next = s.items;
      m.proposed.forEach(r => {
        next = this._mergeItems([...next, this.build(r.name, r.qty || 1, true)]);
      });
      const chat = (s.chat || []).map((x, j) =>
        (j === ix) ? { ...x, proposed: null, added: m.proposed.length } : x);
      return { items: next, chat };
    }, () => { this.checkAvailability(); this._queueSave(); this._saveChat(); });
  };
  askAstride = async (text) => {"""))

# 2. Les valeurs du fil, calculees sur place depuis s - jamais le retour
#    d'une methode d'instance : le harnais de rendu rendrait undefined.
E.append((
"      showOptimizeCta: false,",
"""      isChat: screen === 'chat',
      goChat: this.goChat,
      chatInput: s.chatInput || '',
      setChatInput: this.setChatInput,
      chatKey: this.chatKey,
      sendChat: this.sendChat,
      chatBusy: !!s.chatBusy,
      chatEmpty: !((s.chat || []).length),
      chatRows: (s.chat || []).map((m, ix) => ({
        isYou: m.role === 'you',
        isBot: m.role !== 'you',
        text: m.text || '',
        hasProposed: !!(m.proposed && m.proposed.length),
        proposedLabel: 'Add ' + ((m.proposed || []).length) +
                       (((m.proposed || []).length === 1) ? ' item' : ' items'),
        proposedList: (m.proposed || []).map(r => ({ name: r.name || '' })),
        wasAdded: !!m.added,
        addedLabel: m.added ? (m.added + ((m.added === 1) ? ' item added' : ' items added')) : '',
        accept: () => this.acceptChatProposed(ix),
      })),
      showOptimizeCta: false,"""))

# 3. Le fil garde la barre du bas : on y revient d'un geste.
E.append((
"      showTabBar: !flow && (screen==='home'||screen==='savings'||screen==='profile'||screen==='stock'),",
"      showTabBar: !flow && (screen==='home'||screen==='savings'||screen==='profile'||screen==='stock'||screen==='chat'),"))

# 4-5. Les deux portes vers Astride menent au fil, plus a la feuille.
E.append((
'<button class="kerma-fab" onclick="{{ openType }}"',
'<button class="kerma-fab" onclick="{{ goChat }}"'))

E.append((
'<button onclick="{{ openType }}" style="flex:1;background:transparent;border:1px solid rgba(255,255,255,.28)',
'<button onclick="{{ goChat }}" style="flex:1;background:transparent;border:1px solid rgba(255,255,255,.28)'))

# 6. L'ecran.
CHAT = '''<sc-if value="{{ isChat }}" hint-placeholder-val="{{ false }}">
        <div class="kerma-chat" style="padding:var(--kerma-top) 18px var(--kerma-bottom);background:#0A2B20;min-height:100%;display:flex;flex-direction:column">

          <div style="display:flex;align-items:center;gap:11px;margin-bottom:18px">
            <button onclick="{{ goHome }}" style="width:34px;height:34px;border-radius:11px;background:rgba(255,255,255,.08);display:flex;align-items:center;justify-content:center;flex:none">
              <svg width="9" height="15" viewBox="0 0 8 14"><path d="M7 1 2 7l5 6" stroke="#DCEFE5" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"></path></svg>
            </button>
            <div style="width:34px;height:34px;border-radius:11px;background:rgba(141,230,176,.14);border:1px solid rgba(141,230,176,.3);display:flex;align-items:center;justify-content:center;flex:none">
              <svg width="17" height="17" viewBox="0 0 24 24"><path d="M12 2.6 13.9 9 20.4 11 13.9 13 12 19.4 10.1 13 3.6 11 10.1 9 12 2.6Z" fill="#8DE6B0"></path></svg>
            </div>
            <div style="flex:1;min-width:0">
              <div style="font-size:16.5px;font-weight:700;color:#fff;letter-spacing:-.3px">Astride</div>
              <div style="font-size:11.5px;font-weight:500;color:#7FA394">She proposes. You decide.</div>
            </div>
          </div>

          <sc-if value="{{ chatEmpty }}" hint-placeholder-val="{{ true }}">
          <div style="background:#11402F;border:1px solid rgba(141,230,176,.16);border-radius:22px;padding:22px 20px;margin-bottom:14px">
            <div style="font-size:16px;font-weight:700;color:#fff;letter-spacing:-.3px;margin-bottom:7px">Tell me what you need</div>
            <div style="font-size:13.5px;font-weight:500;color:#9FBCAE;line-height:1.5">Write a whole week at once, paste a list, or ask me something about your pantry. I never add anything without showing you first.</div>
          </div>
          </sc-if>

          <div style="flex:1;display:flex;flex-direction:column;gap:11px">
            <sc-for list="{{ chatRows }}" as="m" hint-placeholder-count="3">
              <div style="display:flex;flex-direction:column;gap:7px">
                <sc-if value="{{ m.isYou }}" hint-placeholder-val="{{ false }}">
                  <div style="align-self:flex-end;max-width:82%;background:#1C6B4C;border-radius:19px 19px 5px 19px;padding:11px 15px;font-size:14.5px;font-weight:500;color:#fff;letter-spacing:-.2px;line-height:1.45">{{ m.text }}</div>
                </sc-if>
                <sc-if value="{{ m.isBot }}" hint-placeholder-val="{{ true }}">
                  <div style="align-self:flex-start;max-width:88%;background:#F4F2EC;border-radius:19px 19px 19px 5px;padding:12px 15px">
                    <div style="font-size:14.5px;font-weight:500;color:#0A2B20;letter-spacing:-.2px;line-height:1.45">{{ m.text }}</div>
                    <sc-if value="{{ m.hasProposed }}" hint-placeholder-val="{{ false }}">
                      <div style="margin-top:10px;padding-top:10px;border-top:1px solid rgba(10,43,32,.1)">
                        <sc-for list="{{ m.proposedList }}" as="pi" hint-placeholder-count="3">
                          <div style="font-size:13.5px;font-weight:600;color:#0A2B20;padding:3px 0">{{ pi.name }}</div>
                        </sc-for>
                        <div style="font-size:11.5px;font-weight:500;color:#8A9A92;margin-top:6px">Nothing is on your list yet.</div>
                        <button onclick="{{ m.accept }}" style="width:100%;margin-top:9px;background:#0B7A53;border-radius:12px;padding:11px;font-size:13.5px;font-weight:700;color:#fff">{{ m.proposedLabel }}</button>
                      </div>
                    </sc-if>
                    <sc-if value="{{ m.wasAdded }}" hint-placeholder-val="{{ false }}">
                      <div style="margin-top:9px;font-size:12px;font-weight:700;color:#0B7A53">{{ m.addedLabel }}</div>
                    </sc-if>
                  </div>
                </sc-if>
              </div>
            </sc-for>
            <sc-if value="{{ chatBusy }}" hint-placeholder-val="{{ false }}">
              <div style="align-self:flex-start;background:#F4F2EC;border-radius:19px 19px 19px 5px;padding:12px 16px;font-size:14px;font-weight:500;color:#8A9A92">Thinking&#8230;</div>
            </sc-if>
          </div>

          <div style="position:sticky;bottom:10px;margin-top:16px;display:flex;align-items:center;gap:8px;background:#11402F;border:1px solid rgba(255,255,255,.14);border-radius:18px;padding:7px 7px 7px 16px">
            <input value="{{ chatInput }}" oninput="{{ setChatInput }}" onkeydown="{{ chatKey }}" placeholder="Ask anything\u2026" style="flex:1;min-width:0;background:transparent;border:none;outline:none;font-size:14.5px;color:#fff;letter-spacing:-.2px;padding:8px 0" />
            <button onclick="{{ openScan }}" style="width:38px;height:38px;border-radius:12px;background:rgba(255,255,255,.08);display:flex;align-items:center;justify-content:center;flex:none">
              <svg width="17" height="17" viewBox="0 0 20 20" fill="none" stroke="#9FBCAE" stroke-width="1.6"><rect x="2" y="5" width="16" height="12" rx="2.5"></rect><circle cx="10" cy="11" r="3.2"></circle><path d="M7 5l1.3-2h3.4L13 5" stroke-linejoin="round"></path></svg>
            </button>
            <button onclick="{{ sendChat }}" style="width:38px;height:38px;border-radius:12px;background:#8DE6B0;display:flex;align-items:center;justify-content:center;flex:none">
              <svg width="17" height="17" viewBox="0 0 20 20"><path d="M3 10h13M11 5l5 5-5 5" stroke="#07301F" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"></path></svg>
            </button>
          </div>

        </div>
        </sc-if>

        '''
E.append(('<sc-if value="{{ isProfile }}"', CHAT + '<sc-if value="{{ isProfile }}"'))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit")
for s in ("kerma-chat", "acceptChatProposed", "askChat", "goChat", "chatRows", "_saveChat"):
    print("   %-22s %d" % (s, tpl.count(s)))
print("   <div>    %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if>  %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
print("   <sc-for> %d / %d" % (mk.count("<sc-for"), mk.count("</sc-for>")))
