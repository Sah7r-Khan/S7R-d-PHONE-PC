"""Platform ke hisaab se backend: Linux = Bluetooth HFP (oFono), Windows = AT commands (keypad phone).
PHONEPC_BACKEND=at set karein to Linux par bhi AT backend (e.g. /dev/rfcomm0) chalega."""
import os
import sys

if sys.platform == "win32" or os.environ.get("PHONEPC_BACKEND") == "at":
    from . import calls_at as calls, obex_at as obex
    if sys.platform == "win32":
        from . import net_win as net
    else:
        from . import net
    WINDOWS = True
else:
    from . import calls, obex, net
    WINDOWS = False
