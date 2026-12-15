#!/bin/bash
set -u

BOLD=$(tput bold 2>/dev/null || true)
YELLOW=$(tput setaf 3 2>/dev/null || true)
GREEN=$(tput setaf 2 2>/dev/null || true)
RED=$(tput setaf 1 2>/dev/null || true)
MAGENTA=$(tput setaf 5 2>/dev/null || true)
CYAN=$(tput setaf 6 2>/dev/null || true)
NORMAL=$(tput sgr0 2>/dev/null || true)

TOOLS_DIR="$HOME/tools"
FAILED=()

say()  { printf "${BOLD}${MAGENTA}[*] %s${NORMAL}\n" "$1"; }
step() { printf "${CYAN}[+] %s${NORMAL}\n" "$1"; }
bad()  { printf "${RED}[x] %s${NORMAL}\n" "$1"; FAILED+=("$1"); }

need() {
  if ! command -v "$1" >/dev/null 2>&1; then
    bad "prerequisite missing: $1 ($2)"
    return 1
  fi
}

add_path() {
  local line="$1"
  grep -qsF "$line" "$HOME/.bashrc" || echo "$line" >> "$HOME/.bashrc"
}

printf "${BOLD}${YELLOW}\n[*] MagicRecon installer\n\n${NORMAL}"

need git "sudo apt-get install -y git" || exit 1

say "Updating apt and installing base packages"
sudo apt-get -y update
sudo apt-get install -y python3-pip python3-venv golang cargo git whois dnsutils \
  html2text whatweb theharvester nmap dirsearch sqlmap subjack figlet || bad "some apt packages failed"

need go "sudo apt-get install -y golang"
need cargo "sudo apt-get install -y cargo"
need pip3 "sudo apt-get install -y python3-pip"

export GOBIN="$HOME/go/bin"
export PATH="$PATH:$GOBIN:$HOME/.cargo/bin"
add_path 'export PATH="$PATH:$HOME/go/bin:$HOME/.cargo/bin"'

say "Installing python tools"
pip3 install --break-system-packages arjun mailspoof || bad "pip tools failed"
if [ -f requirements.txt ]; then
  pip3 install --break-system-packages -r requirements.txt || true
fi

mkdir -p "$TOOLS_DIR"
cd "$TOOLS_DIR"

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

say "Cloning repositories into $TOOLS_DIR"
for name in "${!REPOS[@]}"; do
  if [ -d "$name/.git" ]; then
    step "Updating $name"
    git -C "$name" pull --quiet || true
  else
    step "Cloning $name"
    git clone --depth 1 "${REPOS[$name]}" "$name" || bad "clone failed: $name"
  fi
  if [ -f "$name/requirements.txt" ]; then
    pip3 install --break-system-packages -r "$name/requirements.txt" || bad "deps failed: $name"
  fi
done

if [ -d findomain ]; then
  step "Building findomain"
  ( cd findomain && cargo build --release && sudo cp target/release/findomain /usr/local/bin/ ) || bad "findomain build failed"
fi

say "Installing Go tools"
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
  step "Installing $base"
  if go install "$tool"; then
    [ -f "$GOBIN/$base" ] && sudo cp "$GOBIN/$base" /usr/local/bin/
  else
    bad "go install failed: $base"
  fi
done

step "Installing gf patterns"
mkdir -p "$HOME/.gf"
cp -r Gf-Patterns/*.json "$HOME/.gf" 2>/dev/null || true
find "$HOME/go/pkg/mod/github.com/tomnomnom" -path '*gf*examples*' -name '*.json' -exec cp {} "$HOME/.gf" \; 2>/dev/null || true

printf "\n"
if [ ${#FAILED[@]} -eq 0 ]; then
  printf "${BOLD}${GREEN}[*] Installation finished with no errors${NORMAL}\n"
else
  printf "${BOLD}${YELLOW}[*] Installation finished with %s issue(s):${NORMAL}\n" "${#FAILED[@]}"
  for f in "${FAILED[@]}"; do printf "    ${RED}- %s${NORMAL}\n" "$f"; done
fi

printf "\n${BOLD}${YELLOW}[*] Open a new shell (or 'source ~/.bashrc'), edit config.ini, then run:${NORMAL}\n"
printf "    python3 magicrecon.py --check\n\n"
