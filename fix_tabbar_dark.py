import json, sys

P = "index.html"
src = open(P, encoding="utf-8").read()
idx = src.find('"<!DOCTYPE')
if idx < 0:
    print("ERREUR: gabarit introuvable - RIEN MODIFIE"); sys.exit(1)
tpl, end = json.JSONDecoder().raw_decode(src[idx:])
head, tail = src[:idx], src[idx + end:]

if "kerma-fab" in tpl:
    print("ERREUR: deja applique - RIEN MODIFIE"); sys.exit(1)

MINT, DIM = "'#8DE6B0'", "'#6E8C7F'"
E = []

# 1-2. La barre passe sur fond vert profond : le vert actif d'avant y etait
#      illisible. Menthe pour l'onglet courant, vert eteint pour les autres.
E.append((
"cHome:screen==='home'?G:GREY, cShop:screen==='shop'?G:GREY, cSav:screen==='savings'?G:GREY, cProf:screen==='profile'?G:GREY,",
"cHome:screen==='home'?%s:%s, cShop:screen==='shop'?%s:%s, cSav:screen==='savings'?%s:%s, cProf:screen==='profile'?%s:%s,"
% (MINT, DIM, MINT, DIM, MINT, DIM, MINT, DIM)))

E.append((
"cStock:screen==='stock'?G:GREY,",
"cStock:screen==='stock'?%s:%s," % (MINT, DIM)))

# 3. Cinq entrees et le bouton central, comme la maquette. Stock devient
#    Pantry, Savings devient Insights : ce sont les mots de ton deck.
START = '<sc-if value="{{ showTabBar }}" hint-placeholder-val="{{ true }}">'
ENDM  = '<div style="position:absolute;bottom:8px;left:50%;transform:translateX(-50%)'
if tpl.count(START) != 1 or tpl.count(ENDM) != 1:
    print("ERREUR: reperes de barre introuvables - RIEN MODIFIE"); sys.exit(1)
i0 = tpl.index(START); i1 = tpl.index(ENDM, i0)
old = tpl[i0:i1]
if not old.rstrip().endswith("</sc-if>"):
    print("ERREUR: fin de barre inattendue - RIEN MODIFIE"); sys.exit(1)
ws = old[len(old.rstrip()):]

ICON = ('<svg width="24" height="24" viewBox="0 0 25 25" fill="none">%s</svg>')
BAR = '''<sc-if value="{{ showTabBar }}" hint-placeholder-val="{{ true }}">
      <div class="kerma-tabbar" style="position:absolute;left:0;right:0;bottom:0;z-index:50;height:84px;background:rgba(8,35,26,.94);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);border-top:1px solid rgba(255,255,255,.08);display:flex;align-items:flex-start;padding:9px 6px 0">
        <button onclick="{{ goHome }}" style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px">
          ''' + ICON % '<path d="M4 10.5 12.5 4l8.5 6.5V20a1.4 1.4 0 0 1-1.4 1.4H5.4A1.4 1.4 0 0 1 4 20v-9.5Z" stroke="{{ cHome }}" stroke-width="1.8" stroke-linejoin="round"></path>' + '''
          <span style="font-size:10px;font-weight:600;color:{{ cHome }};letter-spacing:-.1px">Home</span>
        </button>
        <button onclick="{{ goStock }}" style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px">
          ''' + ICON % '<path d="M5 9.5h15v10.5a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V9.5Z" stroke="{{ cStock }}" stroke-width="1.8" stroke-linejoin="round"></path><path d="M4 5.5h17v4H4z" stroke="{{ cStock }}" stroke-width="1.8" stroke-linejoin="round"></path><path d="M10.5 14h4" stroke="{{ cStock }}" stroke-width="1.8" stroke-linecap="round"></path>' + '''
          <span style="font-size:10px;font-weight:600;color:{{ cStock }};letter-spacing:-.1px">Pantry</span>
        </button>
        <div style="width:66px;flex:none;display:flex;justify-content:center">
          <button class="kerma-fab" onclick="{{ openType }}" style="width:56px;height:56px;margin-top:-16px;border-radius:50%;background:linear-gradient(150deg,#8DE6B0,#4FC98A);display:flex;align-items:center;justify-content:center;box-shadow:0 10px 24px -8px rgba(79,201,138,.65)">
            <svg width="26" height="26" viewBox="0 0 24 24"><path d="M12 2.6 13.9 9 20.4 11 13.9 13 12 19.4 10.1 13 3.6 11 10.1 9 12 2.6Z" fill="#07301F"></path></svg>
          </button>
        </div>
        <button onclick="{{ goSavings }}" style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px">
          ''' + ICON % '<path d="M5 20.5V14M10.3 20.5V8M15.6 20.5v-5M21 20.5V5" stroke="{{ cSav }}" stroke-width="1.8" stroke-linecap="round"></path>' + '''
          <span style="font-size:10px;font-weight:600;color:{{ cSav }};letter-spacing:-.1px">Insights</span>
        </button>
        <button onclick="{{ goProfile }}" style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px">
          ''' + ICON % '<circle cx="12.5" cy="9" r="4" stroke="{{ cProf }}" stroke-width="1.8"></circle><path d="M5.5 20.5a7 7 0 0 1 14 0" stroke="{{ cProf }}" stroke-width="1.8" stroke-linecap="round"></path>' + '''
          <span style="font-size:10px;font-weight:600;color:{{ cProf }};letter-spacing:-.1px">Profile</span>
        </button>
      </div>
      </sc-if>'''

E.append((old.rstrip(), BAR))

# 4. Le trait du bas etait noir : invisible sur une barre sombre.
E.append((
'width:134px;height:5px;border-radius:3px;background:#111110;opacity:.35',
'width:134px;height:5px;border-radius:3px;background:#FFFFFF;opacity:.32'))

for n, (a, b) in enumerate(E, 1):
    if tpl.count(a) != 1:
        print("ERREUR: ancre %d trouvee %d fois - RIEN MODIFIE" % (n, tpl.count(a)))
        sys.exit(1)
    tpl = tpl.replace(a, b, 1)

open(P, "w", encoding="utf-8").write(head + json.dumps(tpl).replace("/", "\\/") + tail)
mk = tpl[:tpl.index("class ")]
print("OK: ecrit")
for s in ("kerma-fab", "Pantry<", "Insights<", "#8DE6B0", "#6E8C7F"):
    print("   %-14s %d" % (s, tpl.count(s)))
print("   <div>    %d / %d" % (mk.count("<div"), mk.count("</div>")))
print("   <sc-if>  %d / %d" % (mk.count("<sc-if"), mk.count("</sc-if>")))
print("   <sc-for> %d / %d" % (mk.count("<sc-for"), mk.count("</sc-for>")))
