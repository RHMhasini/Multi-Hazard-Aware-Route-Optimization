from common import *
import subprocess
if not __debug__:raise RuntimeError('Assertions must be enabled')
for script in ('province','fixtures','report'):
    subprocess.run([sys.executable,'-B',str(OUT/(script+'.py')),str(ROOT)],check=True)
