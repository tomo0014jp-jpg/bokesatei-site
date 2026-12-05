#!/usr/bin/env python3
"""docs/r/*/index.html から お題一覧 docs/odai/index.html を生成する(GitHub Actions から実行)。

- 発表済みページ(番付あり or 挑戦者ゼロ)だけを載せる。プレースホルダ/審査中は載せない。
- 取り出したテキストは必ず html.escape し直してから埋め込む(元HTMLは信用しない)。
- 出力が前回と同じなら書き換えない(無駄コミット防止)。
"""
import html
import json
import os
import re
import sys
from html.parser import HTMLParser

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs')
SITE = 'https://bokesatei.com'
DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
FONT_CSS = ('https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;700'
            '&amp;family=Noto+Serif+JP:wght@500;700&amp;display=swap')


class PageParser(HTMLParser):
    """お題(h1.odai)と1位(最初の li.rk)だけ拾う小さなパーサ。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # 開いている要素の class
        self.capture = None      # 今テキストを集めている欄
        self.odai = ''
        self.top = {}
        self.in_first_rk = False
        self.rk_seen = 0
        self.zero = False

    def handle_starttag(self, tag, attrs):
        cls = dict(attrs).get('class', '') or ''
        if tag == 'li' and 'rk' in cls.split():
            self.rk_seen += 1
            self.in_first_rk = self.rk_seen == 1
        field = None
        if tag == 'h1' and 'odai' in cls.split():
            field = 'odai'
        elif self.in_first_rk:
            for name in ('rank', 'nick', 'score', 'rtitle', 'text'):
                if name in cls.split():
                    field = name
        self.stack.append((tag, field))
        if field:
            self.capture = field

    def handle_endtag(self, tag):
        while self.stack:
            t, field = self.stack.pop()
            if field and self.capture == field:
                self.capture = None
            if t == tag:
                break
        if tag == 'li' and self.in_first_rk:
            self.in_first_rk = False

    def handle_data(self, data):
        if '挑戦者ゼロ' in data:
            self.zero = True
        if not self.capture:
            return
        if self.capture == 'odai':
            self.odai += data
        else:
            self.top[self.capture] = self.top.get(self.capture, '') + data


def collect():
    rdir = os.path.join(ROOT, 'r')
    items = []
    for d in sorted(os.listdir(rdir), reverse=True):
        path = os.path.join(rdir, d, 'index.html')
        if not DATE_RE.match(d) or not os.path.isfile(path):
            continue
        with open(path, encoding='utf-8') as f:
            p = PageParser()
            p.feed(f.read())
        odai = ' '.join(p.odai.split())
        has_top = bool(p.top.get('nick') or p.top.get('text'))
        if not odai or not (has_top or p.zero):
            continue  # プレースホルダ/審査中/想定外の形は載せない
        top = None
        if has_top:
            m = re.search(r'\d+', p.top.get('score', ''))
            top = {
                'nick': ' '.join(p.top.get('nick', '').split()),
                'score': int(m.group()) if m else None,
                'title': ' '.join(p.top.get('rtitle', '').split()),
                'text': ' '.join(p.top.get('text', '').split()),
            }
        items.append({'date': d, 'odai': odai, 'top': top})
    return items


CSS = """
:root{--ink:#14110f;--ink2:#1c1815;--paper:#ece3d3;--sumi:#d8cbb3;--shu:#c0392b;--shu-l:#e0503f;--gold:#cda349;--muted:#a49a8a;--line:rgba(216,203,179,.16);--mincho:"Hiragino Mincho ProN","Yu Mincho","YuMincho","Noto Serif JP",serif}
*{box-sizing:border-box}html,body{margin:0;padding:0}
body{background:var(--ink);color:var(--paper);font-family:"Noto Sans JP","Hiragino Kaku Gothic ProN","Yu Gothic",sans-serif;-webkit-font-smoothing:antialiased;line-height:1.8}
a{color:var(--gold);text-decoration:none}
.wrap{max-width:680px;margin:0 auto;padding:0 20px}
.home{position:fixed;top:10px;left:10px;z-index:50;padding:7px 12px;font-size:12px;letter-spacing:.05em;line-height:1;color:var(--sumi);background:rgba(20,17,15,.72);border:1px solid rgba(216,203,179,.22);border-radius:999px}
header{text-align:center;padding:56px 0 28px;border-bottom:1px solid var(--line)}
.brand{font-family:var(--mincho);font-size:15px;letter-spacing:.14em;color:var(--muted)}.brand .shu{color:var(--shu-l)}
h1{font-family:var(--mincho);font-size:28px;letter-spacing:.08em;margin:10px 0 12px}
.lead{color:var(--sumi);font-size:14px;margin:0 auto;max-width:34em}
.count{color:var(--muted);font-size:13px;margin-top:10px}
h2{font-family:var(--mincho);font-size:18px;letter-spacing:.08em;margin:36px 0 12px;padding-bottom:6px;border-bottom:1px solid var(--line)}
ol{list-style:none;margin:0;padding:0}
li{padding:14px 0;border-bottom:1px solid var(--line)}
.d{color:var(--muted);font-size:12px;letter-spacing:.1em}
.o{display:block;font-family:var(--mincho);font-size:17px;font-weight:700;color:var(--paper);margin:2px 0 4px;word-break:break-word}
.o:hover{color:var(--gold)}
.t{font-size:13px;color:var(--sumi);word-break:break-word}
.t .s{color:var(--gold);margin-right:6px}
.z{font-size:12px;color:var(--muted)}
.nw{white-space:nowrap}
.cta{display:inline-block;margin:36px 0 0;padding:14px 30px;background:var(--shu);color:#fff;border-radius:10px;font-family:var(--mincho);font-size:17px;font-weight:700;letter-spacing:.08em}
footer{text-align:center;padding:34px 0 48px;color:var(--muted);font-size:12px;letter-spacing:.08em}
footer a{color:var(--muted)}
""".strip()


def render(items):
    e = html.escape
    ranked = sum(1 for it in items if it['top'])
    newest = items[0]['date'] if items else ''
    oldest = items[-1]['date'] if items else ''
    desc = ('AIボケ査定で出題された大喜利のお題 全%d題の一覧。毎日12:00に一題、毒舌AI査定人「辛口の銀次」が採点した'
            '1位のボケと点数つき。' % len(items))
    ld = {
        '@context': 'https://schema.org',
        '@type': 'CollectionPage',
        'name': '大喜利お題一覧｜AIボケ査定',
        'url': SITE + '/odai/',
        'description': desc,
        'isPartOf': {'@type': 'WebSite', 'name': 'AIボケ査定', 'url': SITE + '/'},
        'mainEntity': {
            '@type': 'ItemList',
            'numberOfItems': len(items),
            'itemListElement': [
                {'@type': 'ListItem', 'position': i + 1, 'url': '%s/r/%s/' % (SITE, it['date']), 'name': it['odai']}
                for i, it in enumerate(items)
            ],
        },
    }
    # JSON-LD は </script> で閉じられないよう < をエスケープ
    ld_json = json.dumps(ld, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')

    out = []
    month = None
    for it in items:
        m = it['date'][:7]
        if m != month:
            if month is not None:
                out.append('</ol>')
            y, mo = m.split('-')
            out.append('<h2 id="m%s">%s年%d月</h2>' % (e(m), e(y), int(mo)))
            out.append('<ol>')
            month = m
        url = '/r/%s/' % e(it['date'])
        line = ['<li><div class="d">%s</div>' % e(it['date']),
                '<a class="o" href="%s">%s</a>' % (url, e(it['odai']))]
        t = it['top']
        if t:
            score = '%d点' % t['score'] if t['score'] is not None else ''
            title = '「%s」' % e(t['title']) if t['title'] else ''
            line.append('<div class="t"><span class="s">1位 %s%s</span>%s：%s</div>'
                        % (e(score), title, e(t['nick']), e(t['text'])))
        else:
            line.append('<div class="z">挑戦者ゼロ</div>')
        line.append('</li>')
        out.append(''.join(line))
    if month is not None:
        out.append('</ol>')

    return '\n'.join([
        '<!doctype html>',
        '<html lang="ja"><head>',
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<title>大喜利お題一覧（全%d題）｜AIボケ査定</title>' % len(items),
        '<meta name="description" content="%s">' % e(desc),
        '<link rel="canonical" href="%s/odai/">' % SITE,
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
        '<meta property="og:type" content="website">',
        '<meta property="og:title" content="大喜利お題一覧｜AIボケ査定">',
        '<meta property="og:description" content="%s">' % e(desc),
        '<meta property="og:image" content="%s/assets/ogp.png">' % SITE,
        '<meta property="og:url" content="%s/odai/">' % SITE,
        '<meta name="twitter:card" content="summary_large_image">',
        '<link rel="preconnect" href="https://fonts.googleapis.com">',
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
        # フォントは描画を止めない読み込み(SPEC 6.2/D21)
        '<link rel="stylesheet" href="%s" media="print" onload="this.media=\'all\'">' % FONT_CSS,
        '<noscript><link rel="stylesheet" href="%s"></noscript>' % FONT_CSS,
        '<script type="application/ld+json">%s</script>' % ld_json,
        '<style>%s</style>' % CSS,
        '</head><body>',
        '<a class="home" href="/" aria-label="トップページへ戻る">⌂ トップ</a>',
        '<main class="wrap">',
        '<header>',
        '<div class="brand">AI<span class="shu">ボケ</span>査定</div>',
        '<h1>大喜利お題 一覧</h1>',
        '<p class="lead">毎日12:00に出題した大喜利のお題と、辛口の銀次が採点した1位のボケ。お題をクリックすると、その日の番付と全講評が読めるよ。</p>',
        '<p class="count">全%d題（うち番付あり%d題）<br><span class="nw">%s 〜 %s</span></p>' % (len(items), ranked, e(oldest), e(newest)),
        '</header>',
        '\n'.join(out),
        '<div style="text-align:center"><a class="cta" href="/play/">今日のお題に挑戦 →</a></div>',
        '<footer>AIボケ査定 / bokesatei.com<br><a href="/">トップ</a> ・ <a href="/sponsor/">広告掲載</a> ・ <a href="/about/">運営者情報</a> ・ <a href="/terms/">利用規約</a> ・ <a href="/privacy/">プライバシーポリシー</a></footer>',
        '</main>',
        '</body></html>',
        '',
    ])


def main():
    items = collect()
    if not items:
        print('archive: 対象ページなし。書き換えない', file=sys.stderr)
        return
    page = render(items)
    out_dir = os.path.join(ROOT, 'odai')
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, 'index.html')
    old = open(out, encoding='utf-8').read() if os.path.exists(out) else None
    if old != page:
        with open(out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(page)
    print('archive: %d 題(番付あり %d)' % (len(items), sum(1 for it in items if it['top'])))


if __name__ == '__main__':
    main()
