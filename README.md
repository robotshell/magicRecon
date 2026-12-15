<h1 align="center">
  <br>
  <a href="https://github.com/robotshell/magicRecon"><img src="magicrecon.png" alt="magicRecon" style="width:100%"></a>
  <br>
  MagicRecon: Fast, simple and effective
  <br>
</h1>

<p align="center">
  <a href="https://github.com/robotshell/magicRecon/releases">
    <img src="https://img.shields.io/github/v/release/robotshell/magicrecon?include_prereleases">
  </a>
  <a href="https://www.gnu.org/licenses/gpl-3.0.en.html">
    <img src="https://img.shields.io/github/license/robotshell/magicrecon">
  </a>
  <a href="https://github.com/robotshell/magicRecon/issues?q=is%3Aissue+is%3Aclosed">
    <img src="https://img.shields.io/github/issues-closed/robotshell/magicrecon">
  </a>
  <a href="https://github.com/robotshell/magicRecon/commits/master">
    <img src="https://img.shields.io/github/last-commit/robotshell/magicrecon">
  </a>
</p>

> [!IMPORTANT]
> **MagicRecon 4.0 is here.** After 5 years, the tool has been fully rewritten from the original shell script to Python and brought up to date: modern tool versions, input validation, dependency checks, a dry-run mode and a single config file. The workflow stays the same, everything under the hood is new. Thanks to everyone who used it, reported issues and contributed over these years.

**MagicRecon** is a recon and vulnerability scanning orchestrator for Bug Bounty hunters and penetration testers.

It drives the best tools of the ecosystem through a single interface, runs passive recon, active recon and vulnerability scanning against one target or thousands, and saves everything in an organized directory tree.

MagicRecon is now a **Python** tool: input validation, dependency checks, a dry-run mode and a clean config file, keeping the same workflow that made the shell version useful

---

## 🚀 Features

- Three phases that run on their own or together:
  - **Footprinting** → whois, DNS, ASN, WhatWeb, SSL, screenshots, theHarvester, cloud buckets, GitHub dorks
  - **Fingerprinting** → robots.txt and sitemaps, URL and parameter discovery, secrets in JS, dirsearch, nmap
  - **Vulnerabilities** → missing headers, email spoofing, subdomain takeover, CORS, 403 bypass, CSRF, open redirect, SSRF, XSS, SQLi and nuclei
- Single domain, domain list or full wildcard with subdomain enumeration
- Massive mode: continuous subfinder + httpx + nuclei with notifications every X seconds
- Results saved per target in organized folders
- Notifications through Discord, Telegram or Slack with notify
- Domain validation before anything reaches a shell
- Dependency check that skips a step cleanly when a tool is missing, instead of failing
- Dry-run mode to print every command without touching the target or the disk
- Single config.ini for paths, wordlists, keys and options

---

## 🧠 Why an orchestrator?

A real recon workflow means chaining dozens of tools, each with its own flags, output format and quirks, and doing it the same way every time across every target.

Doing that by hand is slow and easy to get wrong. A step gets skipped, an output is overwritten, a tool crashes halfway and takes the rest of the run with it.

MagicRecon keeps the workflow in one place:

- Same phases, same order, same output layout on every target

- A missing or broken tool is skipped with a warning, the run keeps going

- Every result lands in its own file, ready to feed into the next tool

- One config file instead of editing the script
---

## 📦 Installation

```bash
git clone https://github.com/robotshell/magicRecon
cd magicRecon
chmod +x install.sh
./install.sh
```

Python 3.9 or newer is required. The installer:

- Checks the prerequisites (git, go, cargo, pip) before starting

- Pulls every dependency into `~/tools`, updating repos that are already cloned

- Adds the Go and cargo bin directories to your `PATH`

- Keeps going when a single tool fails and prints a summary of what didn't install at the end

After it finishes, open a new shell (or `source ~/.bashrc`) so the new `PATH` takes effect.

## ⚙️ Configuration
Open `config.ini` and set your own values:

```ini
[paths]
tools_dir = ~/tools

[wordlists]
dns_dictionary = /path/to/dns-wordlist.txt
dictionary = /path/to/content-wordlist.txt

[keys]
github_token = your_github_token
burp_collaborator = your_collaborator_link

[options]
aquatone_timeout = 50000
massive_time = 3600
exclude_status = 404,403,401,503
nmap_flags = -p- --open -T4 -n
threads = 50
```

Steps that need a key or a wordlist (GitHub dorks, SSRF, Amass bruteforce) are skipped with a warning when the value is empty, so you can start without filling everything in.

## ✅ Check your setup
Before the first scan, verify every tool is in place:

```bash
python3 magicrecon.py --check
```

It lists each required binary and external script as `ok` or `missing`, shows which config values are set, and tells you how many dependencies are still missing. A step whose tool is missing is skipped at runtime, so the scan never dies halfway, but `--check` lets you see the gaps up front.

## 🛠️ Usage
```
python3 magicrecon.py [target] [mode] [options]

Target:
  -d, --domain DOMAIN     target domain
  -w, --wildcard DOMAIN   wildcard domain, scans every subdomain found
  -l, --list FILE         file with one domain per line

Modes:
  -a, --all               full recon and vulnerability scan
  -p, --passive           passive recon only (footprinting)
  -x, --active            active recon only (fingerprinting)
  -r, --recon             passive and active recon
  -v, --vulnerabilities   vulnerability scan
  -m, --massive           massive scan, repeats every X seconds

Options:
  -n, --notify            send results through notify
  -c, --config FILE       config file (default config.ini)
  -D, --dry-run           print commands without running them
  --check                 check that the required tools are installed
  --version               show version
```

## 🔍 Examples
Full scan of a single domain
```bash
python3 magicrecon.py -d target.com -a
```

Passive recon on a list of domains, with notifications
```bash
python3 magicrecon.py -l domains.txt -p -n
```

Active recon on a single domain
```bash
python3 magicrecon.py -d target.com -x
```

Recon and vulnerability scan
```bash
python3 magicrecon.py -d target.com -r -v
```

Full scan of every subdomain of a wildcard
```bash
python3 magicrecon.py -w target.com
```

Massive continuous scan of a wildcard
```bash
python3 magicrecon.py -w target.com -m
```

See exactly what would run, without launching anything
```bash
python3 magicrecon.py -d target.com -a -D
```

## 📂 Output
Results are saved under `targets/`:

```
targets/
└── target.com/
    ├── footprinting/
    │   ├── whois.txt
    │   ├── dns.txt
    │   ├── asn.txt
    │   └── ...
    ├── fingerprinting/
    │   ├── robots.txt
    │   ├── paths.txt
    │   ├── nmap.txt
    │   └── ...
    └── vulnerabilities/
        ├── headers.txt
        ├── nuclei.txt
        └── ...
```

## 📐 Run Logic
A phase folder is rebuilt on each run, so results are always from the latest scan.

A step runs when:

- Its tool is installed and, for external scripts, present in the tools directory

- Its required key or wordlist is set in config.ini

A step is skipped, with a warning, when a tool or a required value is missing, and the rest of the scan continues.

## ✅ To do
- [x] Rewrite in Python
- [x] Dependency checks (--check), preflight and dry-run mode
- [x] Hardened installer with prerequisite checks and PATH setup
- [x] Integrate robotScraper with sitemap support
- [ ] Save results as HTML/JSON reports
- [ ] Check if found emails are leaked
- [ ] Add more vulnerability checks

## 🤝 Contribution & License
You can contribute by reporting bugs, opening pull requests, suggesting ideas or spreading the word.

**MagicRecon** is licensed under the [GPL-3.0 License](https://github.com/robotshell/magicRecon/blob/master/LICENSE).

## 🙏 Special thanks
* [@TomNomNom](https://github.com/tomnomnom)
* [@pdiscoveryio](https://github.com/projectdiscovery)
* [@s0md3v](https://github.com/s0md3v)
* [@KingOfBugbounty](https://github.com/KingOfBugbounty)
* Every author of the tools MagicRecon relies on

## 🛡️ Responsible Usage

This tool is intended for:
- Authorized security testing.
- Bug bounty programs within scope.
- Research environments.

Important: MagicRecon can launch a large number of requests and active scans against a target. Do not use it on systems you are not authorized to test, and always respect the rate limits and scope of each program.
