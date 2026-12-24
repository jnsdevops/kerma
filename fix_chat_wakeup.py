#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Le chat ne doit pas abandonner pendant que le serveur se reveille.

Capture du 24/12, 10h55 : « I couldn't reach my server. Nothing is on
your list. » Une seule tentative du foyer, juste apres un
redeploiement.

Trois defauts se cumulaient :

  - Render en offre gratuit met 30 a 60 secondes a se reveiller, et
    renvoie 502 pendant un redeploiement. Le chat attendait 45 s.
  - les trois tentatives s'enchainaient sans pause, donc toutes les
    trois tombaient dans la meme fenetre de quelques secondes ou le
    serveur redemarre.
  - le message accusait le serveur sans distinguer les cas, et
    « Nothing is on your list » laisse croire a une perte.

Un reveil n'est pas une panne. L'app doit attendre, reessayer, et le
dire honnetement.
"""
import json
import sys

PATH = "index.html"

OLD_T = (
    "    const slow = /receipt\\/scan|receipt\\/reconcile|dish\\/ingredients|optimize|products\\/|v1\\/ask/.test(url);\n"
    "    const c = new AbortController();\n"
    "    const t = setTimeout(() => c.abort(), slow ? 45000 : 15000);"
)
NEW_T = (
    "    const slow = /receipt\\/scan|receipt\\/reconcile|dish\\/ingredients|optimize|products\\//.test(url);\n"
    "    // Le chat a son propre budget. L'hebergement en offre gratuite\n"
    "    // s'endort, et un reveil prend 30 a 60 s AVANT que le modele ne\n"
    "    // commence a repondre. A 45 s l'app abandonnait d'elle-meme puis\n"
    "    // accusait le serveur.\n"
    "    const chat = /v1\\/ask/.test(url);\n"
    "    const c = new AbortController();\n"
    "    const t = setTimeout(() => c.abort(), chat ? 90000 : (slow ? 45000 : 15000));"
)

OLD_LOOP = (
    "    let d = await this._askStream(payload);\n"
    "    for (let attempt = 0; attempt < 2 && !d; attempt++) {\n"
    "      try {\n"
    "        const token = await this.getToken();\n"
    "        if (!token) break;"
)
NEW_LOOP = (
    "    let d = await this._askStream(payload);\n"
    "    // Pourquoi ca a echoue, pas seulement que ca a echoue : un serveur\n"
    "    // qui redemarre (502, 503, 504) n'est pas un serveur absent, et un\n"
    "    // abandon par delai n'est pas une panne reseau.\n"
    "    let why = '';\n"
    "    for (let attempt = 0; attempt < 3 && !d; attempt++) {\n"
    "      // Laisser au serveur le temps de se lever. Trois tentatives\n"
    "      // collees tombaient toutes dans la meme fenetre de redemarrage.\n"
    "      if (attempt) {\n"
    "        await new Promise(res => setTimeout(res, attempt * 5000));\n"
    "      }\n"
    "      try {\n"
    "        const token = await this.getToken();\n"
    "        if (!token) break;"
)

OLD_CATCH = (
    "        if (r.ok) d = await r.json();\n"
    "        else if (r.status < 500) break;\n"
    "      } catch (e) { d = null; }\n"
    "    }"
)
NEW_CATCH = (
    "        if (r.ok) d = await r.json();\n"
    "        else if (r.status >= 500) { why = 'waking'; }\n"
    "        else { why = 'refused'; break; }\n"
    "      } catch (e) {\n"
    "        d = null;\n"
    "        why = (e && e.name === 'AbortError') ? 'slow' : (why || 'offline');\n"
    "      }\n"
    "    }"
)

OLD_MSG = (
    "      this._pushChat({ role: 'astride', offerText: text,\n"
    "        text: \"I couldn't reach my server. Nothing is on your list \\u2014 \"\n"
    "            + \"tap below if you want it added exactly as you wrote it.\" });\n"
    "      return;"
)
NEW_MSG = (
    "      // Dire ce qui s'est reellement passe. « Nothing is on your list »\n"
    "      // seul laissait croire a une perte, alors que rien n'a bouge.\n"
    "      const _why = (why === 'waking' || why === 'slow')\n"
    "        ? \"My server was still waking up, so I haven't touched your list. \"\n"
    "          + \"Send that again in a few seconds and it should go through.\"\n"
    "        : (why === 'refused')\n"
    "          ? \"My server turned that down, so nothing changed on your list.\"\n"
    "          : \"I couldn't reach my server, so nothing changed on your list.\";\n"
    "      this._pushChat({ role: 'astride', offerText: text,\n"
    "        text: _why + \" You can also add it exactly as you wrote it:\" });\n"
    "      return;"
)

EDITS = [("budget de temps du chat", OLD_T, NEW_T, 1),
         ("boucle avec attente", OLD_LOOP, NEW_LOOP, 1),
         ("motif de l'echec", OLD_CATCH, NEW_CATCH, 1),
         ("message honnete", OLD_MSG, NEW_MSG, 1)]


def main() -> int:
    raw = open(PATH, encoding="utf-8").read()
    start = raw.index('"<!DOCTYPE')
    doc, end = json.JSONDecoder().raw_decode(raw[start:])
    end += start

    for label, old, new, want in EDITS:
        n = doc.count(old)
        if n != want:
            print(f"ERREUR: ancre « {label} » trouvee {n} fois, {want} attendue"
                  " - RIEN MODIFIE")
            return 1
        doc = doc.replace(old, new)

    out = raw[:start] + json.dumps(doc).replace("/", "\\/") + raw[end:]
    open(PATH, "w", encoding="utf-8").write(out)
    for label, _, _, _ in EDITS:
        print(f"OK  {label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
