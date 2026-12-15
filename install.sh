#!/bin/bash
set -e

BOLD=$(tput bold 2>/dev/null || true)
YELLOW=$(tput setaf 3 2>/dev/null || true)
MAGENTA=$(tput setaf 5 2>/dev/null || true)
CYAN=$(tput setaf 6 2>/dev/null || true)
NORMAL=$(tput sgr0 2>/dev/null || true)

printf "${BOLD}${YELLOW}\n[*] MagicRecon installer\n\n${NORMAL}"

sudo apt-get -y update

printf "${BOLD}${MAGENTA}[*] Installing base packages\n${NORMAL}"
sudo apt-get install -y python3-pip python3-venv golang cargo git whois dnsutils \
  html2text whatweb theharvester nmap dirsearch sqlmap subjack figlet

printf "${BOLD}${MAGENTA}[*] Installing python tools\n${NORMAL}"
pip3 install --break-system-packages arjun mailspoof

cd "$HOME"
mkdir -p tools
cd tools

declare -A REPOS=(
  ["Asnlookup"]="https://github.com/yassineaboukir/Asnlookup"
  ["ssl-checker"]="https://github.com/narbehaj/ssl-checker"
  ["cloud_enum"]="https://github.com/initstring/cloud_enum"
  ["GitDorker"]="https://github.com/obheda12/GitDorker"
  ["robotScraper"]="https://github.com/robotshell/robotScraper"
  ["nuclei-templates"]="https://github.com/projectdiscovery/nuclei-templates"
  ["SecLists"]="https://github.com/danielmiessler/SecLists"
  ["Corsy"]="https://github.com/s0md3v/Corsy"
  ["SecretFinder"]="https://github.com/m4ll0k/SecretFinder"
  ["CMSeeK"]="https://github.com/Tuhinshubhra/CMSeeK"
  ["Bolt"]="https://github.com/s0md3v/Bolt"
  ["byp4xx"]="https://github.com/lobuhi/byp4xx"
  ["shcheck"]="https://github.com/santoru/shcheck"
  ["findomain"]="https://github.com/findomain/findomain"
  ["Gf-Patterns"]="https://github.com/1ndianl33t/Gf-Patterns"
)

for name in "${!REPOS[@]}"; do
  if [ -d "$name" ]; then
    printf "${CYAN}[+] Updating %s\n${NORMAL}" "$name"
    git -C "$name" pull --quiet || true
  else
    printf "${CYAN}[+] Cloning %s\n${NORMAL}" "$name"
    git clone --depth 1 "${REPOS[$name]}" "$name"
  fi
  if [ -f "$name/requirements.txt" ]; then
    pip3 install --break-system-packages -r "$name/requirements.txt" || true
  fi
done

printf "${CYAN}[+] Building findomain\n${NORMAL}"
( cd findomain && cargo build --release && sudo cp target/release/findomain /usr/local/bin/ )

printf "${BOLD}${MAGENTA}[*] Installing go tools\n${NORMAL}"
declare -a GO_TOOLS=(
  "github.com/owasp-amass/amass/v4/...@master"
  "github.com/michenriksen/aquatone@latest"
  "github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest"
  "github.com/hakluke/hakrawler@latest"
  "github.com/tomnomnom/anew@latest"
  "github.com/projectdiscovery/httpx/cmd/httpx@latest"
  "github.com/projectdiscovery/notify/cmd/notify@latest"
  "github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest"
  "github.com/lc/gau/v2/cmd/gau@latest"
  "github.com/tomnomnom/gf@latest"
  "github.com/tomnomnom/qsreplace@latest"
  "github.com/hahwul/dalfox/v2@latest"
  "github.com/tomnomnom/waybackurls@latest"
)

for tool in "${GO_TOOLS[@]}"; do
  base=$(basename "${tool%@*}")
  printf "${CYAN}[+] Installing %s\n${NORMAL}" "$base"
  go install "$tool" || true
  [ -f "$HOME/go/bin/$base" ] && sudo cp "$HOME/go/bin/$base" /usr/local/bin/
done

mkdir -p ~/.gf
cp -r Gf-Patterns/*.json ~/.gf 2>/dev/null || true
[ -d ~/go/pkg/mod/github.com/tomnomnom ] && find ~/go/pkg/mod/github.com/tomnomnom -name '*.json' -path '*gf*examples*' -exec cp {} ~/.gf \; 2>/dev/null || true

printf "${BOLD}${YELLOW}\n[*] Done. Edit config.ini before running magicrecon.py\n${NORMAL}"
