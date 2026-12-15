"""KERMA — le premier lancement cesse de mentir au foyer, et de le deconnecter
chaque semaine.

TROIS DEFAUTS DU PARCOURS D'INSCRIPTION, TROUVES EN PARCOURANT LA VRAIE
APPLICATION DANS UN NAVIGATEUR PILOTE.

1. KERMA ANNONCE UN ECHEC ALORS QUE LE COMPTE A ETE CREE.

    if (data.access_token) { /* succes */ }
    else { msg = 'Could not create account. Try logging in instead.' }

Quand la confirmation par e-mail est activee dans Supabase — et c'est le
reglage par defaut — `/auth/v1/signup` repond avec un objet utilisateur mais
SANS `access_token`. Le code lit l'absence de jeton comme un echec et affiche
« impossible de creer le compte, essayez de vous connecter ».

Or le compte existe. Et la connexion echouera aussi tant que l'e-mail n'est
pas confirme. Le foyer tourne en boucle en lisant quelque chose de faux.

Le correctif distingue les deux cas et dit la verite dans chacun.

2. « KEEP ME SIGNED IN » EST DECOCHE PAR DEFAUT.

    authRemember: false
    ...
    sessionStorage.setItem('kerma_session', payload);
    if (this.state.authRemember) { localStorage.setItem(...) } else { ... }

Sans la case, la session vit dans `sessionStorage` : elle disparait a la
fermeture de l'application. Or Kerma est un produit hebdomadaire. A chaque
course, le foyer rouvre l'icone et retombe sur l'ecran de connexion, avec un
mot de passe invente une fois trois semaines plus tot.

C'est un abandon garanti, et silencieux : personne ne se plaint, les gens
arretent simplement d'ouvrir l'application. Pour une application de foyer
posee sur un ecran d'accueil, le bon defaut est coche. La case reste, pour
qui veut l'inverse.

3. AUCUNE REGLE DE MOT DE PASSE N'EST ANNONCEE.

Supabase impose six caracteres minimum. En dessous, le foyer recevait le
message d'erreur brut de l'API sans savoir ce qu'on attendait de lui. On le
verifie avant d'appeler le reseau, et on l'annonce sous le champ.

CE QUI N'EST PAS DANS CE CORRECTIF.

Le quatrieme defaut : le compte est une porte absolue, sans « essayer sans
compte » ni retour en arriere. Le vrai correctif est un premier lancement
local — ajouter des articles et voir un plan avant de creer quoi que ce soit.
C'est un chantier, pas un correctif, et il se decide separement.

    python3 fix_auth.py index.html
Rien n'est ecrit si une seule ancre manque.
"""
import json
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
lines = open(path, encoding="utf-8").readlines()
idx = next(i for i, l in enumerate(lines) if l.strip().startswith('"<!DOCTYPE'))
tpl, _ = json.JSONDecoder().raw_decode(lines[idx].strip())
orig = tpl


def die(msg):
    sys.exit("ERREUR: " + msg + " - RIEN MODIFIE")


def swap(txt, old, new, label):
    if txt.count(old) != 1:
        die("%s trouve %d fois" % (label, txt.count(old)))
    return txt.replace(old, new, 1)


# --- 1. rester connecte par defaut ---
tpl = swap(tpl,
           "authMode: 'login', authEmail: '', authPassword: '', authError: '',"
           " authLoading: false, authRemember: false,\n",
           "authMode: 'login', authEmail: '', authPassword: '', authError: '',"
           " authLoading: false,\n"
           "    // Coche par defaut. Sans cela la session vit dans sessionStorage et\n"
           "    // disparait a la fermeture : un produit hebdomadaire redemanderait\n"
           "    // le mot de passe a chaque course, et on perdrait le foyer en\n"
           "    // silence. La case reste, pour qui veut l'inverse.\n"
           "    authRemember: true,\n",
           "etat initial de authRemember")

tpl = swap(tpl,
           "authEmail:'', authPassword:'', authRemember:false });",
           "authEmail:'', authPassword:'', authRemember:true });",
           "authRemember a la deconnexion")

# --- 2. une regle de mot de passe annoncee, verifiee avant le reseau ---
tpl = swap(tpl,
           "    if (!email || !authPassword) { this.setState({ authError:"
           "'Enter your email and password.' }); return; }\n",
           "    if (!email || !authPassword) { this.setState({ authError:"
           "'Enter your email and password.' }); return; }\n"
           "    // Supabase impose six caracteres. Le dire ici evite au foyer de\n"
           "    // recevoir le message d'erreur brut de l'API sans savoir pourquoi.\n"
           "    if (authMode === 'signup' && authPassword.length < 6) {\n"
           "      this.setState({ authError:"
           "'Choose a password with at least 6 characters.' }); return;\n"
           "    }\n",
           "verification de longueur du mot de passe")

# --- 3. ne plus annoncer un echec quand le compte a ete cree ---
tpl = swap(tpl,
           "        const msg = data.msg || data.error_description ||"
           " (authMode==='signup' ? 'Could not create account."
           " Try logging in instead.' : 'Incorrect email or password.');\n",
           "        // Quand la confirmation par e-mail est active dans Supabase, une\n"
           "        // inscription reussie renvoie un utilisateur SANS jeton. Le lire\n"
           "        // comme un echec revient a dire au foyer que son compte n'existe\n"
           "        // pas, alors qu'il vient d'etre cree — et la connexion echouera\n"
           "        // elle aussi tant que l'e-mail n'est pas confirme.\n"
           "        if (authMode === 'signup' && data && data.id && !data.access_token) {\n"
           "          this.setState({ authError:"
           "'Account created. Check your email to confirm it, then log in.',\n"
           "                          authMode:'login', authLoading:false });\n"
           "          return;\n"
           "        }\n"
           "        const msg = data.msg || data.error_description ||"
           " (authMode==='signup' ? 'Could not create account."
           " Try logging in instead.' : 'Incorrect email or password.');\n",
           "branche d'inscription en attente de confirmation")

# --- 4. la regle, annoncee sous le champ, a l'inscription seulement ---
tpl = swap(tpl,
           '          <input value="{{ authPasswordVal }}" oninput="{{ setAuthPassword }}"'
           ' placeholder="Password" type="password" style="background:#fff;'
           'border:1px solid rgba(17,17,16,.08);border-radius:14px;padding:15px 16px;'
           'font-size:15.5px;color:#111110;outline:none" />\n',
           '          <input value="{{ authPasswordVal }}" oninput="{{ setAuthPassword }}"'
           ' placeholder="Password" type="password" style="background:#fff;'
           'border:1px solid rgba(17,17,16,.08);border-radius:14px;padding:15px 16px;'
           'font-size:15.5px;color:#111110;outline:none" />\n'
           '          <sc-if value="{{ isSignup }}" hint-placeholder-val="{{ true }}">\n'
           '            <div style="font-size:12.5px;color:#A6A19A;margin:-4px 4px 0">'
           'At least 6 characters</div>\n'
           '          </sc-if>\n',
           "indication sous le champ de mot de passe")

tpl = swap(tpl,
           "      authButtonLabel: s.authLoading ? 'Please wait\u2026' :"
           " (s.authMode==='signup' ? 'Create account' : 'Log in'),\n",
           "      isSignup: s.authMode === 'signup',\n"
           "      authButtonLabel: s.authLoading ? 'Please wait\u2026' :"
           " (s.authMode==='signup' ? 'Create account' : 'Log in'),\n",
           "cle isSignup dans la charge")


# --- garde-fous ---
def ck(cond, msg):
    if not cond:
        die(msg)


ck(tpl.count("authRemember: true") == 1, "le defaut de session n'est pas pose une fois")
ck(tpl.count("authRemember:true") == 1, "la deconnexion ne remet pas le defaut")
ck(tpl.count("authRemember: false") == 0 and tpl.count("authRemember:false") == 0,
   "un authRemember a false subsiste")
ck(tpl.count("!data.access_token") == 1, "la branche de confirmation n'est pas posee")
ck(tpl.count("Account created. Check your email") == 1,
   "le message de confirmation n'est pas pose une fois")
ck(tpl.count("Could not create account") == 1,
   "l'ancien message a ete perdu ou duplique")
ck(tpl.count("at least 6 characters") == 1, "la verification de longueur manque")
ck(tpl.count("At least 6 characters") == 1, "l'indication sous le champ manque")
ck(tpl.count("{{ isSignup }}") == 1 and tpl.count("isSignup: s.authMode === 'signup'") == 1,
   "isSignup n'est pas calcule et lie une fois")
# -- la mecanique d'authentification est intacte par ailleurs
for need in ["{{ authEmailVal }}", "{{ authPasswordVal }}", "{{ setAuthEmail }}",
             "{{ setAuthPassword }}", "{{ toggleRemember }}", "{{ authSubmit }}",
             "{{ authButtonLabel }}", "{{ authToggleLabel }}", "{{ showAuth }}",
             "{{ showWelcome }}", "/auth/v1/signup", "sessionStorage.setItem"]:
    ck(tpl.count(need) == orig.count(need), "%s a bouge" % need)
# -- structure : une condition de plus, un div de plus
ck(tpl.count("<sc-if") == orig.count("<sc-if") + 1
   and tpl.count("</sc-if>") == orig.count("</sc-if>") + 1,
   "%d -> %d <sc-if> (attendu +1)" % (orig.count("<sc-if"), tpl.count("<sc-if")))
ck(tpl.count("<div") == orig.count("<div") + 1
   and tpl.count("</div>") == orig.count("</div>") + 1,
   "%d -> %d <div> (attendu +1)" % (orig.count("<div"), tpl.count("<div")))
ck(tpl.count("<input") == orig.count("<input"), "le nombre de champs a change")
ck(tpl.count("<button") == orig.count("<button"), "le nombre de boutons a change")
# -- le travail des correctifs precedents est intact
ck(tpl.count("'kerma_trip'") == 1 and tpl.count("{{ listRows }}") == 1
   and tpl.count("{{ hasPriceTracker }}") == 1, "un correctif precedent a bouge")
ck(tpl.count("{{ !") == 0, "une liaison avec une negation est revenue")

lines[idx] = json.dumps(tpl).replace("/", "\\/") + "</script>\n"
open(path, "w", encoding="utf-8").write("".join(lines))

chk = next(l for l in open(path, encoding="utf-8").read().split("\n")
           if l.strip().startswith('"<!DOCTYPE'))
assert json.JSONDecoder().raw_decode(chk.strip())[0] == tpl, "ECHEC: aller-retour JSON"
n = open(path, encoding="utf-8").read().count("</script>")
assert n == 5, "ECHEC: %d </script> au lieu de 5" % n
print("OK - session gardee par defaut, message d'inscription honnete, regle annoncee")
