"""Une adresse mal formee n'est pas un secret.

Le champ contenait « sonsangjanogmail.com » - sans arobase. La demande de
reinitialisation est partie quand meme, et l'ecran a repondu « If that
email has an account, a reset link is on its way ». Le foyer a attendu un
courriel qui ne pouvait pas exister.

Ce message indifferencie est volontaire : repondre « compte inconnu »
reviendrait a confirmer a un inconnu quelles adresses sont inscrites ici.
Mais une adresse MAL FORMEE ne pose aucune question de vie privee - dire
« ce n'est pas une adresse e-mail » ne revele rien de personne. On valide
donc la forme avant d'envoyer, et on ne rassure que si l'envoi avait une
chance d'aboutir.

Second defaut, visible sur la meme capture : le message s'affichait en
rouge alors qu'il annoncait un succes. Un message informatif prend
desormais la couleur de Kerma, le rouge reste aux erreurs.
"""
import json
import sys

PATH = "index.html"

OLD_SEND = """  _sendReset = async (email) => {
    if (!email) { this.setState({ authError:'Enter your email first.' }); return; }
    this.setState({ authLoading:true, authError:'' });"""

NEW_SEND = """  _sendReset = async (email) => {
    if (!email) { this.setState({ authError:'Enter your email first.',
                                  authOk:false }); return; }
    // Une adresse sans arobase ne peut rien recevoir. Le dire ne revele
    // rien de personne, contrairement a « compte inconnu » - et sans
    // cela le foyer attend un courriel qui ne peut pas exister.
    if (!/^[^\\s@]+@[^\\s@]+\\.[^\\s@]{2,}$/.test(email)) {
      this.setState({ authError:'That doesn\\u2019t look like an email address \\u2014 check it and try again.',
                      authOk:false });
      return;
    }
    this.setState({ authLoading:true, authError:'', authOk:false });"""

OLD_OK = """    this.setState({ authLoading:false, authMode:'login', authPassword:'',
      authError:'If that email has an account, a reset link is on its way.' });"""
NEW_OK = """    this.setState({ authLoading:false, authMode:'login', authPassword:'',
      authOk:true,
      authError:'If that email has an account, a reset link is on its way. '
                + 'Check your spam folder too.' });"""

# La bande : rouge pour une erreur, vert pour une information.
OLD_BAND = ('<div style="font-size:13px;color:#C0392B;font-weight:500;'
            'padding:2px 4px">{{ authErrorText }}</div>')
NEW_BAND = ('<div style="font-size:13px;color:{{ authNoticeColor }};'
            'font-weight:500;padding:2px 4px;line-height:1.45">'
            '{{ authErrorText }}</div>')

OLD_VM = "      authHasError: !!s.authError, authErrorText: s.authError||'',"
NEW_VM = ("      authHasError: !!s.authError, authErrorText: s.authError||'',\n"
          "      // Un succes annonce en rouge se lit comme une panne.\n"
          "      authNoticeColor: s.authOk ? '#0B7A53' : '#C0392B',")

# authOk doit retomber des que le foyer retouche au formulaire, sinon le
# vert survivrait a l'erreur suivante.
RESETS = (
    ("setAuthEmail = (e) => this.setState({ authEmail: e.target.value, authError:'' });",
     "setAuthEmail = (e) => this.setState({ authEmail: e.target.value, authError:'', authOk:false });"),
    ("setAuthPassword = (e) => this.setState({ authPassword: e.target.value, authError:'' });",
     "setAuthPassword = (e) => this.setState({ authPassword: e.target.value, authError:'', authOk:false });"),
    ("toggleAuthMode = () => this.setState(s => ({ authMode: s.authMode==='login'?'signup':'login', authError:'' }));",
     "toggleAuthMode = () => this.setState(s => ({ authMode: s.authMode==='login'?'signup':'login', authError:'', authOk:false }));"),
    ("goForgot = () => this.setState({ authMode:'reset', authError:'', authPassword:'' });",
     "goForgot = () => this.setState({ authMode:'reset', authError:'', authPassword:'', authOk:false });"),
)

OLD_STATE = "    authMode: 'login', authEmail: '', authPassword: '', authError: '', authLoading: false,"
NEW_STATE = ("    authMode: 'login', authEmail: '', authPassword: '', authError: '', authLoading: false,\n"
             "    // authOk : le message affiche annonce un succes, pas une erreur.\n"
             "    authOk: false,")


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = [("_sendReset", OLD_SEND, NEW_SEND),
             ("message de succes", OLD_OK, NEW_OK),
             ("bande", OLD_BAND, NEW_BAND),
             ("vue", OLD_VM, NEW_VM),
             ("etat", OLD_STATE, NEW_STATE)] + \
            [(f"reset {i}", a, b) for i, (a, b) in enumerate(RESETS, 1)]

    for name, old, _ in pairs:
        n = doc.count(old)
        if n != 1:
            print(f"RIEN MODIFIE : {name} trouve {n} fois, attendu 1")
            return 1

    for _, old, new in pairs:
        doc = doc.replace(old, new)

    lines[idx] = json.dumps(doc).replace("/", "\\/") + lines[idx].strip()[end:]
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  forme validee, et le succes n'est plus rouge")
    return 0


if __name__ == "__main__":
    sys.exit(main())
