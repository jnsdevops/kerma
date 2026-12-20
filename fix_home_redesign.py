import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "kerma-home-dark" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

START = '<sc-if value="{{ isHome }}" hint-placeholder-val="{{ true }}">'
ENDM  = '<sc-if value="{{ isShop }}"'
if tpl.count(START) != 1:
    print("ERREUR: debut trouve %d fois - RIEN MODIFIE" % tpl.count(START)); sys.exit(1)
i0 = tpl.index(START)
i1 = tpl.index(ENDM, i0)
old = tpl[i0:i1]
if not old.rstrip().endswith("</sc-if>"):
    print("ERREUR: fin de bloc inattendue - RIEN MODIFIE"); sys.exit(1)
ws = old[len(old.rstrip()):]

NEW = '''<sc-if value="{{ isHome }}" hint-placeholder-val="{{ true }}">
        <div class="kerma-home-dark" style="padding:var(--kerma-top) 18px var(--kerma-bottom);background:#0A2B20;min-height:100%">

          <sc-if value="{{ hasNoPlanReason }}" hint-placeholder-val="{{ false }}">
          <div style="background:#FBF1D8;border-radius:14px;padding:14px 16px;margin-bottom:14px">
            <div style="font-size:14px;font-weight:700;color:#6B5A2E;margin-bottom:4px">No plan right now</div>
            <div style="font-size:12.5px;color:#6B5A2E;line-height:1.4;margin-bottom:10px">{{ noPlanReason }}</div>
            <button onclick="{{ dismissNoPlan }}" style="background:#6B5A2E;color:#fff;border-radius:10px;padding:8px 14px;font-size:12.5px;font-weight:700">Got it</button>
          </div>
          </sc-if>
          <sc-if value="{{ showRenderFailNotice }}" hint-placeholder-val="{{ false }}">
          <div style="background:#FBEAEA;border-radius:14px;padding:14px 16px;margin-bottom:14px">
            <div style="font-size:14px;font-weight:700;color:#8A2E24;margin-bottom:4px">Something went wrong showing your results</div>
            <div style="font-size:12.5px;color:#8A2E24;line-height:1.4;margin-bottom:10px">Your list and prices are safe &#8212; the results screen just failed to display. Please try &#8220;Review plan&#8221; again.</div>
            <button onclick="{{ dismissRenderFailNotice }}" style="background:#8A2E24;color:#fff;border-radius:10px;padding:8px 14px;font-size:12.5px;font-weight:700">Dismiss</button>
          </div>
          </sc-if>

          <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin-bottom:17px">
            <div style="flex:1;min-width:0">
              <div style="font-size:13.5px;font-weight:600;color:#7FA394;letter-spacing:-.1px">{{ today }}</div>
              <div style="font-size:27px;font-weight:700;color:#FFFFFF;letter-spacing:-.8px;line-height:1.08;margin-top:3px">{{ greetingLine }}</div>
            </div>
            <button onclick="{{ goProfile }}" style="width:42px;height:42px;border-radius:50%;background:#1C5A42;border:1px solid rgba(255,255,255,.18);display:flex;align-items:center;justify-content:center;font-size:16px;font-weight:700;color:#fff;letter-spacing:-.3px;flex:none">{{ userInitial }}</button>
          </div>

          <div style="position:relative;background:linear-gradient(158deg,#14503A 0%,#0E3B2B 100%);border:1px solid rgba(141,230,176,.16);border-radius:24px;padding:18px 18px 19px;overflow:hidden">
            <div style="position:absolute;right:-50px;top:-60px;width:170px;height:170px;border-radius:50%;background:radial-gradient(circle,rgba(141,230,176,.16),transparent 70%);pointer-events:none"></div>
            <div style="display:flex;align-items:center;gap:11px;position:relative">
              <div style="width:40px;height:40px;border-radius:13px;background:rgba(141,230,176,.14);border:1px solid rgba(141,230,176,.3);display:flex;align-items:center;justify-content:center;flex:none">
                <svg width="20" height="20" viewBox="0 0 24 24"><path d="M12 2.6 13.9 9 20.4 11 13.9 13 12 19.4 10.1 13 3.6 11 10.1 9 12 2.6Z" fill="#8DE6B0"></path></svg>
              </div>
              <div style="flex:1;min-width:0">
                <div style="font-size:16px;font-weight:700;color:#fff;letter-spacing:-.3px">Astride</div>
                <div style="font-size:12px;font-weight:500;color:#8FB3A4;letter-spacing:-.1px">Your household intelligence</div>
              </div>
              <div style="background:rgba(255,255,255,.12);border-radius:8px;padding:4px 8px;font-size:9.5px;font-weight:700;color:#BFE7D2;letter-spacing:.3px;white-space:nowrap;flex:none">0% COMMISSION</div>
            </div>
            <div style="font-size:15.5px;font-weight:500;letter-spacing:-.2px;line-height:1.45;margin-top:14px;color:rgba(255,255,255,.95);position:relative">{{ astrideMsg }}</div>
            <div style="display:flex;gap:7px;margin-top:12px;position:relative;flex-wrap:wrap">
              <sc-for list="{{ lowPills }}" as="p" hint-placeholder-count="3">
                <button onclick="{{ p.go }}" style="display:flex;align-items:center;gap:6px;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.12);border-radius:9px;padding:6px 10px;font-size:12px;font-weight:600;color:#DCEFE5;letter-spacing:-.1px"><span style="width:5px;height:5px;border-radius:50%;background:#F0CE84"></span>{{ p.label }}</button>
              </sc-for>
            </div>
            <div style="display:flex;gap:8px;margin-top:15px;position:relative">
              <button onclick="{{ optimize }}" style="flex:1;background:#8DE6B0;border-radius:13px;padding:12px 8px;font-size:14px;font-weight:700;color:#07301F;letter-spacing:-.2px">Review plan</button>
              <button onclick="{{ openType }}" style="flex:1;background:transparent;border:1px solid rgba(255,255,255,.28);border-radius:13px;padding:12px 8px;font-size:14px;font-weight:600;color:#fff;letter-spacing:-.2px">Ask Astride</button>
            </div>
          </div>

          <div style="display:flex;gap:10px;margin-top:12px">
            <button onclick="{{ openType }}" style="flex:1;background:#F4F2EC;border-radius:18px;padding:14px 14px;text-align:left">
              <div style="font-size:12px;font-weight:600;color:#6E7D76;letter-spacing:-.1px">Today&#8217;s list</div>
              <div style="font-size:21px;font-weight:700;color:#0A2B20;letter-spacing:-.6px;margin-top:3px">{{ myListCount }}</div>
            </button>
            <button onclick="{{ openScan }}" style="flex:1;background:#F4F2EC;border-radius:18px;padding:14px 14px;text-align:left">
              <div style="font-size:12px;font-weight:600;color:#6E7D76;letter-spacing:-.1px">After the trip</div>
              <div style="font-size:15px;font-weight:700;color:#0A2B20;letter-spacing:-.3px;margin-top:5px">Scan receipt</div>
            </button>
          </div>

          <sc-if value="{{ hasRecentSuggest }}" hint-placeholder-val="{{ false }}">
          <div style="font-size:14px;font-weight:700;color:#fff;letter-spacing:-.3px;margin:22px 2px 10px">Buy again</div>
          <div style="display:flex;gap:7px;flex-wrap:wrap">
            <sc-for list="{{ recentSuggest }}" as="r" hint-placeholder-count="5">
              <button onclick="{{ r.add }}" style="background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.14);border-radius:10px;padding:8px 13px;font-size:12.5px;font-weight:600;color:#DCEFE5;letter-spacing:-.1px">{{ r.name }}</button>
            </sc-for>
          </div>
          </sc-if>

          <sc-if value="{{ hasPlaceHints }}" hint-placeholder-val="{{ false }}">
          <div style="background:rgba(240,206,132,.1);border:1px solid rgba(240,206,132,.28);border-radius:16px;padding:13px 14px;margin-top:18px">
            <div style="font-size:12px;font-weight:700;color:#F0CE84;letter-spacing:.2px;text-transform:uppercase;margin-bottom:8px">Where to find the rest</div>
            <sc-for list="{{ placeHintList }}" as="h" hint-placeholder-count="2">
              <button onclick="{{ h.open }}" style="width:100%;text-align:left;background:none;padding:6px 0 9px;display:block">
                <div style="display:flex;align-items:baseline;gap:7px">
                  <span style="flex:1;font-size:13.5px;font-weight:600;color:#fff;letter-spacing:-.2px">{{ h.items }}</span>
                  <sc-if value="{{ h.showCount }}" hint-placeholder-val="{{ false }}">
                    <span style="font-size:11px;font-weight:700;color:#F0CE84;white-space:nowrap;flex:none">{{ h.countLabel }}</span>
                  </sc-if>
                </div>
                <div style="font-size:12.5px;font-weight:600;color:#E3C58A;margin-top:2px">{{ h.line }}</div>
                <div style="font-size:11.5px;font-weight:500;color:#8FB3A4;margin-top:1px">{{ h.address }}</div>
              </button>
            </sc-for>
          </div>
          </sc-if>

          <sc-if value="{{ hasListRows }}" hint-placeholder-val="{{ true }}">
          <div style="display:flex;align-items:center;gap:7px;margin:22px 4px 10px">
            <span style="font-size:14px;font-weight:700;color:#fff;letter-spacing:-.3px">Next on your list</span>
            <span style="font-size:13px;font-weight:600;color:#7FA394">({{ listRowsCount }})</span>
          </div>
          <div style="background:#F4F2EC;border-radius:20px;overflow:hidden">
            <sc-for list="{{ listRows }}" as="it" hint-placeholder-count="5">
              <div style="display:flex;align-items:center;gap:12px;padding:12px 14px;width:100%;border-top:1px solid rgba(10,43,32,.07)">
                <button onclick="{{ it.open }}" style="display:flex;align-items:center;gap:12px;flex:1;min-width:0;padding:0;text-align:left">
                  <div style="width:46px;height:46px;border-radius:14px;background:{{ it.tint }};display:flex;align-items:center;justify-content:center;font-size:23px;flex:none">{{ it.emoji }}</div>
                  <div style="flex:1;min-width:0">
                    <div style="font-size:15.5px;font-weight:600;color:#0A2B20;letter-spacing:-.3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{{ it.name }}</div>
                    <div style="font-size:12.5px;font-weight:{{ it.subWeight }};color:{{ it.subColor }};letter-spacing:-.1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:1px">{{ it.sub }}</div>
                    <sc-if value="{{ it.isUnmatched }}" hint-placeholder-val="{{ false }}">
                      <div style="font-size:11.5px;font-weight:600;color:#C96A00;margin-top:2px">Not in the stores I compare</div>
                    </sc-if>
                  </div>
                </button>
                <div style="text-align:right;flex:none">
                  <div style="display:flex;align-items:center;gap:4px;justify-content:flex-end">
                    <span onclick="{{ it.qtyMinus }}" style="width:24px;height:24px;border-radius:8px;background:#E6E3DB;display:flex;align-items:center;justify-content:center;font-size:14px;font-weight:700;color:{{ it.minusColor }}">&#8722;</span>
                    <span onclick="{{ it.qtyEdit }}" style="font-size:12px;font-weight:700;color:#4A463F;min-width:26px;text-align:center">{{ it.qtyLabel }}</span>
                    <span onclick="{{ it.qtyPlus }}" style="width:24px;height:24px;border-radius:8px;background:#E6E3DB;display:flex;align-items:center;justify-content:center;font-size:14px;font-weight:700;color:#4A463F">+</span>
                  </div>
                  <div style="font-size:15px;font-weight:700;color:{{ it.priceColor }};letter-spacing:-.3px;margin-top:1px">{{ it.priceText }}</div>
                </div>
              </div>
            </sc-for>
          </div>
          </sc-if>

          <sc-if value="{{ showOfflineNote }}" hint-placeholder-val="{{ false }}">
            <div style="font-size:12.5px;font-weight:600;color:#F0CE84;margin:12px 4px 0;line-height:1.4">{{ offlineNote }}</div>
          </sc-if>

          <sc-if value="{{ hasShareItems }}" hint-placeholder-val="{{ true }}">
          <button onclick="{{ openShare }}" style="width:100%;display:flex;align-items:center;gap:11px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);border-radius:16px;padding:14px 15px;text-align:left;margin-top:12px">
            <span style="width:32px;height:32px;border-radius:10px;background:rgba(141,230,176,.14);display:flex;align-items:center;justify-content:center;flex:none">
              <svg width="15" height="15" viewBox="0 0 18 18" fill="none" stroke="#8DE6B0" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="13.5" cy="4" r="2.2"></circle><circle cx="4.5" cy="9" r="2.2"></circle><circle cx="13.5" cy="14" r="2.2"></circle><path d="M6.5 7.9 11.5 5.1M6.5 10.1l5 2.8"></path></svg>
            </span>
            <span style="flex:1;font-size:14.5px;font-weight:600;color:#fff;letter-spacing:-.2px">Send this list to someone</span>
          </button>
          </sc-if>

        </div>
        </sc-if>'''

tpl = tpl[:i0] + NEW + ws + tpl[i1:]

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit  (ancien bloc %d octets -> nouveau %d)" % (len(old.rstrip()), len(NEW)))
for s in ("kerma-home-dark", "Review plan", "Ask Astride", "Your household intelligence"):
    print("   %-28s %d" % (s, tpl.count(s)))
print("   <div>    %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if>  %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
print("   <sc-for> %d / %d" % (mk.count("<sc-for"), mk.count("</sc-for>")))
