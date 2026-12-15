"""Le vérificateur attendait 4 balises </script>. Le correctif PWA en ajoute
un cinquième, volontairement : le bloc du <head> qui repose les balises de
manifeste que le moteur x-dc efface au démarrage, et qui enregistre le
service worker. 5 est donc la bonne valeur désormais.
"""
import sys

p = "check_render.js"
s = open(p, encoding="utf-8").read()

OLD = ("const scripts = (fs.readFileSync(path, 'utf8')"
       ".match(/<\\/script/gi) || []).length;\n"
       "if (scripts !== 4) problems.push(`balises </script> : "
       "${scripts} au lieu de 4`);")

NEW = ("// Le <head> porte un cinquieme bloc <script> depuis le correctif PWA :\n"
       "// il repose les balises de manifeste que le moteur x-dc efface au\n"
       "// demarrage, et enregistre le service worker. Quatre etait l'invariant\n"
       "// d'avant. Si ce nombre retombe a quatre, c'est que le correctif PWA a\n"
       "// saute et que l'application n'est plus installable.\n"
       "const scripts = (fs.readFileSync(path, 'utf8')"
       ".match(/<\\/script/gi) || []).length;\n"
       "if (scripts !== 5) problems.push(`balises </script> : "
       "${scripts} au lieu de 5`);")

if s.count(OLD) != 1:
    sys.exit("ERREUR: ancre trouvee %d fois - RIEN MODIFIE" % s.count(OLD))

s = s.replace(OLD, NEW, 1)
assert s.count("scripts !== 5") == 1 and "scripts !== 4" not in s
open(p, "w", encoding="utf-8").write(s)
print("OK - check_render.js attend desormais 5 balises </script>")
