"""Phone Master: laptop + phone ka poora haal (battery, RAM, CPU, storage, network) aur safe cleaner."""
import os
import platform
import shutil
import tempfile
import time

from . import extras


def _psutil():
    try:
        import psutil
        return psutil
    except ImportError:
        return None


def info(cfg):
    ps = _psutil()
    out = {"os": f"{platform.system()} {platform.release()}", "host": platform.node(), "python": platform.python_version()}
    home = os.path.expanduser("~")
    du = shutil.disk_usage(home)
    out["storage"] = {"total_gb": round(du.total / 1e9, 1), "used_gb": round(du.used / 1e9, 1),
                      "free_gb": round(du.free / 1e9, 1), "percent": round(du.used / du.total * 100)}
    if ps:
        vm = ps.virtual_memory()
        out["ram"] = {"total_gb": round(vm.total / 1e9, 1), "used_gb": round(vm.used / 1e9, 1), "percent": round(vm.percent)}
        out["cpu"] = {"percent": ps.cpu_percent(interval=0.3), "cores": ps.cpu_count()}
        b = ps.sensors_battery() if hasattr(ps, "sensors_battery") else None
        out["laptop_battery"] = {"percent": round(b.percent), "plugged": b.power_plugged,
                                 "mins_left": (b.secsleft // 60 if b.secsleft and b.secsleft > 0 else None)} if b else None
        out["uptime_h"] = round((time.time() - ps.boot_time()) / 3600, 1)
        n = ps.net_io_counters()
        out["net_total_mb"] = round((n.bytes_recv + n.bytes_sent) / 1e6)
    out["junk_mb"] = round(_junk_size() / 1e6, 1)
    out["usage"] = extras.usage_summary()
    out["blocked_count"] = len(cfg.get("blocked", []))
    return out


def _junk_files(max_age_h=24):
    """Sirf safe jagah: user TEMP folder ki 24 ghante purani files, aur S7R-d ke apne cache."""
    now = time.time()
    roots = [tempfile.gettempdir()]
    here = os.path.dirname(os.path.abspath(__file__))
    for root in roots:
        for dp, dn, fn in os.walk(root):
            for f in fn:
                p = os.path.join(dp, f)
                try:
                    st = os.stat(p)
                    if now - st.st_mtime > max_age_h * 3600:
                        yield p, st.st_size
                except OSError:
                    continue
    for dp, dn, fn in os.walk(here):
        if os.path.basename(dp) == "__pycache__":
            for f in fn:
                p = os.path.join(dp, f)
                try:
                    yield p, os.path.getsize(p)
                except OSError:
                    pass


def _junk_size():
    total = 0
    for i, (_, sz) in enumerate(_junk_files()):
        total += sz
        if i > 20000:
            break
    return total


def clean():
    freed, count, skipped = 0, 0, 0
    for p, sz in list(_junk_files()):
        try:
            os.remove(p)
            freed += sz
            count += 1
        except OSError:
            skipped += 1   # file istemal me hai
    return {"freed_mb": round(freed / 1e6, 1), "files": count, "skipped": skipped}
