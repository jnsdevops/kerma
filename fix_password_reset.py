"""Un mot de passe oublie ne doit pas etre une sortie definitive.

L'ecran de connexion n'offrait que « Log in » et « Create account ».
Aucun lien de reinitialisation, nulle part dans l'application. Le
proprietaire du projet peut se depanner depuis Supabase ; personne
d'autre. En janvier, le premier voisin qui oublie son mot de passe est
dehors et n'ecrira pas pour qu'on aille cliquer a sa place - il cessera
simplement d'ouvrir Kerma.

Le parcours complet, en deux moitiés, parce qu'une seule ne sert a rien :

  1. Demander le lien. Un mode « reset » : l'adresse seule, un appel a
     /auth/v1/recover, et une confirmation qui ne dit JAMAIS si le compte
     existe - repondre « compte inconnu » revient a confirmer a un
     inconnu quelles adresses sont inscrites.

  2. Traiter le retour. Supabase renvoie vers l'application avec un jeton
     de recuperation dans le fragment d'URL. Sans ce traitement, le lien
     du courriel ouvre une page qui ne fait rien. On lit le fragment, on
     etablit la session, et on exige aussitot un nouveau mot de passe.

A faire cote Supabase, sinon le lien du courriel ne revient nulle part :
autoriser https://jnsdevops.github.io/kerma/ dans les URL de redirection
(Authentication, URL Configuration).
"""
import json
import sys

PATH = "index.html"

# ── 1. Gabarit : masquer le mot de passe en mode reset ───────────────
OLD_PW = ('<input value="{{ authPasswordVal }}" oninput="{{ setAuthPassword }}" '
          'placeholder="Password" type="password" style="background:#fff;'
          'border:1px solid rgba(17,17,16,.08);border-radius:14px;padding:15px 16px;'
          'font-size:15.5px;color:#111110;outline:none" />')
NEW_PW = ('<sc-if value="{{ showPasswordField }}">' + OLD_PW + '</sc-if>')

# ── 2. Gabarit : le lien « mot de passe oublie » ─────────────────────
OLD_TOGGLE = ('<button onclick="{{ toggleAuthMode }}" style="background:none;'
              'color:#0B7A53;font-size:14px;font-weight:600;padding:10px;'
              'margin-top:2px">{{ authToggleLabel }}</button>')
NEW_TOGGLE = (OLD_TOGGLE +
              '\n          <sc-if value="{{ showForgotLink }}">'
              '<button onclick="{{ goForgot }}" style="background:none;'
              'color:#6E7D76;font-size:13px;font-weight:600;padding:4px">'
              'Forgot your password?</button></sc-if>')

# ── 3. Vue : les trois valeurs dont le gabarit a besoin ──────────────
OLD_VM = """      isSignup: s.authMode === 'signup',"""
NEW_VM = """      isSignup: s.authMode === 'signup',
      // En mode « reset » on ne demande que l'adresse ; en mode « newpw »
      // on ne demande que le nouveau mot de passe.
      showPasswordField: s.authMode !== 'reset',
      showForgotLink: s.authMode === 'login',
      goForgot: this.goForgot,"""

OLD_LBL = """      authButtonLabel: s.authLoading ? 'Please wait…' : (s.authMode==='signup' ? 'Create account' : 'Log in'),
      authToggleLabel: s.authMode==='signup' ? 'Already have an account? Log in' : 'New to Kerma? Create account',"""
NEW_LBL = """      authButtonLabel: s.authLoading ? 'Please wait…' : (
        s.authMode==='signup' ? 'Create account'
        : s.authMode==='reset' ? 'Email me a reset link'
        : s.authMode==='newpw' ? 'Set my new password' : 'Log in'),
      authToggleLabel: (s.authMode==='reset' || s.authMode==='newpw')
        ? 'Back to log in'
        : (s.authMode==='signup' ? 'Already have an account? Log in'
                                 : 'New to Kerma? Create account'),"""

# ── 4. Les modes supplementaires dans la bascule ─────────────────────
OLD_TGL_FN = ("toggleAuthMode = () => this.setState(s => "
              "({ authMode: s.authMode==='login'?'signup':'login', authError:'' }));")
NEW_TGL_FN = ("toggleAuthMode = () => this.setState(s => "
              "({ authMode: s.authMode==='login'?'signup':'login', authError:'' }));\n"
              "  goForgot = () => this.setState({ authMode:'reset', authError:'', "
              "authPassword:'' });")

# ── 5. doAuth : validation, puis les deux nouvelles branches ─────────
OLD_VALID = ("if (!email || !authPassword) { this.setState({ "
             "authError:'Enter your email and password.' }); return; }")
NEW_VALID = """if (authMode === 'reset') { return this._sendReset(email); }
    if (authMode === 'newpw') { return this._setNewPassword(authPassword); }
    if (!email || !authPassword) { this.setState({ authError:'Enter your email and password.' }); return; }"""


def _handlers():
    return """
  // Demander le lien. La reponse ne dit JAMAIS si le compte existe :
  // repondre « compte inconnu » reviendrait a confirmer a un inconnu
  // quelles adresses sont inscrites chez nous.
  _sendReset = async (email) => {
    if (!email) { this.setState({ authError:'Enter your email first.' }); return; }
    this.setState({ authLoading:true, authError:'' });
    try {
      await fetch(this._SB_URL + '/auth/v1/recover', {
        method:'POST',
        headers:{ 'apikey': this._SB_KEY, 'Content-Type':'application/json' },
        body: JSON.stringify({ email,
          redirect_to: location.origin + location.pathname }),
      });
    } catch(e) { /* meme en cas d'echec reseau, voir ci-dessous */ }
    this.setState({ authLoading:false, authMode:'login', authPassword:'',
      authError:'If that email has an account, a reset link is on its way.' });
  };

  // Le retour du lien. Supabase renvoie ici avec un jeton dans le
  // fragment d'URL. Sans ce traitement, le lien du courriel ouvrirait une
  // page qui ne fait rien.
  _consumeRecovery(){
    try {
      const h = String(location.hash || '').replace(/^#/, '');
      if (!h || h.indexOf('type=recovery') < 0) return false;
      const q = new URLSearchParams(h);
      const at = q.get('access_token');
      if (!at) return false;
      this._recovery = { access_token: at, refresh_token: q.get('refresh_token') || '' };
      // Le jeton ne doit pas rester dans la barre d'adresse, ni partir
      // dans un en-tete Referer vers un autre site.
      try { history.replaceState(null, '', location.pathname + location.search); }
      catch(e) {}
      this.setState({ session:false, welcomeSeen:true, authMode:'newpw',
        authPassword:'',
        authError:'Choose a new password to finish signing in.' });
      return true;
    } catch(e) { return false; }
  }

  // Poser le nouveau mot de passe, avec le jeton de recuperation comme
  // autorisation. En cas de succes, la session est etablie : le foyer
  // entre directement, sans avoir a retaper ce qu'il vient de choisir.
  _setNewPassword = async (pw) => {
    const rec = this._recovery || {};
    if (!rec.access_token) {
      this.setState({ authMode:'login',
        authError:'That reset link has expired. Ask for a new one.' });
      return;
    }
    if (!pw || pw.length < 6) {
      this.setState({ authError:'Choose a password with at least 6 characters.' });
      return;
    }
    this.setState({ authLoading:true, authError:'' });
    try {
      const r = await fetch(this._SB_URL + '/auth/v1/user', {
        method:'PUT',
        headers:{ 'apikey': this._SB_KEY, 'Content-Type':'application/json',
                  'Authorization': 'Bearer ' + rec.access_token },
        body: JSON.stringify({ password: pw }),
      });
      if (!r.ok) {
        this.setState({ authLoading:false,
          authError:'That reset link has expired. Ask for a new one.' });
        return;
      }
      const u = await r.json().catch(() => ({}));
      const email = (u && u.email) || '';
      const payload = JSON.stringify({ access_token: rec.access_token,
        refresh_token: rec.refresh_token || '', email });
      sessionStorage.setItem('kerma_session', payload);
      localStorage.setItem('kerma_session', payload);
      this._jwt = rec.access_token;
      this._recovery = null;
      this.setState({ session:{email}, authLoading:false, authPassword:'',
                      authError:'' }, () => {
        this.loadList(); this.loadStock(); this.loadProfile(); this.loadTrips();
      });
    } catch(e) {
      this.setState({ authLoading:false,
        authError:'Could not set that password. Try again.' });
    }
  };
"""


OLD_MOUNT = "    this._initInstall();"
NEW_MOUNT = """    // Avant tout chargement : si on arrive depuis un lien de
    // reinitialisation, c'est un nouveau mot de passe qu'il faut, pas la
    // liste de courses.
    this._consumeRecovery();
    this._initInstall();"""


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = [
        ("champ mot de passe", OLD_PW, NEW_PW),
        ("bascule (gabarit)", OLD_TOGGLE, NEW_TOGGLE),
        ("vue isSignup", OLD_VM, NEW_VM),
        ("libelles", OLD_LBL, NEW_LBL),
        ("toggleAuthMode", OLD_TGL_FN, NEW_TGL_FN + _handlers()),
        ("validation doAuth", OLD_VALID, NEW_VALID),
        ("componentDidMount", OLD_MOUNT, NEW_MOUNT),
    ]
    for name, old, _ in pairs:
        n = doc.count(old)
        if n != 1:
            print(f"RIEN MODIFIE : {name} trouve {n} fois, attendu 1")
            return 1

    for _, old, new in pairs:
        doc = doc.replace(old, new)

    lines[idx] = json.dumps(doc).replace("/", "\\/") + lines[idx].strip()[end:]
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  parcours de reinitialisation complet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
