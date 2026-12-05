#!/usr/bin/env bash
# docs/ から sitemap.xml を生成する(GitHub Actions から実行)。
# 対象: トップ・/sponsor/・/about/・/terms/・/privacy/・お題一覧 /odai/・発表ページ /r/YYYY-MM-DD/(noindex のページ=プレースホルダ/審査中は除外)。
# lastmod は各HTMLの最終コミット日時(内容が変わらない限り sitemap も変わらない)。
set -euo pipefail
cd "$(dirname "$0")/.."
SITE=https://bokesatei.com
OUT=docs/sitemap.xml

lastmod() { git log -1 --format=%cI -- "$1"; }

entry() { # $1=URL $2=file
  local m; m=$(lastmod "$2")
  printf '  <url><loc>%s</loc>%s</url>\n' "$1" "${m:+<lastmod>$m</lastmod>}"
}

{
  echo '<?xml version="1.0" encoding="UTF-8"?>'
  echo '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
  entry "$SITE/" docs/index.html
  entry "$SITE/sponsor/" docs/sponsor/index.html
  for p in about terms privacy; do entry "$SITE/$p/" "docs/$p/index.html"; done
  # お題一覧は発表のたびに作り直されるので、発表ページ群の最終更新日を使う
  m=$(git log -1 --format=%cI -- docs/r)
  printf '  <url><loc>%s</loc>%s</url>\n' "$SITE/odai/" "${m:+<lastmod>$m</lastmod>}"
  for f in $(ls -d docs/r/*/index.html | sort -r); do
    grep -q 'name="robots" content="noindex' "$f" && continue
    d=$(basename "$(dirname "$f")")
    entry "$SITE/r/$d/" "$f"
  done
  echo '</urlset>'
} > "$OUT.tmp"
mv "$OUT.tmp" "$OUT"
echo "sitemap: $(grep -c '<url>' "$OUT") URLs"
