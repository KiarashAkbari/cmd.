"""Intent catalog: what cmd. knows how to do.

Each intent has:
  build(text) -> command string, or None when a needed value is missing
  phrases     -> example requests used ONLY at training time ({slots} get random fillers)

Adding a task = add one entry here, then run:  python3 train.py
"""
from . import slots as S


def _need(*vals):
    return all(v for v in vals)


def _install(t):
    p = S.packages(t, "install|get|add|setup|set up|download|put|grab|need")
    return f"sudo apt install {' '.join(p)}" if p else None


def _remove(t):
    p = S.packages(t, "uninstall|remove|delete|purge|get rid of")
    return f"sudo apt remove {' '.join(p)}" if p else None


def _search_pkg(t):
    n = S.name(t, "search|find|look for|look up|is there|available|exists")
    return f"apt search {S.q(n)}" if n else None


def _find_file(t):
    f = S.files(t)
    if not f:
        n = S.name(t, "find|locate|search for|search|where is|where's|look for")
        f = [n] if n else []
    if not f:
        return None
    return f"find {S.q(S.path_after_prep(t, '~'))} -iname {S.q(f[0])} 2>/dev/null"


def _find_text(t):
    s = S.search_text(t)
    return f"grep -rni {S.q(s)} {S.q(S.path_after_prep(t, '.'))} 2>/dev/null" if s else None


def _big_files(t):
    return f"du -ah {S.q(S.path_after_prep(t, '~'))} 2>/dev/null | sort -rh | head -n 20"


def _folder_size(t):
    return f"du -sh {S.q(S.path_after_prep(t, '.'))}"


def _list_files(t):
    return f"ls -lah {S.q(S.path_after_prep(t, '.'))}"


def _mkdir(t):
    n = S.name(t, "create|make|new|mkdir|add")
    n = None if n in ("folder", "directory", "dir") else n
    if not n:
        w = S.words_after(t, "folder|directory|dir")
        n = w[0] if w and w[0] not in ("named", "called") else (w[1] if len(w) > 1 else None)
    if not n:
        return None
    base = S.path_after_prep(t, None)
    return f"mkdir -p {S.q(base + '/' + n if base else n)}"


def _file_arg(cmd):
    def build(t):
        f = S.files(t)
        return f"{cmd} {S.q(f[0])}" if f else None
    return build


def _mount(t):
    from .drives import mount_command
    return mount_command(t)[0]


def _unmount(t):
    from .drives import unmount_command
    return unmount_command(t)


_APP_ALIASES = {
    "chrome": ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"],
    "google chrome": ["google-chrome", "google-chrome-stable"], "chromium": ["chromium", "chromium-browser"],
    "vscode": ["code"], "vs code": ["code"], "visual studio code": ["code"], "code": ["code"],
    "files": ["nautilus"], "file manager": ["nautilus"], "terminal": ["gnome-terminal", "kgx"],
    "settings": ["gnome-control-center"], "calculator": ["gnome-calculator"],
    "text editor": ["gnome-text-editor", "gedit"], "browser": ["xdg-open https://"],
    "spotify": ["spotify"], "telegram": ["telegram-desktop", "Telegram"], "discord": ["discord"],
}


def _open(t):
    import shutil
    u = S.url(t)
    if u:
        return f"xdg-open {S.q(u)}"
    f = S.files(t)
    if f:
        return f"xdg-open {S.q(f[0])}"
    w = S.words_after(t, "open|launch|start|run|fire up")
    if not w:
        return None
    phrase = " ".join(w[:3])
    cands = _APP_ALIASES.get(phrase) or _APP_ALIASES.get(w[0]) or [w[0]]
    if cands[0].startswith("xdg-open"):
        return cands[0]
    exe = next((c for c in cands if shutil.which(c)), cands[0])
    if not __import__("re").fullmatch(r"[\w.+\-]+", exe):
        return None
    return f"nohup {exe} >/dev/null 2>&1 &"


def _diff(t):
    f = S.files(t)
    return f"diff -u {S.q(f[0])} {S.q(f[1])}" if len(f) >= 2 else None


def _tail(t):
    f = S.files(t)
    if not f:
        return None
    if any(w in t.lower() for w in ("follow", "live", "watch", "real time", "realtime", "as it")):
        return f"tail -f {S.q(f[0])}"
    n = S.number(t)
    return f"tail -n {n or 20} {S.q(f[0])}"


def _extract(t):
    f = S.files(t)
    if not f:
        return None
    a = f[0].lower()
    if a.endswith(".zip"):
        return f"unzip {S.q(f[0])}"
    if a.endswith(".rar"):
        return f"unrar x {S.q(f[0])}"
    if a.endswith(".7z"):
        return f"7z x {S.q(f[0])}"
    return f"tar -xf {S.q(f[0])}"


def _compress(t):
    f = S.files(t)
    target = f[0] if f else S.path_after_prep(t, None) or S.name(t, "compress|zip|archive|pack|tar")
    if not target:
        return None
    base = target.rstrip("/").split("/")[-1] or "archive"
    if base in ("~", "."):
        base = "archive"
    return f"tar -czf {S.q(base + '.tar.gz')} {S.q(target)}"


def _copy(t):
    sd = S.src_dst(t)
    return f"cp -r {S.q(sd[0])} {S.q(sd[1])}" if sd else None


def _move(t):
    sd = S.src_dst(t)
    return f"mv {S.q(sd[0])} {S.q(sd[1])}" if sd else None


def _kill(t):
    n = S.number(t)
    if n:
        return f"kill {n}"
    n = S.name(t, "kill|stop|end|terminate|close|quit|force quit")
    return f"pkill {S.q(n)}" if n else None


def _service(action):
    def build(t):
        n = S.name(t, "restart|reload|start|stop|status|check|of|is|enable|disable|service")
        if not n:
            return None
        pre = "" if action == "status" else "sudo "
        return f"{pre}systemctl {action} {S.q(n)}"
    return build


def _port(t):
    n = S.number(t)
    return f"sudo ss -tulpn | grep ':{n}\\b'" if n else "sudo ss -tulpn"


def _ping(t):
    h = S.host(t)
    return f"ping -c 4 {S.q(h)}" if h else None


def _download(t):
    u = S.url(t)
    return f"wget {S.q(u)}" if u else None


def _fixed(cmd):
    return lambda t: cmd


INTENTS = {
    "install_pkg": (_install, [
        "install {pkg}", "install {pkg} and {pkg}", "please install {pkg}", "get {pkg}",
        "can you install {pkg}", "i want to install {pkg}", "setup {pkg}", "add {pkg} to my system",
        "how do i install {pkg}", "install the {pkg} package", "download and install {pkg}",
        "i need {pkg} installed", "put {pkg} on my computer", "i need {pkg}", "grab {pkg}"]),
    "remove_pkg": (_remove, [
        "uninstall {pkg}", "remove {pkg}", "remove the {pkg} package", "delete the program {pkg}",
        "get rid of {pkg}", "purge {pkg}", "how do i uninstall {pkg}", "i don't want {pkg} anymore remove it"]),
    "update_system": (_fixed("sudo apt update && sudo apt upgrade"), [
        "update my system", "update everything", "upgrade all packages", "update ubuntu",
        "install updates", "check for updates", "upgrade the system", "update all my apps",
        "apt update", "make my system up to date"]),
    "search_pkg": (_search_pkg, [
        "search for package {pkg}", "is there a package for {pkg}", "find package {pkg}",
        "look up the {pkg} package", "is {pkg} available in apt", "search apt for {pkg}"]),
    "find_file": (_find_file, [
        "find {file}", "find {file} in {place}", "where is {file}", "locate {file}",
        "search for {file} in {place}", "find the file {file} in {place}", "look for {file}",
        "where did i save {file}", "find file {file} under {place}", "find {file} in drive {letter}"]),
    "find_text": (_find_text, [
        "search for the word {word} in {place}", "find text {word} in files", "grep {word}",
        "which files contain {word}", "search files for \"{word}\"", "find files containing {word} in {place}",
        "look for the string {word} inside {place}"]),
    "big_files": (_big_files, [
        "find big files", "what is taking up space", "show largest files in {place}",
        "which files are using the most space", "find large files", "biggest files in {place}",
        "what's eating my disk space", "what's using my disk", "what is filling up my disk",
        "what's using all my storage", "what takes the most space"]),
    "disk_usage": (_fixed("df -h"), [
        "how much disk space do i have", "show disk usage", "check free space", "disk space left",
        "how full is my disk", "storage left", "show free disk space", "how much space is left on my drive"]),
    "open_app": (_open, [
        "open {proc}", "launch {proc}", "open chrome", "start firefox", "open vscode", "run {proc}",
        "open the file manager", "open {file}", "open {url}", "launch the terminal", "fire up {proc}",
        "open settings", "open the calculator"]),
    "list_disks": (_fixed("lsblk -e7 -o NAME,SIZE,TYPE,FSTYPE,LABEL,MOUNTPOINTS"), [
        "show disk partitions", "list my drives", "list disks", "what drives do i have",
        "show partitions", "where are my disks mounted", "list block devices", "show all disks",
        "which drives are connected", "where are my drives mounted"]),
    "mount_drive": (_mount, [
        "mount drive {letter}", "open drive {letter}", "mount my windows drive", "access drive {letter}",
        "mount the {letter} drive", "connect my windows partition", "mount the ntfs partition",
        "make drive {letter} available", "mount my usb drive", "mount drive {letter} writable",
        "i can't see my {letter} drive", "attach drive {letter}", "mount windows partition read write"]),
    "unmount_drive": (_unmount, [
        "unmount drive {letter}", "unmount the {letter} drive", "eject drive {letter}",
        "safely remove drive {letter}", "umount drive {letter}", "disconnect drive {letter}"]),
    "system_logs": (_fixed("journalctl -p err -b --no-pager | tail -n 50"), [
        "show system logs", "show recent errors", "system errors", "check the logs for errors",
        "what went wrong on boot", "show warnings since boot", "view system log"]),
    "diff_files": (_diff, [
        "compare {file} and {file}", "diff {file} {file}", "difference between {file} and {file}",
        "what changed between {file} and {file}", "show differences between {file} and {file}"]),
    "folder_size": (_folder_size, [
        "how big is {place}", "size of {place} folder", "how much space does {place} use",
        "folder size of {place}", "check the size of this folder", "how large is the {place} directory"]),
    "memory": (_fixed("free -h"), [
        "how much ram do i have", "show memory usage", "check memory", "free memory",
        "how much ram is used", "ram usage", "memory left"]),
    "cpu_info": (_fixed("lscpu"), [
        "what cpu do i have", "show cpu info", "processor details", "how many cores do i have",
        "cpu model", "tell me about my processor", "what processor is in this computer", "cpu specs"]),
    "list_processes": (_fixed("ps aux --sort=-%cpu | head -n 15"), [
        "show running processes", "what is running", "list processes", "what's using my cpu",
        "top processes", "which programs are running", "show me what is slowing my computer"]),
    "kill_process": (_kill, [
        "kill {proc}", "stop the {proc} process", "kill process {num}", "close {proc}",
        "force quit {proc}", "end {proc}", "terminate process {num}", "kill pid {num}"]),
    "list_files": (_list_files, [
        "list files", "show files in {place}", "what's in {place}", "list everything in {place}",
        "show me the files here", "show hidden files", "ls {place}", "what files are in this folder"]),
    "current_dir": (_fixed("pwd"), [
        "where am i", "what folder am i in", "current directory", "show current path",
        "which directory is this", "print working directory"]),
    "make_dir": (_mkdir, [
        "create a folder called {name}", "make a directory named {name}", "new folder {name}",
        "mkdir {name}", "create folder {name} in {place}", "make a new directory {name}"]),
    "extract": (_extract, [
        "extract {archive}", "unzip {archive}", "unpack {archive}", "decompress {archive}",
        "open the archive {archive}", "extract files from {archive}", "untar {archive}"]),
    "compress": (_compress, [
        "compress {place}", "zip {place}", "make an archive of {place}", "compress {file}",
        "create a tar of {place}", "pack {place} into an archive", "archive the {place} folder",
        "zip my {place} folder", "compress my {place} folder", "zip up my {place}", "make a zip of my {place}"]),
    "copy": (_copy, [
        "copy {file} to {place}", "copy the file {file} into {place}", "duplicate {file} to {place}",
        "cp {file} to {place}", "copy folder {name} to {place}"]),
    "move": (_move, [
        "move {file} to {place}", "move the file {file} into {place}", "rename {file} to {file}",
        "transfer {file} to {place}", "mv {file} to {place}"]),
    "delete_file": (_file_arg("rm"), [
        "delete {file}", "remove the file {file}", "delete the file {file}", "erase {file}",
        "rm {file}", "throw away {file}", "get rid of the file {file}"]),
    "make_executable": (_file_arg("chmod +x"), [
        "make {file} executable", "give {file} execute permission", "allow {file} to run",
        "chmod +x {file}", "make the script {file} runnable"]),
    "show_file": (_file_arg("cat"), [
        "show {file}", "print {file}", "display the contents of {file}", "what's inside {file}",
        "read {file}", "cat {file}", "open {file} in the terminal"]),
    "tail_file": (_tail, [
        "show last {num} lines of {file}", "last lines of {file}", "tail {file}", "end of {file}",
        "follow {file}", "watch {file} live", "show the last {num} lines in {file}",
        "follow the log {file} in real time", "see new lines in {file} as they come"]),
    "count_lines": (_file_arg("wc -l"), [
        "how many lines in {file}", "count lines of {file}", "line count of {file}",
        "number of lines in {file}"]),
    "service_status": (_service("status"), [
        "is {svc} running", "status of {svc}", "check {svc} service", "is the {svc} service up",
        "show {svc} status"]),
    "service_restart": (_service("restart"), [
        "restart {svc}", "restart the {svc} service", "reload {svc}", "reboot the {svc} service"]),
    "service_start": (_service("start"), [
        "start {svc}", "start the {svc} service", "turn on {svc}", "launch the {svc} service"]),
    "service_stop": (_service("stop"), [
        "stop the {svc} service", "stop service {svc}", "turn off {svc} service", "shut down {svc} service"]),
    "ip_address": (_fixed("ip -brief address"), [
        "what is my ip", "show my ip address", "my local ip", "network interfaces",
        "ip address of this machine", "show network info"]),
    "check_port": (_port, [
        "what is using port {num}", "check port {num}", "is port {num} open", "show open ports",
        "which ports are listening", "who is on port {num}"]),
    "ping": (_ping, [
        "ping {host}", "is {host} up", "check connection to {host}", "can i reach {host}",
        "test internet with {host}"]),
    "download": (_download, [
        "download {url}", "download the file from {url}", "get {url}", "wget {url}", "fetch {url}"]),
    "os_version": (_fixed("lsb_release -a"), [
        "what ubuntu version do i have", "show os version", "which linux is this", "os info",
        "what version of linux am i running", "distro version"]),
    "uptime": (_fixed("uptime -p"), [
        "how long has my computer been on", "uptime", "how long since last reboot", "system uptime"]),
    "reboot": (_fixed("sudo reboot"), [
        "reboot", "restart my computer", "restart the machine", "reboot the system", "restart pc"]),
    "shutdown": (_fixed("sudo shutdown now"), [
        "shut down", "turn off the computer", "power off", "shutdown now", "turn off my pc"]),
    "whoami": (_fixed("whoami"), [
        "what is my username", "who am i", "which user am i", "current user"]),
}

# Out-of-scope examples so the model learns to say "not sure" instead of guessing.
NONE_PHRASES = [
    "make me a sandwich", "what's the weather", "tell me a joke", "hello", "thanks",
    "write a poem", "who won the game", "what time is it in tokyo", "translate this to french",
    "how are you", "play some music", "order a pizza", "what is love", "explain quantum physics",
    "send an email to my boss", "book a flight", "set an alarm", "what's 2 plus 2",
    "open facebook", "call mom", "good morning", "recommend a movie", "draw a cat",
    "who is the president", "what should i eat for dinner", "how tall is mount everest",
    "sing a song", "what day is christmas", "are you a robot", "i love you", "say something funny",
]


# Everyday problems for beginners (free up space, wifi, volume, battery...).
from .everyday import INTENTS_EXTRA  # noqa: E402
INTENTS.update(INTENTS_EXTRA)
