#!/usr/bin/env bash
# NEWSラジオを GitHub Pages へ公開する.
# 使い方: ./publish.sh <user> <repo>
# 例:     ./publish.sh someuser news-radio
#
# 重要: MP3を通常のgit履歴に積むと、古い回を消しても履歴に残り続け、
# 約240回 (4.1MB x 240 ≒ 1GB) でリポジトリが肥大化する.
# そのため毎回「履歴なしの単一コミット」を作って force push する.
# これで保持期間 (例: 直近90日) の分だけが常にリポジトリサイズになる.
set -euo pipefail

USER_NAME="${1:?usage: publish.sh <user> <repo>}"
REPO="${2:?usage: publish.sh <user> <repo>}"
HERE="$(cd "$(dirname "$0")" && pwd)"
BASE_URL="https://${USER_NAME}.github.io/${REPO}"

python3 "$HERE/build_feed.py" --base-url "$BASE_URL"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cp -a "$HERE"/. "$TMP"/
rm -rf "$TMP/.git"
cd "$TMP"
git init -q -b main
git add -A
git -c user.name="Mai" -c user.email="mai@localhost" commit -q -m "NEWS radio $(date +%F)"
git remote add origin "https://github.com/${USER_NAME}/${REPO}.git"
git push -f origin main
echo "published: ${BASE_URL}/ (general), ${BASE_URL}/it/podcast.xml, ${BASE_URL}/game/podcast.xml"
