#!/usr/bin/env bash
# Install or update the Kalpa company brain on the SECOND Oracle server (the n8n box). Idempotent.
# Run by .github/workflows/brain.yml:  sudo bash install.sh   (files next to this script)
# Python 3 standard library only: nothing is downloaded. Opens no port. Refuses the gold-bot server.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"; cd "$DIR"
U="${SUDO_USER:-ubuntu}"
if pgrep -f terminal64.exe >/dev/null 2>&1 || [ -d "/home/$U/.wine" ] || [ -e /usr/local/bin/kalpa-kill ]; then
  echo "STOP: this looks like the gold-bot server (MT5/wine found). Nothing changed."; exit 3
fi
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { echo "needs Python 3.10+"; exit 1; }

echo "1/4 user and folders"
id kalpabrain >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin kalpabrain
install -d -m 755 /opt/kalpa-brain
install -d -o kalpabrain -g kalpabrain -m 700 /var/lib/kalpa-brain
install -d -m 700 /etc/kalpa
[ -f /etc/kalpa/brain.env ] || { umask 077; : > /etc/kalpa/brain.env; }
chmod 600 /etc/kalpa/brain.env

echo "2/4 code"
install -m 644 brain.py work.py ask.py pick.py guards.py confirm.py record_ask.py util.py models.py llm_errors.py knowledge.py talk.py notion.py answers.py emb.py council.py serve.py company.py agent_cards.py money_note.py job_check.py jobs_watch.py shared_quota.py record.py merge_card.py private.py resources.py team_check.py feeds.py config.json /opt/kalpa-brain/   # one job per file
rm -rf /opt/kalpa-brain/serverless && mkdir -p /opt/kalpa-brain/serverless   # Telegram Serverless front sources (sent to Telegram by sync)
[ -d serverless/tgcloud ] && cp -R serverless/tgcloud /opt/kalpa-brain/serverless/ && chmod -R a+rX /opt/kalpa-brain/serverless
python3 -m py_compile /opt/kalpa-brain/brain.py /opt/kalpa-brain/work.py /opt/kalpa-brain/ask.py /opt/kalpa-brain/pick.py /opt/kalpa-brain/guards.py /opt/kalpa-brain/confirm.py /opt/kalpa-brain/record_ask.py /opt/kalpa-brain/util.py /opt/kalpa-brain/models.py /opt/kalpa-brain/llm_errors.py /opt/kalpa-brain/knowledge.py /opt/kalpa-brain/talk.py /opt/kalpa-brain/notion.py /opt/kalpa-brain/answers.py /opt/kalpa-brain/emb.py /opt/kalpa-brain/council.py /opt/kalpa-brain/serve.py /opt/kalpa-brain/company.py /opt/kalpa-brain/agent_cards.py /opt/kalpa-brain/money_note.py /opt/kalpa-brain/job_check.py /opt/kalpa-brain/jobs_watch.py /opt/kalpa-brain/shared_quota.py /opt/kalpa-brain/record.py /opt/kalpa-brain/merge_card.py /opt/kalpa-brain/private.py /opt/kalpa-brain/resources.py /opt/kalpa-brain/team_check.py /opt/kalpa-brain/feeds.py

echo "3/4 config check"
(cd /opt/kalpa-brain && python3 -c "import brain, json; c=brain.load_config(); print('config ok:', len(c['dispatch_allow']), 'menu jobs')")

echo "4/4 service"
install -m 644 kalpa-brain.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable kalpa-brain.service >/dev/null
systemctl restart kalpa-brain.service
sleep 5
echo "service: $(systemctl is-active kalpa-brain.service); RAM $(free -m | awk '/Mem:/{print $2}') MB total, $(free -m | awk '/Mem:/{print $7}') MB free"
[ -s /etc/kalpa/gh_token ] && echo "GitHub token: present" || echo "GitHub token: MISSING (heal/plan cannot read or start jobs)"
for k in TGCLOUD_TOKEN NOTION_TOKEN TELEGRAM_BOT_TOKEN CEO_CHAT_ID GROQ_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY ZAI_API_KEY CLOUDFLARE_API_TOKEN KL_LOCAL_URL; do
  grep -q "^$k=." /etc/kalpa/brain.env && echo "$k: present" || echo "$k: missing"
done
