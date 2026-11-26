#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI仕事術ラボ 静的サイトビルダー

../files/articles/ 配下のMarkdown記事（frontmatter付き）から、
依存ライブラリなしで静的HTML一式をこのディレクトリに生成する。

使い方: python3 build.py
生成物: index.html / articles/*.html / about.html / privacy.html /
        contact.html / 404.html（CSSは各ページに埋め込み、外部依存なし）

注意（公開前の判断ポイント）:
- 記事末尾の内部メモ（note/Kindle展開メモ）は公開ページに含めない。
  対象は次の2パターンのみで、本文の他の部分は一切変更しない。
  (A) 末尾の「---」の後に続く「note有料版：」「Kindle版：」で始まる行
  (B) 「展開メモ」を含む見出しから記事末尾までのセクション
  含めたい場合は STRIP_INTERNAL_MEMO = False にする。
- カテゴリはfrontmatterに無いため、サイト設計プランの5カテゴリへ
  CATEGORY_MAP で割り当てている。
- 日付はfrontmatterの date を使用。無い記事（07〜09）は日付を表示しない。
"""
import html
import os
import re
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARTICLES_SRC = os.path.normpath(os.path.join(BASE_DIR, "..", "files", "articles"))
ARTICLES_OUT = os.path.join(BASE_DIR, "articles")

SITE_NAME = "AI仕事術ラボ"
SITE_TAGLINE = "生成AI・SaaSの「使い方・選び方・トラブル解決」を、仕事の業務タスク別に解説する実務ブログ"
STRIP_INTERNAL_MEMO = True

# サイト設計プランの5カテゴリ（表示順）
CATEGORIES = [
    "入門・選び方",
    "業務タスク別活用",
    "ツール別ガイド",
    "トラブル解決",
    "画像・動画・制作",
]
CATEGORY_MAP = {
    "ai-tool-selection": "入門・選び方",
    "chatgpt-beginner-guide": "ツール別ガイド",
    "ai-email-reply-prompts": "業務タスク別活用",
    "ai-meeting-minutes": "業務タスク別活用",
    "chatgpt-plans-pricing": "ツール別ガイド",
    "chatgpt-login-troubleshooting": "トラブル解決",
    "claude-long-text-guide": "ツール別ガイド",
    "gemini-google-docs-guide": "ツール別ガイド",
    "perplexity-research-guide": "ツール別ガイド",
    "ai-excel-efficiency": "業務タスク別活用",
    "ai-slides-documents": "業務タスク別活用",
    "notion-ai-task-management": "ツール別ガイド",
    "chatgpt-pdf-summary": "業務タスク別活用",
    "microsoft-365-copilot-guide": "ツール別ガイド",
    "ai-english-email-translation": "業務タスク別活用",
    "chatgpt-data-analysis": "業務タスク別活用",
    "ai-image-commercial-use": "画像・動画・制作",
    "chatgpt-gpts-guide": "ツール別ガイド",
}

CSS = """
:root{--fg:#1f2430;--muted:#5b6472;--accent:#0b5cad;--accent2:#eef4fb;--line:#d9dee7;--code:#f4f5f7}
*{box-sizing:border-box}
body{margin:0;color:var(--fg);background:#fff;font-family:"Hiragino Kaku Gothic ProN","Hiragino Sans","Noto Sans JP","Yu Gothic",Meiryo,sans-serif;line-height:1.85;font-size:16px}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.site-header{border-bottom:1px solid var(--line);background:#fff}
.site-header .inner{max-width:880px;margin:0 auto;padding:18px 16px 10px}
.site-name{font-size:26px;font-weight:700;color:var(--fg)}
.site-tagline{color:var(--muted);font-size:13px;margin-top:2px}
.site-nav{max-width:880px;margin:0 auto;padding:0 16px 12px;display:flex;flex-wrap:wrap;gap:6px 16px;font-size:14px}
main{max-width:880px;margin:0 auto;padding:24px 16px 40px}
.site-footer{border-top:1px solid var(--line);background:#fafbfc}
.site-footer .inner{max-width:880px;margin:0 auto;padding:18px 16px 26px;color:var(--muted);font-size:13px}
.site-footer nav{display:flex;flex-wrap:wrap;gap:6px 16px;margin-bottom:8px}
h1{font-size:27px;line-height:1.45;margin:0 0 14px}
h2{font-size:21px;line-height:1.5;margin:34px 0 10px;padding-left:10px;border-left:4px solid var(--accent)}
h3{font-size:18px;margin:26px 0 8px}
p{margin:10px 0}
ul,ol{margin:10px 0 10px 1.4em;padding:0}
li{margin:4px 0}
table{border-collapse:collapse;width:100%;margin:14px 0;font-size:14.5px;display:block;overflow-x:auto}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:var(--accent2)}
code{background:var(--code);padding:1px 5px;border-radius:4px;font-size:.92em}
pre{background:#22262e;color:#e8ecf1;padding:14px 16px;border-radius:8px;overflow-x:auto;line-height:1.6}
pre code{background:transparent;padding:0;color:inherit}
blockquote{margin:14px 0;padding:8px 16px;border-left:4px solid var(--line);background:#fafbfc;color:#333}
hr{border:none;border-top:1px solid var(--line);margin:26px 0}
img{max-width:100%}
.meta{color:var(--muted);font-size:13.5px;margin-bottom:18px}
.meta .cat{background:var(--accent2);border-radius:20px;padding:2px 10px;margin-right:8px}
.card{border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:12px 0}
.card h3{margin:0 0 4px;font-size:17px}
.card p{margin:4px 0;color:#333;font-size:14.5px}
.card .meta{margin:0 0 4px}
.cat-nav{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 4px}
.cat-nav a{border:1px solid var(--line);border-radius:20px;padding:3px 12px;font-size:14px;background:#fff}
.hero{background:var(--accent2);border-radius:12px;padding:20px 22px;margin-bottom:8px}
.hero h1{margin-bottom:6px}
.hero p{margin:4px 0;color:#333}
.related{border-top:1px solid var(--line);margin-top:36px;padding-top:8px}
input[type=checkbox]{margin-right:6px}
.note{background:#fffbe9;border:1px solid #eadf9e;border-radius:8px;padding:10px 14px;font-size:14px}
@media (max-width:640px){h1{font-size:23px}.site-name{font-size:22px}body{font-size:15.5px}}
"""

# ---------------------------------------------------------------- frontmatter

def _parse_list(s):
    items, cur, q = [], "", None
    for ch in s:
        if q:
            if ch == q:
                q = None
            else:
                cur += ch
        elif ch in "\"'":
            q = ch
        elif ch == ",":
            items.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        items.append(cur.strip())
    return items


def _parse_value(v):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        return _parse_list(v[1:-1])
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def parse_frontmatter(text):
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    fm_text = text[3:end]
    body = text[end + 4:]
    if body.startswith("\n"):
        body = body[1:]
    meta = {}
    for line in fm_text.split("\n"):
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if m:
            meta[m.group(1)] = _parse_value(m.group(2))
    return meta, body


def strip_internal_memo(body):
    """記事末尾の内部メモ（note/Kindle展開メモ）だけを取り除く。"""
    # (B) 「展開メモ」を含む見出しから末尾まで
    m = re.search(r"^#{1,6}\s+.*展開メモ.*$", body, flags=re.M)
    if m:
        body = body[: m.start()].rstrip() + "\n"
    # (A) 末尾の --- の後に note有料版：/Kindle版： の行だけが続く場合
    lines = body.rstrip().split("\n")
    for idx in range(len(lines) - 1, -1, -1):
        if lines[idx].strip() == "---":
            tail = [l for l in lines[idx + 1:] if l.strip()]
            if tail and all(
                l.startswith("note有料版") or l.startswith("Kindle版") for l in tail
            ):
                body = "\n".join(lines[:idx]).rstrip() + "\n"
            break
    return body

# ---------------------------------------------------------------- markdown

def _esc(s):
    return html.escape(s, quote=False)


def inline(text):
    codes = []

    def stash(m):
        codes.append(m.group(1))
        return "\x00%d\x00" % (len(codes) - 1)

    text = re.sub(r"`([^`]+)`", stash, text)
    text = _esc(text)
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img src="\2" alt="\1">', text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"__([^_]+)__", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", text)

    def url_repl(m):
        url = m.group(1)
        trail = ""
        while url and url[-1] in "、。）)」』】.,":
            trail = url[-1] + trail
            url = url[:-1]
        return '<a href="%s">%s</a>%s' % (url, url, trail)

    text = re.sub(r'(?<![\"\'>=])(https?://[^\s<]+)', url_repl, text)

    def unstash(m):
        return "<code>%s</code>" % _esc(codes[int(m.group(1))])

    text = re.sub(r"\x00(\d+)\x00", unstash, text)
    return text


def _split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    cells, cur, q = [], "", False
    for ch in line:
        if ch == "\\" :
            q = not q
            cur += ch
            continue
        if ch == "|" and not q:
            cells.append(cur.strip())
            cur = ""
        else:
            cur += ch
        if ch != "\\":
            q = False
    cells.append(cur.strip())
    return [c.replace("\\|", "|") for c in cells]


_LIST_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")


def _is_list_item(line):
    return bool(_LIST_RE.match(line))


def _render_list(items):
    """items: list of (indent, ordered, text). ネストは1段まで対応。"""
    out = []
    i = 0
    base_indent = items[0][0]
    while i < len(items):
        indent, ordered, text = items[i]
        if indent > base_indent:
            # 前の項目の子リストとしてまとめる（呼び出し側で処理済み想定）
            i += 1
            continue
        tag = "ol" if ordered else "ul"
        if not out or out[-1] != tag:
            out.append(tag)
        # 子リスト収集
        children = []
        j = i + 1
        while j < len(items) and items[j][0] > base_indent:
            children.append(items[j])
            j += 1
        inner = _list_item_html(text)
        if children:
            inner += _render_list(children)
        out.append("<li>%s</li>" % inner)
        i = j
    # タグを閉じる（簡易構築: 開始タグ文字列を要素として保持しているため再構成）
    result = []
    open_tag = None
    for part in out:
        if part in ("ul", "ol"):
            if open_tag:
                result.append("</%s>" % open_tag)
            result.append("<%s>" % part)
            open_tag = part
        else:
            result.append(part)
    if open_tag:
        result.append("</%s>" % open_tag)
    return "".join(result)


def _list_item_html(text):
    m = re.match(r"^\[([ xX])\]\s+(.*)$", text)
    if m:
        checked = " checked" if m.group(1).lower() == "x" else ""
        return '<input type="checkbox" disabled%s>%s' % (checked, inline(m.group(2)))
    return inline(text)


def _collect_list(lines, i):
    items = []
    n = len(lines)
    while i < n:
        line = lines[i]
        m = _LIST_RE.match(line)
        if m:
            indent = len(m.group(1).expandtabs(2))
            ordered = bool(re.match(r"\d", m.group(2)))
            items.append((indent, ordered, m.group(3)))
            i += 1
        elif line.strip() == "":
            # 空行を挟んでリストが続く場合は継続、そうでなければ終了
            j = i + 1
            if j < n and _is_list_item(lines[j]):
                i = j
            else:
                break
        elif items and (line.startswith("  ") or line.startswith("\t")):
            ind, od, tx = items[-1]
            items[-1] = (ind, od, tx + " " + line.strip())
            i += 1
        else:
            break
    return items, i


def _is_table_start(lines, i):
    if i + 1 >= len(lines):
        return False
    if not lines[i].strip().startswith("|"):
        return False
    sep = lines[i + 1].strip()
    return bool(re.match(r"^\|?[\s:|-]+\|?$", sep)) and "-" in sep


def _is_block_start(lines, i):
    line = lines[i]
    if re.match(r"^#{1,6}\s+", line):
        return True
    if re.match(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$", line):
        return True
    if line.strip().startswith("```"):
        return True
    if line.strip().startswith(">"):
        return True
    if _is_list_item(line):
        return True
    if _is_table_start(lines, i):
        return True
    return False


def render_markdown(md_text):
    lines = md_text.split("\n")
    parts = []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if line.strip().startswith("```"):
            buf = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            parts.append("<pre><code>%s</code></pre>" % _esc("\n".join(buf)))
            continue
        if line.strip() == "":
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            lvl = len(m.group(1))
            parts.append("<h%d>%s</h%d>" % (lvl, inline(m.group(2).strip()), lvl))
            i += 1
            continue
        if re.match(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$", line):
            parts.append("<hr>")
            i += 1
            continue
        if _is_table_start(lines, i):
            header = _split_row(line)
            aligns = []
            for c in _split_row(lines[i + 1]):
                if c.startswith(":") and c.endswith(":"):
                    aligns.append("center")
                elif c.endswith(":"):
                    aligns.append("right")
                else:
                    aligns.append("left")
            i += 2
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(_split_row(lines[i]))
                i += 1
            th = "".join(
                '<th style="text-align:%s">%s</th>' % (aligns[k] if k < len(aligns) else "left", inline(c))
                for k, c in enumerate(header)
            )
            trs = []
            for row in rows:
                tds = "".join(
                    '<td style="text-align:%s">%s</td>' % (aligns[k] if k < len(aligns) else "left", inline(c))
                    for k, c in enumerate(row)
                )
                trs.append("<tr>%s</tr>" % tds)
            parts.append("<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table>" % (th, "".join(trs)))
            continue
        if line.strip().startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            parts.append("<blockquote>%s</blockquote>" % render_markdown("\n".join(buf)))
            continue
        if _is_list_item(line):
            items, i = _collect_list(lines, i)
            parts.append(_render_list(items))
            continue
        buf = [line]
        i += 1
        while i < n and lines[i].strip() != "" and not _is_block_start(lines, i):
            buf.append(lines[i])
            i += 1
        parts.append("<p>%s</p>" % inline("\n".join(buf)))
    return "\n".join(parts)

# ---------------------------------------------------------------- templates


def page_html(title, description, body, prefix=""):
    """prefix: ルートからの相対パス補正（記事ページは '../'）"""
    desc = html.escape(description or SITE_TAGLINE, quote=True)
    t = html.escape(title, quote=True)
    suffix = "" if title == SITE_NAME else " | " + SITE_NAME
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}{suffix}</title>
<meta name="description" content="{desc}">
<style>{CSS}</style>
</head>
<body>
<header class="site-header">
<div class="inner">
<a class="site-name" href="{prefix}index.html">{SITE_NAME}</a>
<div class="site-tagline">{SITE_TAGLINE}</div>
</div>
<nav class="site-nav">
<a href="{prefix}index.html">トップ</a>
<a href="{prefix}about.html">運営者情報</a>
<a href="{prefix}privacy.html">プライバシーポリシー</a>
<a href="{prefix}contact.html">お問い合わせ</a>
</nav>
</header>
<main>
{body}
</main>
<footer class="site-footer">
<div class="inner">
<nav>
<a href="{prefix}index.html">トップ</a>
<a href="{prefix}about.html">運営者情報</a>
<a href="{prefix}privacy.html">プライバシーポリシー</a>
<a href="{prefix}contact.html">お問い合わせ</a>
</nav>
<div>© {SITE_NAME} — 本サイトの記事は、各サービスの公式情報を確認しながら作成しています。料金・仕様は変更されることがあるため、契約前に公式ページで最新情報をご確認ください。</div>
</div>
</footer>
</body>
</html>
"""


def article_card(a, prefix=""):
    date = f'<time datetime="{a["date"]}">{a["date"]}</time>' if a["date"] else ""
    desc = html.escape(a["description"])
    title = html.escape(a["title"])
    cat = html.escape(a["category"])
    return (
        f'<article class="card"><div class="meta"><span class="cat">{cat}</span>{date}</div>'
        f'<h3><a href="{prefix}articles/{a["slug"]}.html">{title}</a></h3>'
        f"<p>{desc}</p></article>"
    )


# ---------------------------------------------------------------- fixed pages

ABOUT_BODY = """
<h1>運営者情報</h1>
<table>
<tr><th>サイト名</th><td>AI仕事術ラボ</td></tr>
<tr><th>運営者</th><td>【運営者名（公開時に記入）】</td></tr>
<tr><th>連絡先</th><td>【メールアドレス（公開時に記入）】 ／ <a href="contact.html">お問い合わせページ</a></td></tr>
<tr><th>開設日</th><td>【開設日（公開時に記入）】</td></tr>
</table>
<h2>このサイトについて</h2>
<p>AI仕事術ラボは、生成AIやSaaS・アプリの「使い方・選び方・トラブル解決」を、仕事の業務タスク別に解説する実務ブログです。AIを仕事に使いたいけれど何から始めればよいか分からない会社員・個人事業主の方に向けて、手順と比較の材料を提供します。</p>
<h2>記事の作成方針（検証方法）</h2>
<ul>
<li>料金・仕様・手順は、各サービスの公式サイト・公式ヘルプ・公式料金ページで確認した内容をもとに記述します。</li>
<li>確認できなかった数値や条件は断定せず、その旨を記事内に明記します。</li>
<li>体験談の捏造はしません。検証していない手順は「確認方法」とセットで紹介します。</li>
<li>料金・仕様は変更が速いため、記事には確認時点を記し、重要な変更があれば更新します。</li>
</ul>
<h2>免責事項</h2>
<p>本サイトの情報は一般的な解説を目的としたもので、正確性・完全性を保証するものではありません。契約・導入の判断は、各サービスの公式ページで最新情報を確認のうえ、ご自身の責任で行ってください。本サイトの情報を利用して生じた損害について、運営者は責任を負いかねます。</p>
"""

PRIVACY_BODY = """
<h1>プライバシーポリシー</h1>
<p>AI仕事術ラボ（以下「当サイト」）における個人情報・利用者情報の取り扱いについて、以下のとおり定めます。</p>
<h2>広告の配信について</h2>
<p>当サイトは、第三者配信の広告サービス「Google AdSense（グーグルアドセンス）」の利用を予定しています。広告配信事業者は、利用者の興味に応じた広告を表示するため、Cookie（クッキー）を使用することがあります。Cookieを無効にする方法や、Google AdSenseに関する詳細は、Googleの「広告 – ポリシーと規約」をご確認ください。</p>
<p>また、当サイトはアフィリエイトプログラムに参加する場合があります。記事内のリンクを経由して商品・サービスの申し込みが行われた場合、当サイトが紹介料を受け取ることがあります。</p>
<h2>アクセス解析ツールについて</h2>
<p>当サイトは、アクセス解析ツール「Googleアナリティクス」の利用を予定しています。Googleアナリティクスはトラフィックデータの収集のためにCookieを使用します。トラフィックデータは匿名で収集されており、個人を特定するものではありません。この機能はCookieを無効にすることで収集を拒否できます。</p>
<h2>個人情報の利用目的</h2>
<p>当サイトのお問い合わせ等で取得した個人情報は、返信・連絡のためにのみ利用し、本人の同意なく第三者に開示しません（法令に基づく場合を除きます）。</p>
<h2>免責事項</h2>
<p>当サイトからリンクやバナーなどによって他のサイトに移動された場合、移動先サイトで提供される情報・サービス等について一切の責任を負いません。当サイトのコンテンツ・情報については可能な限り正確な情報を掲載するよう努めますが、正確性や安全性を保証するものではありません。</p>
<h2>著作権について</h2>
<p>当サイトに掲載されている文章・画像等の著作物の無断転載を禁止します。引用の範囲を超える場合は、事前にご連絡ください。</p>
<h2>プライバシーポリシーの変更</h2>
<p>本ポリシーの内容は、法令の変更や運営方針の見直しに応じて、予告なく変更することがあります。変更後の内容は当サイトに掲載した時点で効力を生じます。</p>
<p>制定日：【制定日（公開時に記入）】</p>
"""

CONTACT_BODY = """
<h1>お問い合わせ</h1>
<p>記事の内容に関するご指摘、誤りのご報告、その他のお問い合わせは、以下の方法で受け付けています。</p>
<div class="note">【公開時に記入：お問い合わせフォーム（Googleフォーム等、無料フォームサービスのリンクをここに設置します）】</div>
<h2>連絡先メールアドレス</h2>
<p>【メールアドレス（公開時に記入）】</p>
<h2>お問い合わせの際のお願い</h2>
<ul>
<li>対象の記事URLと、該当箇所を具体的にご記入ください。</li>
<li>内容によっては返信にお時間をいただく場合があります。</li>
<li>営業目的のみのご連絡には返信しないことがあります。</li>
</ul>
"""

NOTFOUND_BODY = """
<h1>ページが見つかりませんでした（404）</h1>
<p>お探しのページは、移動または削除された可能性があります。</p>
<p><a href="index.html">トップページへ戻る</a></p>
"""

# ---------------------------------------------------------------- build


def load_articles():
    articles = []
    for fname in sorted(os.listdir(ARTICLES_SRC)):
        if not fname.endswith(".md"):
            continue
        path = os.path.join(ARTICLES_SRC, fname)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        meta, body = parse_frontmatter(text)
        if STRIP_INTERNAL_MEMO:
            body = strip_internal_memo(body)
        stem = fname[:-3]
        num = int(stem.split("-")[0]) if stem.split("-")[0].isdigit() else 999
        slug = re.sub(r"^\d+-", "", stem)
        date = meta.get("date", "")
        if not isinstance(date, str):
            date = ""
        desc = meta.get("meta_description") or meta.get("description") or ""
        articles.append(
            {
                "num": num,
                "slug": slug,
                "title": meta.get("title", slug),
                "description": desc,
                "date": date.strip(),
                "category": CATEGORY_MAP.get(slug, "ツール別ガイド"),
                "body_html": render_markdown(body),
                "src": fname,
            }
        )
    articles.sort(key=lambda a: a["num"])
    return articles


def build():
    os.makedirs(ARTICLES_OUT, exist_ok=True)
    articles = load_articles()

    # 記事ページ
    for a in articles:
        same_cat = [x for x in articles if x["category"] == a["category"] and x["slug"] != a["slug"]]
        related = ""
        if same_cat:
            items = "".join(
                f'<li><a href="{x["slug"]}.html">{html.escape(x["title"])}</a></li>' for x in same_cat
            )
            related = f'<div class="related"><h2>同じカテゴリの記事</h2><ul>{items}</ul></div>'
        date = f'<time datetime="{a["date"]}">{a["date"]}</time>' if a["date"] else ""
        body = (
            f'<div class="meta"><span class="cat">{html.escape(a["category"])}</span>{date}</div>\n'
            + a["body_html"]
            + '\n<p><a href="../index.html">← 記事一覧に戻る</a></p>'
            + related
        )
        out = page_html(a["title"], a["description"], body, prefix="../")
        with open(os.path.join(ARTICLES_OUT, a["slug"] + ".html"), "w", encoding="utf-8") as f:
            f.write(out)

    # トップページ（カテゴリ別表示）
    sections = []
    for idx, cat in enumerate(CATEGORIES):
        group = [a for a in articles if a["category"] == cat]
        if not group:
            continue
        cards = "\n".join(article_card(a) for a in reversed(group))
        sections.append(f'<section id="cat-{idx}"><h2>{html.escape(cat)}</h2>\n{cards}\n</section>')
    cat_links = "".join(
        f'<a href="#cat-{i}">{html.escape(c)}（{sum(1 for a in articles if a["category"] == c)}本）</a>'
        for i, c in enumerate(CATEGORIES)
        if any(a["category"] == c for a in articles)
    )
    index_body = (
        f'<div class="hero"><h1>{SITE_NAME}</h1><p>{SITE_TAGLINE}。</p>'
        f"<p>全{len(articles)}記事を公開中です。</p></div>\n"
        f'<div class="cat-nav">{cat_links}</div>\n'
        + "\n".join(sections)
    )
    with open(os.path.join(BASE_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(page_html(SITE_NAME, SITE_TAGLINE, index_body))

    # 固定ページ
    fixed = [
        ("about.html", "運営者情報", ABOUT_BODY),
        ("privacy.html", "プライバシーポリシー", PRIVACY_BODY),
        ("contact.html", "お問い合わせ", CONTACT_BODY),
        ("404.html", "ページが見つかりません", NOTFOUND_BODY),
    ]
    for fname, title, body in fixed:
        with open(os.path.join(BASE_DIR, fname), "w", encoding="utf-8") as f:
            f.write(page_html(title, "", body))

    return articles


def verify(articles):
    """内部リンクが実在ファイルに向いているか検証する。"""
    broken = []
    checked = 0
    html_files = []
    for root, _dirs, files in os.walk(BASE_DIR):
        for fn in files:
            if fn.endswith(".html"):
                html_files.append(os.path.join(root, fn))
    for path in sorted(html_files):
        with open(path, encoding="utf-8") as f:
            content = f.read()
        for m in re.finditer(r'(?:href|src)="([^"]+)"', content):
            url = m.group(1)
            if url.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:")):
                continue
            target = url.split("#")[0].split("?")[0]
            if target == "":
                continue
            checked += 1
            resolved = os.path.normpath(os.path.join(os.path.dirname(path), target))
            if target.endswith("/"):
                resolved = os.path.join(resolved, "index.html")
            if not os.path.exists(resolved):
                broken.append("%s -> %s" % (os.path.relpath(path, BASE_DIR), url))
    gen = [f for f in os.listdir(ARTICLES_OUT) if f.endswith(".html")]
    return {
        "html_files": len(html_files),
        "article_pages": len(gen),
        "expected_articles": len(articles),
        "links_checked": checked,
        "broken": broken,
    }


def main():
    articles = build()
    result = verify(articles)
    print("=== ビルド完了 ===")
    print("記事ページ: %d / 期待 %d" % (result["article_pages"], result["expected_articles"]))
    print("HTMLファイル総数: %d" % result["html_files"])
    print("内部リンク検証: %d 件チェック" % result["links_checked"])
    if result["broken"]:
        print("リンク切れ: %d 件" % len(result["broken"]))
        for b in result["broken"]:
            print("  BROKEN:", b)
        sys.exit(1)
    print("リンク切れ: 0 件")
    if result["article_pages"] != result["expected_articles"]:
        print("警告: 記事ページ数が一致しません")
        sys.exit(1)


if __name__ == "__main__":
    main()
