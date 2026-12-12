#!/usr/bin/env python3
"""Generate local SVG profile cards using Python's standard library only."""
import argparse
import json
import os
import re
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent
API = 'https://api.github.com'
ART = (ROOT / 'raven.txt').read_text(encoding='ascii').splitlines()
THEMES = {
    'dark': dict(bg='#14141e', bar='#1d1c2b', border='#39364c', fg='#e4e4ef', muted='#a5a1bc', accent='#c6a0f6', pink='#f5bde6', blue='#8aadf4', colors=['#ed8796','#f5bde6','#c6a0f6','#8aadf4','#8bd5ca','#a6da95','#eed49f','#e4e4ef']),
    'light': dict(bg='#faf5fc', bar='#eee6f4', border='#dcd0e6', fg='#332c40', muted='#655b73', accent='#7446a7', pink='#a23e81', blue='#355b9e', colors=['#c95a72','#d77cae','#9b6ed0','#6c93d3','#449b99','#74a669','#c19b4c','#655b73']),
}


def get(path, **params):
    url = API + path + ('?' + urlencode(params) if params else '')
    # Use the repository-scoped Actions token if available. Never log it.
    token = os.environ.get('GITHUB_TOKEN')
    for attempt in range(3):
        req = Request(url, headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'personal-fastfetch-profile'})
        if token:
            # Do not forward the credential on HTTP redirects.
            req.add_unredirected_header('Authorization', 'Bearer ' + token)
        try:
            with urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except HTTPError as exc:
            body = exc.read().lower()
            limited = exc.code == 429 or (exc.code == 403 and (
                exc.headers.get('X-RateLimit-Remaining') == '0'
                or exc.headers.get('Retry-After') is not None
                or b'rate limit' in body))
            if limited:
                delays = []
                retry_after = exc.headers.get('Retry-After')
                if retry_after is not None:
                    try:
                        delays.append(max(0, int(retry_after)))
                    except ValueError:
                        # Unknown format: fail rather than risk retrying too early.
                        raise exc
                if exc.headers.get('X-RateLimit-Remaining') == '0':
                    try:
                        delays.append(max(0, int(exc.headers['X-RateLimit-Reset']) - time.time()) + 1)
                    except (KeyError, TypeError, ValueError):
                        raise exc
                delay = max(delays, default=60 * 2**attempt)
            elif exc.code in (500, 502, 503, 504):
                delay = 5 * 2**attempt
                retry_after = exc.headers.get('Retry-After')
                if retry_after is not None:
                    try:
                        delay = max(delay, int(retry_after))
                    except ValueError:
                        raise exc
            else:
                raise
            if attempt == 2 or delay > 90:
                # Preserve the last successful SVGs; report the real failure.
                raise
            print(f'GitHub API HTTP {exc.code}; retrying in {delay:.0f}s.', flush=True)
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            delay = 5 * 2**attempt
            print(f'GitHub API network error; retrying in {delay}s.', flush=True)
        time.sleep(delay)


def public_stats(user):
    if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})', user):
        raise ValueError('Invalid GitHub username')
    user_path = '/users/' + quote(user, safe='')
    account = get(user_path)
    repos = []
    for page in range(1, 1001):
        batch = get(user_path + '/repos', type='owner', per_page=100, page=page, sort='full_name')
        repos.extend(r for r in batch if not r['private'])
        if len(batch) < 100:
            break
    else:
        raise RuntimeError('Repository pagination limit exceeded')
    result = get('/search/commits', q='author:' + user + ' is:public', per_page=1)
    commits = 'N/A' if result.get('incomplete_results') else f"{result['total_count']:,}"
    return {
        'Public repos': f'{len(repos):,}',
        'Stars received': f"{sum(r['stargazers_count'] for r in repos):,}",
        'Indexed commits': commits,
        'Followers': f"{account['followers']:,}",
    }


def render(config, stats, theme):
    p = THEMES[theme]
    alias = config['display_name']
    fields = list(config['fields'].items())
    if len(fields) > 7:
        raise ValueError('Use at most 7 profile fields in the current layout')
    if len(alias) > 24 or len(config['quote']) > 80:
        raise ValueError('Display name or quote is too long')
    for label, value in fields + list(stats.items()):
        if len(label) > (18 if label in stats else 14) or len(str(value)) > 38:
            raise ValueError('Profile field is too long: ' + label)
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="530" viewBox="0 0 900 530" role="img" aria-labelledby="title desc">',
           '<title id="title">Raven / Fastfetch-inspired GitHub profile</title>',
           '<desc id="desc">' + escape('; '.join(f'{k}: {v}' for k,v in fields + list(stats.items()))) + '</desc>',
           f'<rect x="1" y="1" width="898" height="528" rx="13" fill="{p["bg"]}" stroke="{p["border"]}" stroke-width="2"/>',
           f'<path d="M14 1 H886 Q899 1 899 14 V38 H1 V14 Q1 1 14 1Z" fill="{p["bar"]}"/>',
           f'<path d="M1 38 H899" stroke="{p["border"]}"/>']
    for i,c in enumerate(p['colors'][j] for j in (0,6,5)):
        out.append(f'<circle cx="{20+i*17}" cy="20" r="5" fill="{c}"/>')
    out.append('<g font-family="monospace" font-size="14">')
    def text(x,y,s,color=None,size=14,bold=False,anchor='start'):
        out.append(f'<text x="{x}" y="{y}" fill="{color or p["fg"]}" font-size="{size}" font-weight="{"700" if bold else "400"}" text-anchor="{anchor}" xml:space="preserve">{escape(str(s))}</text>')
    text(450,25,'kitty  /  profile',p['muted'],12,anchor='middle')
    text(24,66,alias+'@arch',p['pink'],15,True)
    # A separate line avoids overlapping a long user-chosen alias.
    text(24,86,'~ $ fastfetch',p['fg'],13)
    for i,line in enumerate(ART):
        text(24,110+12.8*i,line,p['accent'],12,True)
    text(350,76,alias+'@github',p['pink'],19,True)
    out.append(f'<path d="M350 90 H875" stroke="{p["border"]}"/>')
    for i,(k,v) in enumerate(fields):
        y = 119+25*i
        text(350,y,k+':',p['accent'],14,True)
        text(494,y,v)
    text(350,306,'GitHub / public stats',p['pink'],14,True)
    out.append(f'<path d="M350 319 H875" stroke="{p["border"]}"/>')
    for i,(k,v) in enumerate(stats.items()):
        y = 343+26*i
        text(350,y,k+':',p['blue'],14,True)
        text(520,y,v)
    for i,c in enumerate(p['colors']):
        out.append(f'<rect x="{36+i*31}" y="452" width="29" height="15" rx="1" fill="{c}"/>')
    out.append(f'<path d="M24 483 H876" stroke="{p["border"]}"/>')
    text(450,511,config['quote'],p['muted'],14,anchor='middle')
    out.append('</g></svg>')
    return '\n'.join(out)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--username', default=os.environ.get('GITHUB_REPOSITORY_OWNER'))
    parser.add_argument('--preview', action='store_true', help='Offline preview with no invented statistics')
    args = parser.parse_args()
    config = json.loads((ROOT/'profile.json').read_text(encoding='utf-8'))
    if args.preview:
        stats = dict.fromkeys(('Public repos','Stars received','Indexed commits','Followers'), '—')
    elif args.username:
        stats = public_stats(args.username)
    else:
        parser.error('Use --username YOUR_GITHUB_NAME or --preview')
    # Generate both before writing; an API/render error leaves old cards intact.
    cards = {theme: render(config, stats, theme) for theme in THEMES}
    for theme, svg in cards.items():
        (ROOT/f'{theme}_mode.svg').write_text(svg, encoding='utf-8')


if __name__ == '__main__':
    main()
