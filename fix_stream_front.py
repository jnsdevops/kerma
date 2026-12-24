import json, sys
P = "index.html"
src = open(P, encoding="utf-8").read()
i = src.find('"<!DOCTYPE'); tpl, end = json.JSONDecoder().raw_decode(src[i:])
head, tail = src[:i], src[i+end:]
if "_askStream" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

E = []

E.append(("""  askChat = async (text) => {
    this.setState({ chatBusy: true });""",
"""  // Le texte en cours d'ecriture vit a part, dans streamText. Il n'entre
  // jamais dans le fil : un message a demi ecrit ne doit pas etre
  // enregistre, ni relu au rechargement s'il n'a jamais abouti.
  _askStream = async (payload) => {
    const ctrl = (typeof AbortController !== 'undefined') ? new AbortController() : null;
    const kill = ctrl ? setTimeout(() => { try { ctrl.abort(); } catch (e) {} }, 60000) : null;
    try {
      const token = await this.getToken();
      if (!token || typeof ReadableStream === 'undefined') return null;
      const r = await fetch(this._RAILWAY + '/v1/ask/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json',
                   'Authorization': 'Bearer ' + token },
        body: JSON.stringify(payload),
        signal: ctrl ? ctrl.signal : undefined,
      });
      if (!r.ok || !r.body || !r.body.getReader) return null;
      const reader = r.body.getReader();
      const dec = new TextDecoder();
      let buf = '', acc = '', fin = null;
      for (;;) {
        const step = await reader.read();
        if (step.done) break;
        buf += dec.decode(step.value, { stream: true });
        let cut;
        while ((cut = buf.indexOf('\\n\\n')) !== -1) {
          const raw = buf.slice(0, cut).trim();
          buf = buf.slice(cut + 2);
          if (raw.indexOf('data:') !== 0) continue;
          let ev = null;
          try { ev = JSON.parse(raw.slice(5).trim()); } catch (e) { continue; }
          if (ev.t === 'text') {
            acc += ev.d || '';
            this.setState({ streamText: acc });
          } else if (ev.t === 'done') {
            fin = ev;
          }
        }
      }
      return fin;
    } catch (e) {
      return null;
    } finally {
      if (kill) clearTimeout(kill);
      this.setState({ streamText: '' });
    }
  };
  askChat = async (text) => {
    this.setState({ chatBusy: true, streamText: '' });"""))

E.append(("""    let d = null;
    for (let attempt = 0; attempt < 2 && !d; attempt++) {""",
"""    const payload = { text: text, screen: 'chat', history: history,
      items: (this.state.items || []).filter(i => i && i.name).map(i => ({
        name: i.name, qty: i.qty, unit: i.unit })),
      pantry: pantry,
      household: { members: this._hhComp() } };
    // Le flux d'abord. S'il n'aboutit pas — reseau capricieux, proxy qui
    // met en tampon, navigateur sans ReadableStream — on retombe sur
    // l'appel d'un bloc, qui donne exactement la meme reponse.
    let d = await this._askStream(payload);
    for (let attempt = 0; attempt < 2 && !d; attempt++) {"""))

E.append(("""      chatBusy: !!s.chatBusy,""",
"""      chatBusy: !!s.chatBusy,
      streamText: s.streamText || '',
      hasStream: !!(s.chatBusy && s.streamText),
      showThinking: !!(s.chatBusy && !s.streamText),"""))

E.append(("""            <sc-if value="{{ chatBusy }}" hint-placeholder-val="{{ false }}">
              <div style="align-self:flex-start;background:#F4F2EC;border-radius:19px 19px 19px 5px;padding:12px 16px;font-size:14px;font-weight:500;color:#8A9A92">Thinking&#8230;</div>
            </sc-if>""",
"""            <sc-if value="{{ hasStream }}" hint-placeholder-val="{{ false }}">
              <div style="align-self:flex-start;max-width:88%;background:#F4F2EC;border-radius:19px 19px 19px 5px;padding:12px 15px;font-size:14.5px;font-weight:500;color:#0A2B20;letter-spacing:-.2px;line-height:1.5;white-space:pre-wrap">{{ streamText }}</div>
            </sc-if>
            <sc-if value="{{ showThinking }}" hint-placeholder-val="{{ false }}">
              <div style="align-self:flex-start;background:#F4F2EC;border-radius:19px 19px 19px 5px;padding:12px 16px;font-size:14px;font-weight:500;color:#8A9A92">Thinking&#8230;</div>
            </sc-if>"""))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK")
for s in ("_askStream", "streamText", "hasStream", "showThinking"):
    print("   %-14s %d" % (s, tpl.count(s)))
print("   <div> %d/%d   <sc-if> %d/%d" % (mk.count("<div"), mk.count("</div>"),
                                          mk.count("<sc-if"), mk.count("</sc-if>")))
