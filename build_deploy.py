"""Write dist/PoEControllerPlugin.py with the real SSH username (dist/ is git-ignored)."""
import os, re, sys

if len(sys.argv) != 2:
    sys.exit("usage: python build_deploy.py <ssh_user>")
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "plugins", "PoEControllerPlugin.py"), encoding="utf-8").read()
out, n = re.subn(r'DEFAULT_SSH_USERNAME = ".*"', 'DEFAULT_SSH_USERNAME = "%s"' % sys.argv[1], src, count=1)
assert n == 1
os.makedirs(os.path.join(here, "dist"), exist_ok=True)
dst = os.path.join(here, "dist", "PoEControllerPlugin.py")
open(dst, "w", encoding="utf-8", newline="\n").write(out)
print("wrote", dst)
