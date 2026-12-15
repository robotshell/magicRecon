#!/usr/bin/env python3
import argparse
import configparser
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

__version__ = "4.0.0"

USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-zA-Z0-9_](?:[a-zA-Z0-9_-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$")

REQUIRED_BINARIES = [
    "whois", "dig", "whatweb", "theHarvester", "aquatone", "nmap", "dirsearch",
    "sqlmap", "subjack", "mailspoof", "arjun", "subfinder", "amass", "httpx",
    "nuclei", "gau", "gf", "qsreplace", "dalfox", "anew", "hakrawler",
    "findomain", "notify",
]

REQUIRED_SCRIPTS = [
    ("Asnlookup", "asnlookup.py"),
    ("ssl-checker", "ssl_checker.py"),
    ("cloud_enum", "cloud_enum.py"),
    ("GitDorker", "GitDorker.py"),
    ("robotScraper", "robotscraper.py"),
    ("Corsy", "corsy.py"),
    ("SecretFinder", "SecretFinder.py"),
    ("Bolt", "bolt.py"),
    ("shcheck", "shcheck.py"),
    ("byp4xx", "byp4xx.py"),
]


def paint(code):
    return f"\033[{code}m" if USE_COLOR else ""


BOLD, DIM, RED, GREEN, YELLOW, CYAN, MAGENTA, RESET = (
    paint(c) for c in ("1", "2", "31", "32", "33", "36", "35", "0")
)


def banner():
    print(
        f"\n  {BOLD}magicRecon{RESET} {DIM}v{__version__}{RESET}\n"
        f"  {DIM}recon & vulnerability scanning orchestrator · github.com/robotshell{RESET}\n"
    )


def section(label, note=""):
    print(f"\n{BOLD}{GREEN}[+] {label}{RESET}")
    if note:
        print(f"{CYAN}{note}{RESET}\n")


def info(msg):
    print(f"{BOLD}{GREEN}[*]{RESET} {msg}")


def warn(msg):
    print(f"{YELLOW}[!]{RESET} {msg}")


def error(msg):
    print(f"{RED}[x]{RESET} {msg}", file=sys.stderr)


def die(msg):
    error(msg)
    sys.exit(1)


def valid_domain(value):
    return bool(DOMAIN_RE.match(value))


def load_config(path):
    cfg = configparser.ConfigParser()
    if not cfg.read(path):
        die(f"config file not found: {path}")
    return cfg


class Recon:
    def __init__(self, cfg, args):
        self.args = args
        self.notify = args.notify
        self.dry = args.dry_run
        self.root = Path.cwd() / "targets"
        self.tools = Path(os.path.expanduser(cfg.get("paths", "tools_dir", fallback="~/tools")))
        self.dns_dict = cfg.get("wordlists", "dns_dictionary", fallback="").strip()
        self.wordlist = cfg.get("wordlists", "dictionary", fallback="").strip()
        self.github_token = cfg.get("keys", "github_token", fallback="").strip()
        self.collaborator = cfg.get("keys", "burp_collaborator", fallback="").strip()
        self.aquatone_timeout = cfg.get("options", "aquatone_timeout", fallback="50000").strip()
        self.massive_time = int(cfg.get("options", "massive_time", fallback="3600"))
        self.exclude_status = cfg.get("options", "exclude_status", fallback="404,403,401,503").strip()
        self.nmap_flags = cfg.get("options", "nmap_flags", fallback="-p- --open -T4 -n").strip()
        self.threads = cfg.get("options", "threads", fallback="50").strip()
        self.pending = []

    def script(self, *parts):
        return str(self.tools.joinpath(*parts))

    def available(self, needs):
        missing = []
        for item in needs:
            if "/" in item or item.endswith(".py"):
                if not os.path.exists(item):
                    missing.append(item)
            elif shutil.which(item) is None:
                missing.append(item)
        return missing

    def sh(self, cmd, outfile=None, needs=(), notify_as=None):
        if self.dry:
            print(f"{DIM}$ {cmd}{RESET}")
            if outfile:
                self.pending.append((notify_as or "", outfile))
            return
        missing = self.available(needs)
        if missing:
            warn(f"skipping, not found: {', '.join(missing)}")
            return
        f = open(outfile, "w", errors="replace") if outfile else None
        try:
            proc = subprocess.Popen(
                cmd, shell=True, executable="/bin/bash",
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, errors="replace",
            )
            for line in proc.stdout:
                sys.stdout.write(line)
                if f:
                    f.write(line)
            proc.wait()
        except KeyboardInterrupt:
            proc.terminate()
            raise
        finally:
            if f:
                f.close()
        if outfile and notify_as:
            self.pending.append((notify_as, outfile))

    def flush_notify(self):
        if not self.notify:
            self.pending.clear()
            return
        for label, path in self.pending:
            if not os.path.exists(path):
                continue
            q = shlex.quote(path)
            subprocess.run(f'printf "[+] %s\\n" {shlex.quote(label)} | notify -silent', shell=True)
            subprocess.run(f"cat {q} | notify -silent", shell=True)
        self.pending.clear()

    def check(self):
        info("checking dependencies\n")
        ok = miss = 0

        print(f"{BOLD}binaries{RESET}")
        for name in sorted(REQUIRED_BINARIES):
            if shutil.which(name):
                print(f"  {GREEN}ok{RESET}      {name}")
                ok += 1
            else:
                print(f"  {RED}missing{RESET} {name}")
                miss += 1

        print(f"\n{BOLD}scripts{RESET} {DIM}({self.tools}){RESET}")
        for folder, filename in REQUIRED_SCRIPTS:
            path = self.script(folder, filename)
            if os.path.exists(path):
                print(f"  {GREEN}ok{RESET}      {folder}/{filename}")
                ok += 1
            else:
                print(f"  {RED}missing{RESET} {folder}/{filename}")
                miss += 1

        print(f"\n{BOLD}config{RESET}")
        for label, value in (("github_token", self.github_token), ("burp_collaborator", self.collaborator),
                             ("dns_dictionary", self.dns_dict), ("dictionary", self.wordlist)):
            if value:
                print(f"  {GREEN}set{RESET}     {label}")
            else:
                print(f"  {YELLOW}unset{RESET}   {label}")

        print()
        if miss:
            warn(f"{ok} found, {miss} missing. Run ./install.sh or install the missing tools")
        else:
            info(f"all {ok} dependencies found")

    def workdir(self, domain, phase):
        path = self.root / domain / phase
        if self.dry:
            return path
        if path.exists():
            shutil.rmtree(path)
        path.mkdir(parents=True)
        return path

    def header(self, title, domain):
        info(title)
        ip = ""
        if not self.dry and shutil.which("dig"):
            ip = subprocess.run(["dig", "+short", domain], capture_output=True, text=True).stdout.strip().split("\n")[0]
        info(f"target: {YELLOW}{domain}{RESET}")
        if ip:
            info(f"ip: {YELLOW}{ip}{RESET}")

    def alive(self, domain):
        if self.dry:
            return True
        return subprocess.run(["ping", "-c", "1", "-W", "2", domain], capture_output=True).returncode == 0

    def passive(self, domain, abort_on_dead=True):
        self.header("starting footprinting", domain)
        if not self.alive(domain):
            warn(f"{domain} is not responding to ping")
            if abort_on_dead:
                return
        out = self.workdir(domain, "footprinting")
        url = "https://" + domain
        company = domain.split(".")[0]
        d = shlex.quote(domain)

        section("Whois", "domain, registrar, name servers and dates")
        self.sh(
            f"whois {d} | grep -iE 'Domain|Registry|Registrar|Updated|Creation|Registrant|Name Server|DNSSEC|Status|Admin|Tech' | grep -v 'VeriSign Global Registry'",
            out / "whois.txt", needs=["whois"], notify_as="Whois",
        )

        section("DNS records", "A, MX, NS, TXT and SOA records")
        self.sh(
            f"for t in A AAAA MX NS TXT SOA CNAME; do echo \"== $t ==\"; dig +short $t {d}; done",
            out / "dns.txt", needs=["dig"], notify_as="DNS records",
        )

        section("ASN lookup", "autonomous system owned by the company")
        self.sh(
            f"python3 -I {shlex.quote(self.script('Asnlookup', 'asnlookup.py'))} -o {shlex.quote(company)}",
            out / "asn.txt", needs=[self.script("Asnlookup", "asnlookup.py")], notify_as="ASN lookup",
        )

        section("WhatWeb", "web technologies, server, cookies and headers")
        self.sh(f"whatweb -a 3 {d}", out / "whatweb.txt", needs=["whatweb"], notify_as="WhatWeb")

        section("SSL/TLS", "certificate details")
        self.sh(
            f"python3 -I {shlex.quote(self.script('ssl-checker', 'ssl_checker.py'))} -H {shlex.quote(url)}",
            out / "ssl.txt", needs=[self.script("ssl-checker", "ssl_checker.py")], notify_as="SSL/TLS",
        )

        section("Screenshot", "capturing the home page with aquatone")
        self.sh(
            f"echo {shlex.quote(url)} | aquatone -screenshot-timeout {self.aquatone_timeout} -out {shlex.quote(str(out / 'screenshot'))}",
            needs=["aquatone"],
        )

        section("theHarvester", "emails, hosts, users and ips from public sources")
        self.sh(
            f"theHarvester -d {d} -b all -l 500 -f {shlex.quote(str(out / 'theharvester'))}",
            out / "theharvester.txt", needs=["theHarvester"], notify_as="theHarvester",
        )

        section("CloudEnum", "public buckets in AWS, Azure and Google Cloud")
        self.sh(
            f"python3 -I {shlex.quote(self.script('cloud_enum', 'cloud_enum.py'))} -k {shlex.quote(company)} --quickscan",
            out / "cloud.txt", needs=[self.script("cloud_enum", "cloud_enum.py")], notify_as="CloudEnum",
        )

        if self.github_token:
            section("GitDorker", "sensitive data exposed on GitHub")
            self.sh(
                f"python3 -I {shlex.quote(self.script('GitDorker', 'GitDorker.py'))} -t {shlex.quote(self.github_token)} "
                f"-d {shlex.quote(self.script('GitDorker', 'Dorks', 'alldorksv3'))} -q {d} -o {shlex.quote(str(out / 'dorks.txt'))}",
                needs=[self.script("GitDorker", "GitDorker.py")], notify_as="GitDorker",
            )
        else:
            warn("github_token not set in config.ini, skipping GitDorker")

        self.flush_notify()

    def active(self, domain, abort_on_dead=True):
        self.header("starting fingerprinting", domain)
        out = self.workdir(domain, "fingerprinting")
        url = "https://" + domain
        d = shlex.quote(domain)

        section("robots.txt & sitemaps", "live paths from robots.txt and sitemaps")
        self.sh(
            f"python3 -I {shlex.quote(self.script('robotScraper', 'robotscraper.py'))} -d {d} -o {shlex.quote(str(out / 'robots.txt'))}",
            needs=[self.script("robotScraper", "robotscraper.py")], notify_as="robots.txt & sitemaps",
        )

        section("URL gathering", "crawling and archived urls with hakrawler and gau")
        paths = out / "paths.txt"
        self.sh(
            f"(echo {shlex.quote(url)} | hakrawler; gau {d}) 2>/dev/null | sort -u",
            paths, needs=["gau"], notify_as="URLs",
        )

        section("Parameters", "query parameters with arjun")
        self.sh(
            f"arjun -u {shlex.quote(url)} -oT {shlex.quote(str(out / 'parameters.txt'))}",
            needs=["arjun"], notify_as="Parameters",
        )
        if (out / "parameters.txt").exists():
            self.pending.append(("Parameters", out / "parameters.txt"))

        section("Secrets in JS", "api keys and tokens inside javascript files")
        js = out / "js.txt"
        self.sh(
            f"gau {d} | grep -iE '\\.js$' | httpx -mc 200 -content-type -silent | grep -i javascript | awk '{{print $1}}' | sort -u",
            js, needs=["gau", "httpx"],
        )
        if not self.dry and js.exists():
            self.sh(
                f"while read -r u; do python3 -I {shlex.quote(self.script('SecretFinder', 'SecretFinder.py'))} -i \"$u\" -o cli; done < {shlex.quote(str(js))}",
                out / "secretfinder.txt", needs=[self.script("SecretFinder", "SecretFinder.py")], notify_as="Secrets in JS",
            )

        section("DirSearch", "interesting directories and files")
        dir_needs = ["dirsearch"]
        dir_cmd = f"dirsearch -u {d} --deep-recursive --random-agent --exclude-status {self.exclude_status} -o {shlex.quote(str(out / 'dirsearch.txt'))}"
        if self.wordlist:
            dir_cmd += f" -w {shlex.quote(self.wordlist)}"
        self.sh(dir_cmd, needs=dir_needs, notify_as="DirSearch")
        if (out / "dirsearch.txt").exists():
            self.pending.append(("DirSearch", out / "dirsearch.txt"))

        section("Nmap", "open ports and services")
        self.sh(
            f"nmap {self.nmap_flags} {d} -oN {shlex.quote(str(out / 'nmap.txt'))}",
            needs=["nmap"], notify_as="Nmap",
        )
        if (out / "nmap.txt").exists():
            self.pending.append(("Nmap", out / "nmap.txt"))

        self.flush_notify()

    def vulnerabilities(self, domain, abort_on_dead=True):
        self.header("starting vulnerability scan", domain)
        out = self.workdir(domain, "vulnerabilities")
        url = "https://" + domain
        d = shlex.quote(domain)

        section("Missing headers", "security headers with shcheck")
        self.sh(
            f"python3 -I {shlex.quote(self.script('shcheck', 'shcheck.py'))} {shlex.quote(url)}",
            out / "headers.txt", needs=[self.script("shcheck", "shcheck.py")], notify_as="Missing headers",
        )

        section("Email spoofing", "SPF and DMARC records with mailspoof")
        self.sh(f"mailspoof -d {d}", out / "spoof.json", needs=["mailspoof"], notify_as="Email spoofing")

        section("Subdomain takeover", "dangling records with subjack")
        self.sh(f"subjack -d {d} -ssl -v", out / "takeover.txt", needs=["subjack"], notify_as="Subdomain takeover")

        section("CORS", "cors misconfigurations with corsy")
        self.sh(
            f"python3 -I {shlex.quote(self.script('Corsy', 'corsy.py'))} -u {shlex.quote(url)}",
            out / "cors.txt", needs=[self.script("Corsy", "corsy.py")], notify_as="CORS",
        )

        section("403 bypass", "endpoints returning 403 and bypass attempts")
        forbidden = out / "endpoints_403.txt"
        dir403 = f"dirsearch -u {shlex.quote(url)} --random-agent --include-status 403 --format plain -o {shlex.quote(str(forbidden))}"
        if self.wordlist:
            dir403 += f" -w {shlex.quote(self.wordlist)}"
        self.sh(dir403, needs=["dirsearch"])
        if not self.dry and forbidden.exists():
            self.sh(
                f"grep -oE 'https?://[^ ]+' {shlex.quote(str(forbidden))} | sort -u | while read -r u; do "
                f"python3 -I {shlex.quote(self.script('byp4xx', 'byp4xx.py'))} \"$u\"; done",
                out / "bypass403.txt", needs=[self.script("byp4xx", "byp4xx.py")], notify_as="403 bypass",
            )

        section("CSRF", "csrf misconfigurations with bolt")
        self.sh(
            f"python3 -I {shlex.quote(self.script('Bolt', 'bolt.py'))} -u {shlex.quote(url)} -l 2",
            out / "csrf.txt", needs=[self.script("Bolt", "bolt.py")], notify_as="CSRF",
        )

        section("Open redirect", "entry points and redirect tests")
        orurls = out / "or_urls.txt"
        self.sh(
            f"gau {d} | gf redirect 2>/dev/null | qsreplace | sort -u",
            orurls, needs=["gau", "gf", "qsreplace"],
        )
        if not self.dry and orurls.exists():
            self.sh(
                f"cat {shlex.quote(str(orurls))} | qsreplace 'https://example.org' | httpx -silent -status-code -location",
                out / "open_redirect.txt", needs=["httpx"], notify_as="Open redirect",
            )

        section("SSRF", "ssrf entry points against the collaborator")
        if self.collaborator:
            self.sh(
                f"gau {d} | grep '=' | qsreplace {shlex.quote(self.collaborator)} | httpx -silent",
                out / "ssrf.txt", needs=["gau", "qsreplace", "httpx"], notify_as="SSRF",
            )
        else:
            warn("burp_collaborator not set in config.ini, skipping SSRF")

        section("XSS", "reflected xss with dalfox")
        self.sh(
            f"gau {d} | gf xss 2>/dev/null | qsreplace FUZZ | dalfox pipe -o {shlex.quote(str(out / 'xss.txt'))}",
            needs=["gau", "gf", "qsreplace", "dalfox"],
        )
        if (out / "xss.txt").exists():
            self.pending.append(("XSS", out / "xss.txt"))

        section("SQLi", "sqli entry points with sqlmap")
        sqlin = out / "sqli_parameters.txt"
        self.sh(f"gau {d} | gf sqli 2>/dev/null | sort -u", sqlin, needs=["gau", "gf"])
        if not self.dry and sqlin.exists():
            self.sh(
                f"sqlmap -m {shlex.quote(str(sqlin))} --batch --random-agent --level 1",
                out / "sqli.txt", needs=["sqlmap"], notify_as="SQLi",
            )

        section("Nuclei", "known vulnerabilities and misconfigurations")
        self.sh(
            f"nuclei -u {d} -severity low,medium,high,critical -silent -o {shlex.quote(str(out / 'nuclei.txt'))}",
            needs=["nuclei"],
        )
        if (out / "nuclei.txt").exists():
            self.pending.append(("Nuclei", out / "nuclei.txt"))

        self.flush_notify()

    def massive(self, wildcard):
        info("starting massive vulnerability analysis")
        info(f"wildcard: {YELLOW}*.{wildcard}{RESET}")
        out = self.workdir(wildcard, "massive")
        subs = out / "subdomains.txt"
        w = shlex.quote(wildcard)
        if self.dry:
            self.sh(f"subfinder -silent -d {w} | anew {shlex.quote(str(subs))} | httpx -silent | nuclei -silent | notify")
            return
        try:
            while True:
                self.sh(
                    f"subfinder -silent -d {w} | anew {shlex.quote(str(subs))} | httpx -silent | nuclei -silent | notify",
                    needs=["subfinder", "anew", "httpx", "nuclei"],
                )
                info(f"waiting {self.massive_time}s for the next pass")
                time.sleep(self.massive_time)
        except KeyboardInterrupt:
            warn("massive scan stopped")

    def wildcard(self, wildcard):
        info("starting subdomain enumeration")
        info(f"wildcard: {YELLOW}*.{wildcard}{RESET}")
        out = self.workdir(wildcard, "subdomains")
        subs = out / "subdomains.txt"
        alive = out / "alive.txt"
        w = shlex.quote(wildcard)

        section("Subfinder", "passive subdomain enumeration")
        self.sh(f"subfinder -silent -d {w} -o {shlex.quote(str(subs))}", needs=["subfinder"])

        if self.dns_dict:
            section("Amass", "subdomain bruteforce")
            brute = out / "bruteforce.txt"
            self.sh(
                f"amass enum -d {w} -w {shlex.quote(self.dns_dict)} -o {shlex.quote(str(brute))}",
                needs=["amass"],
            )
            if not self.dry and brute.exists():
                merged = set()
                for fp in (subs, brute):
                    if fp.exists():
                        merged.update(fp.read_text(errors="replace").split())
                subs.write_text("\n".join(sorted(merged)) + "\n")

        section("Httpx", "checking which subdomains are alive")
        self.sh(f"httpx -l {shlex.quote(str(subs))} -silent -o {shlex.quote(str(alive))}", needs=["httpx"])

        if self.dry or not alive.exists():
            targets = []
        else:
            targets = sorted({re.sub(r"^https?://", "", u).strip("/") for u in alive.read_text(errors="replace").split() if u})
            (out / "alive_hosts.txt").write_text("\n".join(targets) + "\n")

        info(f"{len(targets)} live subdomains found")
        for sub in targets:
            if valid_domain(sub):
                self.full(sub, abort_on_dead=False)

    def full(self, domain, abort_on_dead=True):
        self.passive(domain, abort_on_dead)
        self.active(domain, abort_on_dead)
        self.vulnerabilities(domain, abort_on_dead)


def read_targets(args):
    targets = []
    if args.domain:
        targets.append(args.domain)
    if args.list:
        try:
            with open(args.list, encoding="utf-8") as fh:
                targets += [l.strip() for l in fh if l.strip() and not l.startswith("#")]
        except OSError as e:
            die(f"can't read {args.list}: {e.strerror}")
    return targets


def parse_args():
    p = argparse.ArgumentParser(
        prog="magicrecon",
        description="Fast, simple and effective recon and vulnerability scanning",
        formatter_class=lambda prog: argparse.HelpFormatter(prog, max_help_position=30),
    )
    p.add_argument("-d", "--domain", help="target domain")
    p.add_argument("-w", "--wildcard", help="wildcard domain, scans every subdomain found")
    p.add_argument("-l", "--list", help="file with one domain per line")

    mode = p.add_argument_group("modes")
    mode.add_argument("-a", "--all", action="store_true", help="full recon and vulnerability scan")
    mode.add_argument("-p", "--passive", action="store_true", help="passive recon only (footprinting)")
    mode.add_argument("-x", "--active", action="store_true", help="active recon only (fingerprinting)")
    mode.add_argument("-r", "--recon", action="store_true", help="passive and active recon")
    mode.add_argument("-v", "--vulnerabilities", action="store_true", help="vulnerability scan")
    mode.add_argument("-m", "--massive", action="store_true", help="massive scan, repeats every X seconds")

    p.add_argument("-n", "--notify", action="store_true", help="send results through notify")
    p.add_argument("-c", "--config", default="config.ini", help="config file (default config.ini)")
    p.add_argument("-D", "--dry-run", action="store_true", help="print commands without running them")
    p.add_argument("--check", action="store_true", help="check that the required tools are installed")
    p.add_argument("--version", action="version", version=f"magicRecon {__version__}")
    return p, p.parse_args()


def main():
    parser, args = parse_args()
    banner()

    cfg = load_config(os.path.expanduser(args.config))
    recon = Recon(cfg, args)

    if args.check:
        recon.check()
        return

    if not (args.domain or args.wildcard or args.list):
        parser.print_help()
        die("specify a target: -d domain, -w wildcard or -l list")

    for value in (args.domain, args.wildcard):
        if value and not valid_domain(value):
            die(f"invalid domain: {value}")

    try:
        if args.wildcard and not args.massive:
            recon.wildcard(args.wildcard)
            return
        if args.massive:
            if not args.wildcard:
                die("massive mode needs a wildcard (-w)")
            recon.massive(args.wildcard)
            return

        targets = read_targets(args)
        if not targets:
            die("no valid target found")

        for domain in targets:
            if not valid_domain(domain):
                warn(f"skipping invalid domain: {domain}")
                continue
            if args.all:
                recon.full(domain)
            elif args.recon:
                recon.passive(domain)
                recon.active(domain)
            else:
                if args.passive:
                    recon.passive(domain)
                if args.active:
                    recon.active(domain)
                if args.vulnerabilities:
                    recon.vulnerabilities(domain)
                if not (args.passive or args.active or args.vulnerabilities):
                    warn(f"no mode selected for {domain}, use -a, -p, -x, -r or -v")
    except KeyboardInterrupt:
        warn("interrupted")


if __name__ == "__main__":
    main()
