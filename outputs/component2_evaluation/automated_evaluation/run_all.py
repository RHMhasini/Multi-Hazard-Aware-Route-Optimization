from common import *
import subprocess
if not __debug__:raise RuntimeError("Enable assertions before running")
integrity('hashes_before')
for name in ['baseline','audit','sweep','controlled','report']:
    subprocess.run([sys.executable,'-B',str(OUT/(name+'.py')),str(ROOT)],check=True)
