"""Le verificateur attendait 4 balises </script>. Le correctif PWA en ajoute
un cinquieme, volontairement : le bloc du <head> qui repose les balises de
manifeste que le moteur x-dc efface au demarrage, et qui enregistre le
service worker. 5 est donc la bonne valeur desormais.
"""
import sys

p = "check_render.js"
lines = open(p, encoding="utf-8").readlines()

hits = [i for i, l in enumerate(lines) if "scripts !== 4" in l]
if len(hits) != 1:
    sys.exit("ERREUR: %d ligne(s) avec « scripts !== 4 » - RIEN MODIFIE" % len(hits))

i = hits[0]
lines[i] = lines[i].replace("scripts !== 4", "scripts !== 5")
lines[i] = lines[i].replace("au lieu de 4", "au lieu de 5")

lines.insert(i,
  "// Le <head> porte un cinquieme bloc <script> depuis le correctif PWA : il\n"
  "// repose les balises de manifeste que le moteur x-dc efface au demarrage,\n"
  "// et enregistre le service worker. Quatre etait l'invariant d'avant. Si ce\n"
  "// nombre retombe a quatre, c'est que le correctif PWA a saute et que\n"
  "// l'application n'est plus installable.\n")

out = "".join(lines)
if out.count("scripts !== 5") != 1 or "scripts !== 4" in out:
    sys.exit("ERREUR: remplacement incoherent - RIEN MODIFIE")
if "au lieu de 4" in out:
    sys.exit("ERREUR: le message parle encore de 4 - RIEN MODIFIE")

open(p, "w", encoding="utf-8").write(out)
print("OK - check_render.js attend desormais 5 balises </script>")
