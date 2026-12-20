import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "kerma-pantry" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

START = '<sc-if value="{{ isStock }}" hint-placeholder-val="{{ false }}">'
ENDM  = '</sc-if>\n        </div>\n\n          <!-- /scroll -->'
if tpl.count(START) != 1:
    print("ERREUR: debut trouve %d fois - RIEN MODIFIE" % tpl.count(START)); sys.exit(1)
if tpl.count(ENDM) != 1:
    print("ERREUR: fin trouvee %d fois - RIEN MODIFIE" % tpl.count(ENDM)); sys.exit(1)
i0 = tpl.index(START)
i1 = tpl.index(ENDM, i0) + len('</sc-if>')
old = tpl[i0:i1]

ROW_IMG = ('<sc-if value="{{ s.%s }}" hint-placeholder-val="{{ false }}"><img src="{{ s.%s }}" '
           'style="width:52px;height:52px;border-radius:15px;object-fit:contain;background:#F1EFE9;flex:none" /></sc-if>'
           '<sc-if value="{{ s.%s }}" hint-placeholder-val="{{ true }}"><span '
           'style="width:52px;height:52px;border-radius:15px;background:{{ s.tint }};display:flex;align-items:center;'
           'justify-content:center;font-size:24px;flex:none">{{ s.emoji }}</span></sc-if>')

NEW = '''<sc-if value="{{ isStock }}" hint-placeholder-val="{{ false }}">
        <div class="kerma-pantry" style="padding:var(--kerma-top) 18px var(--kerma-bottom)">
          <div style="font-size:30px;font-weight:700;color:#0A2B20;letter-spacing:-.9px;margin-bottom:15px">My Pantry</div>

          <div style="display:flex;gap:11px;background:linear-gradient(158deg,#14503A,#0C3728);border-radius:22px;padding:17px 18px;color:#fff">
            <span style="flex:none;margin-top:1px"><svg width="17" height="17" viewBox="0 0 24 24"><path d="M12 2.6 13.9 9 20.4 11 13.9 13 12 19.4 10.1 13 3.6 11 10.1 9 12 2.6Z" fill="#8DE6B0"></path></svg></span>
            <span style="font-size:15px;font-weight:500;letter-spacing:-.2px;line-height:1.45">{{ stockMsg }}</span>
          </div>

          <sc-if value="{{ hasStockData }}" hint-placeholder-val="{{ false }}">
          <div style="display:flex;gap:8px;margin-top:18px">
            <button onclick="{{ setStockTabOk }}" style="padding:9px 18px;border-radius:999px;font-size:13.5px;font-weight:600;background:{{ stockTabOkBg }};color:{{ stockTabOkFg }};border:1px solid rgba(10,43,32,.1)">In stock</button>
            <button onclick="{{ setStockTabLow }}" style="padding:9px 18px;border-radius:999px;font-size:13.5px;font-weight:600;background:{{ stockTabLowBg }};color:{{ stockTabLowFg }};border:1px solid rgba(10,43,32,.1)">Running low</button>
          </div>
          </sc-if>

          <sc-if value="{{ stockTabOk }}" hint-placeholder-val="{{ false }}">
            <sc-if value="{{ hasCategories }}" hint-placeholder-val="{{ false }}">
            <div style="font-size:12px;font-weight:700;color:#8A9A92;letter-spacing:.5px;text-transform:uppercase;margin:24px 4px 12px">Categories</div>
            <div style="display:flex;gap:11px;overflow-x:auto;padding-bottom:4px">
              <sc-for list="{{ stockCategories }}" as="c" hint-placeholder-count="3">
                <div style="flex:none;width:112px;background:#fff;border-radius:20px;padding:13px;border:1px solid rgba(10,43,32,.07)">
                  <div style="height:68px;border-radius:14px;background:{{ c.tint }};display:flex;align-items:center;justify-content:center;font-size:30px;margin-bottom:10px">{{ c.emoji }}</div>
                  <div style="font-size:13.5px;font-weight:600;color:#0A2B20;letter-spacing:-.2px">{{ c.name }}</div>
                  <div style="font-size:11.5px;font-weight:500;color:#8A9A92;margin-top:1px">{{ c.countLabel }}</div>
                </div>
              </sc-for>
            </div>
            </sc-if>
            <div style="font-size:12px;font-weight:700;color:#8A9A92;letter-spacing:.5px;text-transform:uppercase;margin:24px 4px 12px">Well stocked</div>
            <div style="background:#fff;border-radius:22px;overflow:hidden;border:1px solid rgba(10,43,32,.07)">
              <sc-for list="{{ stockOk }}" as="s" hint-placeholder-count="4">
                <div style="display:flex;align-items:center;gap:13px;padding:14px 15px;border-top:1px solid rgba(10,43,32,.06)">
                  ''' + ROW_IMG % ("okHasImage", "okImage", "okNoImage") + '''
                  <div style="flex:1;min-width:0">
                    <div style="font-size:16px;font-weight:600;color:#0A2B20;letter-spacing:-.3px">{{ s.name }}</div>
                    <div style="font-size:12.5px;font-weight:500;color:#8A9A92;margin-top:2px">{{ s.days }} left</div>
                    <div style="height:6px;background:#EDEAE3;border-radius:4px;overflow:hidden;margin-top:7px;max-width:150px"><div style="height:100%;width:{{ s.levelW }};background:#4FAE7E;border-radius:4px"></div></div>
                  </div>
                  <button onclick="{{ s.remove }}" style="width:30px;height:30px;border-radius:10px;background:transparent;color:#C4BFB8;font-size:19px;line-height:1;flex:none;display:flex;align-items:center;justify-content:center">&#215;</button>
                </div>
              </sc-for>
            </div>
          </sc-if>

          <sc-if value="{{ stockTabLow }}" hint-placeholder-val="{{ true }}">
            <sc-if value="{{ hasStockData }}" hint-placeholder-val="{{ false }}">
            <div style="font-size:12px;font-weight:700;color:#8A9A92;letter-spacing:.5px;text-transform:uppercase;margin:24px 4px 12px">Running low</div>
            </sc-if>
            <sc-if value="{{ noStockData }}" hint-placeholder-val="{{ true }}">
            <div style="background:#fff;border-radius:22px;padding:26px 20px;text-align:center;margin-top:24px;border:1px solid rgba(10,43,32,.07)">
              <div style="font-size:15px;font-weight:700;color:#0A2B20;margin-bottom:6px">No purchase history yet</div>
              <div style="font-size:13px;color:#8A9A92;line-height:1.5">Complete a shopping trip and Astride will start tracking what you buy.</div>
            </div>
            </sc-if>
            <div style="display:flex;flex-direction:column;gap:10px">
              <sc-for list="{{ stockLow }}" as="s" hint-placeholder-count="4">
                <div style="display:flex;align-items:center;gap:13px;background:#fff;border-radius:20px;padding:14px 15px;border:1px solid rgba(10,43,32,.07)">
                  ''' + ROW_IMG % ("hasImage", "image", "noImage") + '''
                  <div style="flex:1;min-width:0">
                    <div style="font-size:16px;font-weight:600;color:#0A2B20;letter-spacing:-.3px">{{ s.name }}</div>
                    <div style="font-size:12.5px;font-weight:600;color:{{ s.daysColor }};margin-top:1px">Runs out {{ s.days }}</div>
                    <sc-if value="{{ s.showProv }}" hint-placeholder-val="{{ false }}"><div style="font-size:11px;font-weight:500;color:#A6A19A;margin-top:1px">{{ s.provenance }}</div></sc-if>
                  </div>
                  <button onclick="{{ s.add }}" style="background:{{ s.btnBg }};border-radius:12px;padding:10px 15px;font-size:13.5px;font-weight:700;color:{{ s.btnFg }};flex:none">{{ s.btnLabel }}</button>
                  <button onclick="{{ s.remove }}" style="width:30px;height:30px;border-radius:10px;background:transparent;color:#C4BFB8;font-size:19px;line-height:1;flex:none;display:flex;align-items:center;justify-content:center">&#215;</button>
                </div>
              </sc-for>
            </div>
          </sc-if>
        </div>
        </sc-if>'''

tpl = tpl[:i0] + NEW + tpl[i1:]

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit  (ancien %d octets -> nouveau %d)" % (len(old), len(NEW)))
for s in ("kerma-pantry", "My Pantry", "In stock<", "Running low"):
    print("   %-16s %d" % (s, tpl.count(s)))
print("   <div>    %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if>  %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
print("   <sc-for> %d / %d" % (mk.count("<sc-for"), mk.count("</sc-for>")))
