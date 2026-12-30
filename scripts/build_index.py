#!/usr/bin/env python3
"""Rebuild the static homepage from reports/*.html; no third-party packages."""
from collections import Counter
from datetime import date
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import argparse
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
REPORT_NAME = re.compile(r'(\d{4}-\d{2}-\d{2})(?:-(\d{6}))?\.html')
BACK_LINK_MARK = '返回文章列表'
BACK_LINK_HTML = (
    '<p class="report-back" style="margin:0 0 16px;font:14px/1.6 '
    '-apple-system,BlinkMacSystemFont,\'Segoe UI\',\'Noto Sans TC\','
    '\'Microsoft JhengHei\',sans-serif">'
    '<a href="/" style="color:#315f4e;text-decoration:none">'
    '← 返回文章列表</a></p>'
)
FALLBACK_DESCRIPTION = '閱讀完整美股報告。'
NOT_FOUND_HTML = '''<!doctype html>
<html lang="zh-Hant">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>找不到頁面｜每日美股報告</title>
</head>
<body>
  <p><a href="/">← 返回文章列表</a></p>
  <h1>找不到頁面</h1>
  <p>請回到文章列表查看每日美股報告。</p>
</body>
</html>
'''


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title_done = False
        self.title = ''
        self.description = ''

    def handle_starttag(self, tag, attrs):
        attrs = {key.lower(): (value or '') for key, value in attrs}
        if tag == 'title' and not self.title_done:
            self.in_title = True
        if tag == 'meta' and attrs.get('name', '').lower() == 'description':
            if not self.description:
                self.description = attrs.get('content', '')

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
            self.title_done = True

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def parse_report_name(name):
    match = REPORT_NAME.fullmatch(name)
    if not match:
        return None
    day, stamp = match.groups()
    date.fromisoformat(day)
    if stamp and not (int(stamp[:2]) < 24 and int(stamp[2:4]) < 60 and int(stamp[4:]) < 60):
        raise ValueError(f'Invalid report time: {name}')
    return day, stamp or ''


def read_metadata(path, day):
    metadata = Metadata()
    metadata.feed(path.read_text(encoding='utf-8'))
    title = metadata.title.strip() or f'{day} 每日美股報告'
    description = metadata.description.strip() or FALLBACK_DESCRIPTION
    return title, description


def collect_reports(root):
    reports_dir = root / 'reports'
    reports = []
    if not reports_dir.is_dir():
        return reports
    for path in reports_dir.iterdir():
        if not path.is_file() or path.suffix.lower() != '.html':
            continue
        try:
            parsed = parse_report_name(path.name)
        except ValueError:
            print(f'Skip invalid report name: {path.name}')
            continue
        if not parsed:
            continue
        day, stamp = parsed
        title, description = read_metadata(path, day)
        reports.append(dict(
            date=day,
            time=stamp,
            path=f'reports/{path.name}',
            title=title,
            description=description,
        ))
    return sorted(reports, key=lambda r: (r['date'], r['time']), reverse=True)


def render(root):
    reports = collect_reports(root)
    articles = []
    seen_months = set()
    for i, report in enumerate(reports):
        month = report['date'][:7]
        anchor = f' id="month-{month}"' if month not in seen_months else ''
        seen_months.add(month)
        latest = '<span class="latest">最新文章</span>' if i == 0 else ''
        title = escape(report['title'])
        description = escape(report['description'])
        url = escape(report['path'], quote=True)
        day = report['date']
        stamp = report['time']
        time_label = f' · {stamp[:2]}:{stamp[2:4]}:{stamp[4:]}' if stamp else ''
        articles.append(
            f'<li class="entry year-anchor"{anchor}><article>'
            f'<div class="date"><time datetime="{day}">{day}{time_label}</time>{latest}</div>'
            f'<h2><a href="{url}">{title}</a></h2><p>{description}</p>'
            f'<a class="read" href="{url}" aria-label="閱讀 {title}">閱讀完整報告 <span aria-hidden="true">↗</span></a>'
            '</article></li>'
        )
    months = Counter(r['date'][:7] for r in reports)
    archives = ''.join(
        f'<a class="archive-link" href="#month-{m}">{m[:4]} 年 {int(m[5:])} 月 <span>{count} 篇</span></a>'
        for m, count in months.items()
    )
    template = (root / 'templates/index.html').read_text(encoding='utf-8')
    empty_articles = '<li class="empty">尚無美股報告。</li>'
    empty_archives = '<p>尚無歸檔</p>'
    return (
        template
        .replace('<!--COUNT-->', str(len(reports)))
        .replace('<!--ARTICLES-->', '\n'.join(articles) or empty_articles)
        .replace('<!--ARCHIVES-->', archives or empty_archives)
    )


def inject_back_link(html):
    if BACK_LINK_MARK in html:
        return html
    match = re.search(r'<body\b[^>]*>', html, flags=re.IGNORECASE)
    if match:
        return html[:match.end()] + BACK_LINK_HTML + html[match.end():]
    return BACK_LINK_HTML + html


def inject_report_back_links(reports_dir):
    changed = []
    if not reports_dir.is_dir():
        return changed
    for path in sorted(reports_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() != '.html':
            continue
        try:
            if not parse_report_name(path.name):
                continue
        except ValueError:
            continue
        original = path.read_text(encoding='utf-8')
        updated = inject_back_link(original)
        if updated != original:
            path.write_text(updated, encoding='utf-8')
            changed.append(path.name)
    return changed


def copy_reports(root, dest):
    reports_dir = root / 'reports'
    target_dir = dest / 'reports'
    target_dir.mkdir(parents=True, exist_ok=True)
    if not reports_dir.is_dir():
        return
    for path in reports_dir.iterdir():
        if path.is_file():
            shutil.copy2(path, target_dir / path.name)


def write_site(root, dest):
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    copy_reports(root, dest)
    (dest / '404.html').write_text(NOT_FOUND_HTML, encoding='utf-8')


def write_index(root):
    html = render(root)
    (root / 'index.html').write_text(html, encoding='utf-8')
    return html


def main():
    parser = argparse.ArgumentParser(description='Rebuild index.html from reports/*.html')
    parser.add_argument(
        '--inject-back-links',
        action='store_true',
        help='Insert ← 返回文章列表 into report HTML files that lack it',
    )
    parser.add_argument(
        '--out',
        type=Path,
        help='Write a deployable copy of the site to this directory',
    )
    args = parser.parse_args()

    if args.inject_back_links and not args.out:
        changed = inject_report_back_links(ROOT / 'reports')
        if changed:
            print('Added back link: ' + ', '.join(changed))

    write_index(ROOT)
    reports = collect_reports(ROOT)
    print(f'Updated index.html: {len(reports)} reports, newest first.')

    if args.out:
        dest = args.out if args.out.is_absolute() else ROOT / args.out
        write_site(ROOT, dest)
        if args.inject_back_links:
            inject_report_back_links(dest / 'reports')
        (dest / 'index.html').write_text(render(ROOT), encoding='utf-8')
        print(f'Wrote site to {dest}')


if __name__ == '__main__':
    main()
