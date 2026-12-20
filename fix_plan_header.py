import json, sys
P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]
if "kerma-plan-head" in tpl:
    print("ERREUR: deja applique"); sys.exit(1)

A = "          <!-- CONTEXT (calm one-liner) -->"
B = '''          <!-- L'argent d'abord, comme la planche 10 : le total etait
               enterre sous les substitutions, a deux ecrans de defilement. -->
          <div class="kerma-plan-head" style="background:#fff;border:1px solid rgba(10,43,32,.08);border-radius:22px;padding:19px 20px;margin-top:18px">
            <div style="font-size:44px;font-weight:700;color:#0A2B20;letter-spacing:-1.8px;line-height:1;font-variant-numeric:tabular-nums">{{ breakdownTotal }}</div>
            <div style="display:flex;gap:22px;margin-top:16px;padding-top:15px;border-top:1px solid rgba(10,43,32,.07)">
              <div style="flex:1;min-width:0">
                <div style="display:flex;align-items:center;gap:5px">
                  <svg width="13" height="13" viewBox="0 0 16 16" style="flex:none"><circle cx="8" cy="8" r="6.2" fill="none" stroke="#0B7A53" stroke-width="1.5"></circle><path d="M8 4.5V8l2.3 1.4" stroke="#0B7A53" stroke-width="1.5" stroke-linecap="round"></path></svg>
                  <span style="font-size:11.5px;font-weight:600;color:#8A9A92;letter-spacing:-.1px">Time</span>
                </div>
                <div style="font-size:15px;font-weight:700;color:#0A2B20;letter-spacing:-.3px;margin-top:3px">{{ totalTimeLabel }}</div>
              </div>
              <div style="flex:1;min-width:0">
                <div style="font-size:11.5px;font-weight:600;color:#8A9A92;letter-spacing:-.1px">{{ winnerSaveHeader }}</div>
                <div style="font-size:15px;font-weight:700;color:#0B7A53;letter-spacing:-.3px;margin-top:3px">{{ winnerSaveLabel }}</div>
              </div>
            </div>
            <div style="font-size:11.5px;font-weight:500;color:#8A9A92;margin-top:13px;line-height:1.4">{{ winnerSaveCaption }}</div>
          </div>

''' + A

if tpl.count(A) != 1:
    print("ERREUR: ancre trouvee %d fois" % tpl.count(A)); sys.exit(1)
tpl = tpl.replace(A, B, 1)
open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK")
print("   <div> %d/%d   <sc-if> %d/%d   <sc-for> %d/%d" % (
  mk.count("<div"), mk.count("</div>"), mk.count("<sc-if"), mk.count("</sc-if>"),
  mk.count("<sc-for"), mk.count("</sc-for>")))
