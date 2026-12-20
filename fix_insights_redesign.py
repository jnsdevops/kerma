import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "kerma-insights" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

START = '<sc-if value="{{ isSavings }}" hint-placeholder-val="{{ false }}">'
ENDM  = '<sc-if value="{{ isProfile }}"'
for lab, s in (("debut", START), ("fin", ENDM)):
    if tpl.count(s) != 1:
        print("ERREUR: %s trouve %d fois - RIEN MODIFIE" % (lab, tpl.count(s))); sys.exit(1)
i0 = tpl.index(START)
i1 = tpl.index(ENDM, i0)
old = tpl[i0:i1]
cut = old.rindex('</sc-if>') + len('</sc-if>')
keep = old[cut:]

NEW = '''<sc-if value="{{ isSavings }}" hint-placeholder-val="{{ false }}">
        <div class="kerma-insights" style="padding:var(--kerma-top) 18px var(--kerma-bottom);background:#0A2B20;min-height:100%">
          <div style="font-size:30px;font-weight:700;color:#FFFFFF;letter-spacing:-.9px;margin-bottom:18px">Insights</div>

          <sc-if value="{{ isFirstTime }}" hint-placeholder-val="{{ true }}">
            <div style="background:#11402F;border:1px solid rgba(141,230,176,.16);border-radius:26px;padding:32px 22px;text-align:center">
              <div style="width:62px;height:62px;border-radius:19px;background:rgba(141,230,176,.14);display:flex;align-items:center;justify-content:center;margin:0 auto"><svg width="28" height="28" viewBox="0 0 28 28" fill="none"><path d="M4 22V13M11 22V7M18 22v-5M24 22V4" stroke="#8DE6B0" stroke-width="2.4" stroke-linecap="round"></path></svg></div>
              <div style="font-size:21px;font-weight:700;color:#fff;letter-spacing:-.5px;margin-top:18px">No trips yet</div>
              <div style="font-size:14.5px;font-weight:500;color:#9FBCAE;letter-spacing:-.2px;line-height:1.5;margin-top:8px">Complete your first optimized trip and I&#8217;ll start tracking what&#8217;s real &#8212; measured against your own habits, never a number I can&#8217;t prove.</div>
              <div style="display:flex;gap:9px;background:rgba(240,206,132,.1);border:1px solid rgba(240,206,132,.24);border-radius:16px;padding:14px 15px;margin-top:20px;text-align:left">
                <span style="flex:none;margin-top:1px"><svg width="15" height="15" viewBox="0 0 24 24"><path d="M12 2.6 13.9 9 20.4 11 13.9 13 12 19.4 10.1 13 3.6 11 10.1 9 12 2.6Z" fill="#F0CE84"></path></svg></span>
                <span style="font-size:13px;font-weight:500;color:#E3C58A;letter-spacing:-.1px;line-height:1.45">Today I can already show you a real, verifiable number: how much <b style="font-weight:700;color:#F0CE84">less</b> this trip costs than the priciest store nearby &#8212; fuel and time included.</span>
              </div>
            </div>
          </sc-if>

          <sc-if value="{{ hasTrips }}" hint-placeholder-val="{{ false }}">
          <div style="position:relative;background:linear-gradient(158deg,#166B4A 0%,#0C3B2A 100%);border:1px solid rgba(141,230,176,.18);border-radius:26px;padding:24px 22px;color:#fff;overflow:hidden">
            <div style="position:absolute;right:-60px;top:-70px;width:200px;height:200px;border-radius:50%;background:radial-gradient(circle,rgba(141,230,176,.18),transparent 70%);pointer-events:none"></div>
            <div style="position:relative">
              <div style="font-size:12.5px;font-weight:600;color:#9FD9BB;letter-spacing:.4px;text-transform:uppercase">{{ savedDashTitle }}</div>
              <div style="font-size:52px;font-weight:700;letter-spacing:-2px;color:#FFFFFF;line-height:1.04;margin-top:6px">{{ savedTotalBig }}</div>
              <div style="font-size:14.5px;font-weight:500;color:#9FBCAE;margin-top:6px;letter-spacing:-.2px">{{ savedDashSub }}</div>
              <div style="display:inline-flex;align-items:center;gap:6px;background:rgba(255,255,255,.12);border-radius:9px;padding:6px 11px;margin-top:13px"><span style="font-size:12px;font-weight:600;color:#DCEFE5;letter-spacing:-.1px">{{ verifiedNote }}</span></div>
              <sc-if value="{{ showProjection }}" hint-placeholder-val="{{ false }}">
                <div style="display:inline-flex;align-items:center;gap:6px;background:rgba(240,206,132,.14);border:1px solid rgba(240,206,132,.3);border-radius:10px;padding:7px 11px;margin-top:13px"><span style="font-size:12.5px;font-weight:600;color:#F0CE84;letter-spacing:-.1px">{{ projectionLabel }}</span></div>
              </sc-if>
              <sc-if value="{{ showChart }}" hint-placeholder-val="{{ false }}">
                <div style="display:flex;align-items:flex-end;gap:11px;height:120px;margin-top:20px">
                  <sc-for list="{{ bars }}" as="b" hint-placeholder-count="3">
                    <div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:7px;height:100%;justify-content:flex-end">
                      <div style="font-size:11.5px;font-weight:700;color:#DCEFE5">{{ b.label }}</div>
                      <div style="width:100%;height:{{ b.h }};background:#8DE6B0;border-radius:7px;transition:height .5s ease"></div>
                      <div style="font-size:11px;font-weight:600;color:#7FA394">{{ b.month }}</div>
                    </div>
                  </sc-for>
                </div>
                <div style="font-size:12px;font-weight:500;color:#7FA394;margin-top:12px;letter-spacing:-.1px">Measured against the priciest store nearby.</div>
              </sc-if>
            </div>
          </div>

          <sc-if value="{{ hasPriceTracker }}" hint-placeholder-val="{{ false }}">
          <div style="display:flex;align-items:baseline;justify-content:space-between;margin:26px 4px 11px">
            <span style="font-size:15px;font-weight:700;color:#fff;letter-spacing:-.3px">Price tracker &#183; OC</span>
            <span style="font-size:12.5px;font-weight:600;color:#7FA394">Weekly</span>
          </div>
          <div style="background:#F4F2EC;border-radius:22px;overflow:hidden">
            <sc-for list="{{ priceTracker }}" as="p" hint-placeholder-count="5">
              <div style="display:flex;align-items:center;gap:13px;padding:13px 16px;border-top:1px solid rgba(10,43,32,.06)">
                <span style="width:36px;height:36px;border-radius:11px;background:#E6E3DB;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:700;color:#6E7D76;flex:none">{{ p.glyph }}</span>
                <div style="flex:1;min-width:0">
                  <div style="font-size:14.5px;font-weight:600;color:#0A2B20;letter-spacing:-.2px">{{ p.name }}</div>
                  <div style="display:flex;align-items:flex-end;gap:2px;height:16px;margin-top:4px">
                    <sc-for list="{{ p.spark }}" as="bar" hint-placeholder-count="4">
                      <span style="width:5px;height:{{ bar.h }};background:{{ bar.c }};border-radius:1px"></span>
                    </sc-for>
                  </div>
                </div>
                <div style="text-align:right;flex:none">
                  <div style="font-size:15px;font-weight:700;color:#0A2B20;letter-spacing:-.2px;font-variant-numeric:tabular-nums">{{ p.price }}</div>
                  <div style="font-size:12px;font-weight:600;color:{{ p.chgColor }};font-variant-numeric:tabular-nums;margin-top:1px">{{ p.chg }}</div>
                </div>
              </div>
            </sc-for>
          </div>
          </sc-if>

          <div style="font-size:15px;font-weight:700;color:#fff;letter-spacing:-.3px;margin:26px 4px 11px">Trip history</div>
          <div style="background:#F4F2EC;border-radius:22px;overflow:hidden">
            <sc-for list="{{ trips }}" as="t" hint-placeholder-count="2">
              <div style="display:flex;align-items:center;gap:13px;padding:14px 16px;border-top:1px solid rgba(10,43,32,.06)">
                <div style="width:38px;height:38px;border-radius:12px;background:#DCEFE5;display:flex;align-items:center;justify-content:center;flex:none"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M3 8.5 6.5 12 13 4.5" stroke="#0B7A53" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none"></path></svg></div>
                <div style="flex:1"><div style="font-size:15.5px;font-weight:600;color:#0A2B20;letter-spacing:-.3px">{{ t.store }}</div><div style="display:flex;align-items:center;gap:7px;margin-top:2px"><span style="font-size:12.5px;font-weight:500;color:#8A9A92">{{ t.date }} &#183; {{ t.items }}</span><span style="font-size:10px;font-weight:700;letter-spacing:.2px;color:{{ t.tagColor }};background:{{ t.tagBg }};padding:1px 6px;border-radius:5px">{{ t.tagLabel }}</span></div></div>
                <div style="font-size:16px;font-weight:700;color:#0B7A53;letter-spacing:-.3px">{{ t.saved }}</div>
              </div>
            </sc-for>
          </div>
          </sc-if>
        </div>
        </sc-if>'''

tpl = tpl[:i0] + NEW + keep + tpl[i1:]

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit  (ancien %d octets -> nouveau %d)" % (cut, len(NEW)))
for s in ("kerma-insights", ">Insights<", "Trip history"):
    print("   %-16s %d" % (s, tpl.count(s)))
print("   <div>    %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if>  %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
print("   <sc-for> %d / %d" % (mk.count("<sc-for"), mk.count("</sc-for>")))
