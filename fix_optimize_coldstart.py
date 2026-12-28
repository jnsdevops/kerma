"""Faire survivre l'optimisation au reveil de l'hebergeur.

« Kerma optimize error: Failed to fetch », dans une boite de dialogue
brute, a 22h36. Trois defauts derriere, tous les miens.

1. L'optimisation avait 45 secondes. Le chat en a 90 depuis le 25
decembre, et pour la raison exacte qui s'applique ici : l'offre gratuite
de Render s'endort apres quinze minutes et met 30 a 60 secondes a se
reveiller, AVANT que le travail ne commence. J'ai donne le budget au
chat et laisse l'appel le plus lourd de l'application a la moitie.

2. Rien ne reveillait le serveur avant d'optimiser. Le ping de sante
existe, mais seulement a l'ouverture de l'application - or on optimise
souvent bien plus tard, quand le service s'est rendormi.

3. L'echec se presentait en alert() avec le message technique brut. Le
foyer lit « Failed to fetch » et ne sait ni ce qui s'est passe, ni si sa
liste a souffert, ni quoi faire.
"""
import json
import sys

PATH = "index.html"

OLD_BUDGET = """    const t = setTimeout(() => c.abort(), chat ? 90000 : (slow ? 45000 : 15000));"""

NEW_BUDGET = """    // L'optimisation subit le meme reveil que le chat, et travaille
    // davantage une fois reveillee : elle merite le meme budget.
    const heavy = chat || /v1\\/optimize/.test(url);
    const t = setTimeout(() => c.abort(), heavy ? 90000 : (slow ? 45000 : 15000));"""

OLD_CALL = """      const body = this._kermaBody();
      console.log('[Kerma] REAL optimize body:', JSON.stringify(body));
      const resp = await this._fetchT(this._RAILWAY+'/v1/optimize',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+token},body:JSON.stringify(body)});"""

NEW_CALL = """      const body = this._kermaBody();
      console.log('[Kerma] REAL optimize body:', JSON.stringify(body));
      // Reveiller avant de demander. L'hebergement gratuit s'endort apres
      // quinze minutes, et l'optimisation arrive souvent longtemps apres
      // l'ouverture de l'application. On ne lit pas la reponse : le seul
      // but est que la machine soit debout quand la vraie demande part.
      await this._warm();
      const resp = await this._fetchT(this._RAILWAY+'/v1/optimize',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+token},body:JSON.stringify(body)});"""

OLD_CATCH = """    } catch(e){ this._trail('EXCEPTION: ' + e.message); console.error('kerma:optimize EXCEPTION',e); alert('Kerma optimize error: '+e.message); this.setState({flow:'decision'}); }
  };"""

NEW_CATCH = """    } catch(e){ this._trail('EXCEPTION: ' + e.message); console.error('kerma:optimize EXCEPTION',e); alert(this._reachMsg(e)); this.setState({flow:'decision'}); }
  };
  // Un ping bref, sans lire la reponse ni se plaindre : il suffit qu'il
  // mette la machine debout.
  _warm = async () => {
    try { await this._fetchT(this._RAILWAY + '/health', { method:'GET' }); }
    catch(e) {}
  };
  // « Failed to fetch » ne dit rien a personne, et laisse croire que la
  // liste a souffert. Dire ce qui s'est passe, et que rien n'est perdu.
  _reachMsg = (e) => {
    const m = String((e && e.message) || '');
    const coupe = /abort|Failed to fetch|NetworkError|Load failed/i.test(m);
    if (coupe) {
      return "Kerma couldn't reach its server, so nothing was calculated \\u2014 your list is untouched. The server falls asleep when unused and takes up to a minute to wake. Try again in a moment.";
    }
    return "Kerma hit a problem while optimizing, so nothing was calculated \\u2014 your list is untouched. Details: " + m;
  };"""


def main():
    src = open(PATH, encoding="utf-8").read()
    lines = src.split("\n")
    idx = next(i for i, l in enumerate(lines)
               if l.lstrip().startswith('"<!DOCTYPE'))
    doc, end = json.JSONDecoder().raw_decode(lines[idx].strip().rstrip(","))

    pairs = (("budget _fetchT", OLD_BUDGET, NEW_BUDGET),
             ("appel optimize", OLD_CALL, NEW_CALL),
             ("bloc catch", OLD_CATCH, NEW_CATCH))
    for name, old, _ in pairs:
        n = doc.count(old)
        if n != 1:
            print(f"RIEN MODIFIE : {name} trouve {n} fois, attendu 1")
            return 1

    for _, old, new in pairs:
        doc = doc.replace(old, new)

    tail = lines[idx].strip()[end:]
    lines[idx] = json.dumps(doc).replace("/", "\\/") + tail
    open(PATH, "w", encoding="utf-8").write("\n".join(lines))
    print("OK  optimisation : 90 s, reveil prealable, message honnete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
