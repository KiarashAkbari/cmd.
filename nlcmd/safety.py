"""Safety filter: every suggested command passes through here before the user sees it.

Levels:
  safe       read-only, harmless
  caution    changes the system (sudo, installs, writes) -> normal review prompt
  dangerous  can destroy data or break the system -> user must type 'yes'
  blocked    never shown as runnable
"""
import re

SAFE, CAUTION, DANGEROUS, BLOCKED = "safe", "caution", "dangerous", "blocked"
_ORDER = {SAFE: 0, CAUTION: 1, DANGEROUS: 2, BLOCKED: 3}

# Patterns that are never allowed.
_BLOCKED = [
    (r"\brm\s+(--?[\w-]*\s+)*-[a-zA-Z]*[rR][a-zA-Z]*\s+(--?[\w-]*\s+)*[\"']?(/|/\*|~|~/|~/\*|\$HOME/?\*?)[\"']?(\s|$)",
     "recursive delete of / or home"),
    (r"--no-preserve-root", "removes the safety lock on deleting /"),
    (r"\b(ba|z)?sh\s+-c\s+[\"']?\$\(\s*(curl|wget)\b", "runs a downloaded script"),
    (r"\b(mkfs(\.\w+)?|wipefs)\b", "formats a disk"),
    (r"\bdd\b.*\bof=/dev/(sd|nvme|hd|vd|mmcblk)", "overwrites a disk"),
    (r">\s*/dev/(sd|nvme|hd|vd|mmcblk)", "writes directly to a disk"),
    (r":\(\)\s*\{\s*:\|:&\s*\}\s*;\s*:", "fork bomb"),
    (r"\bchmod\s+(-[a-zA-Z]*\s+)*-?R?\s*[0-7]*777\s+/(\s|$)", "opens permissions on /"),
    (r"\bchown\s+(-[a-zA-Z]*\s+)*-R\b.*\s/(\s|$)", "changes owner of /"),
    (r"(curl|wget)\b[^|]*\|\s*(sudo\s+)?(ba|z)?sh\b", "pipes a download straight into a shell"),
]

# Patterns that need explicit 'yes'.
_DANGEROUS = [
    (r"\brm\b", "deletes files"),
    (r"\bshred\b", "destroys file contents"),
    (r"\bgio\s+trash\s+--empty\b", "permanently deletes everything in the trash"),
    (r"\b(kill|pkill|killall)\b", "stops processes"),
    (r"\bchmod\s+(-[a-zA-Z]*\s+)*-R\b|\bchown\s+(-[a-zA-Z]*\s+)*-R\b", "recursive permission change"),
    (r"\bapt(-get)?\s+(remove|purge|autoremove)\b", "removes packages"),
    (r"\b(shutdown|reboot|poweroff|halt)\b", "turns the machine off"),
    (r"\bsystemctl\s+(stop|disable|mask)\b", "stops a service"),
    (r"\b(fdisk|parted|gdisk)\b", "edits partitions"),
    (r"\bmv\b.*\s/(etc|usr|bin|boot|lib)\b", "moves system files"),
    (r">\s*/etc/", "overwrites a system config file"),
    (r"\bdd\b", "raw disk copy"),
    (r"\b(mdk3|mdk4|aireplay-ng|hping3|ettercap|bettercap|arpspoof|hydra|medusa)\b",
     "network attack / password-cracking tool: only use on networks you own"),
]

# Patterns that change the system but are usually fine.
_CAUTION = [
    (r"\bsudo\b", "runs as root"),
    (r"\bapt(-get)?\s+(install|upgrade|full-upgrade|dist-upgrade)\b", "installs or upgrades software"),
    (r"\b(mv|cp)\b", "moves or copies files"),
    (r"\b(chmod|chown)\b", "changes permissions"),
    (r"\bsystemctl\s+(start|restart|enable)\b", "starts a service"),
    (r"(^|[^2&])>\s*(?!/dev/null)[^\s&]", "writes to a file"),
]


def check(command: str):
    """Return (level, reasons) for a shell command."""
    level, reasons = SAFE, []
    for table, lvl in ((_BLOCKED, BLOCKED), (_DANGEROUS, DANGEROUS), (_CAUTION, CAUTION)):
        for pattern, why in table:
            if re.search(pattern, command):
                reasons.append(why)
                if _ORDER[lvl] > _ORDER[level]:
                    level = lvl
    return level, reasons
