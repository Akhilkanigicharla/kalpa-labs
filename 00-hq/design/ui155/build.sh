#!/bin/bash
# Build the pages of the named products inside one checkout, ready for ui155.py. A build that fails is said, and the product is then
# "not built, not scored"; its own workflow is what fails on a broken build.   build.sh <checkout> <product id>...
cd "$1" || exit 1; shift
try() { echo "== $1"; bash -c "$2" >/tmp/ui155-build.log 2>&1 || { echo "::warning::$1 did not build"; tail -5 /tmp/ui155-build.log; }; }
for id in "$@"; do case $id in
  botbhai) try BotBhai "cd 01-botbhai/botbhai && python3 build.py salon" ;;
  tracker) try "Study tracker" "cd 03-kits/tracker-app && python3 build.py --only ssc-cgl --out ../../_build/trk" ;;
  tablifeboat) try "Tab Lifeboat" "cd 04-extensions/src && npm ci --no-audit --no-fund && npm run build" ;;
  chats) try SearchMyAIChats "cd 04-extensions/chat-vault && ONNXRUNTIME_NODE_INSTALL=skip npm ci --no-audit --no-fund && npm run build" ;;
  ledger) try "Ledger Peaks" "python3 06-finops/site/build.py" ;;
esac; done
exit 0
