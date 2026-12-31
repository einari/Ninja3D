// Renders README.md and docs/*.md as static pages beside the built app, for GitHub Pages.
//   node tools/site/build.ts [dist]      (default apps/web/dist; run after `yarn build`)
// dist/docs/<page>.html     one page per docs/*.md (docs/README.md is dist/docs/index.html)
// dist/docs/images/         the pictures the pages use
// dist/about.html           the README
// Links to files that are not pages (scripts, sources) point at the repository on GitHub.
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, posix, relative, resolve } from 'node:path';
import { marked } from 'marked';

const root = resolve(import.meta.dirname, '../..');
const dist = resolve(process.argv[2] ?? join(root, 'apps/web/dist'));
const repo = process.env.GITHUB_REPOSITORY ?? 'einari/Ninja3D';
const blob = `https://github.com/${repo}/blob/main/`;

const pages = new Map<string, string>(); // repo path of a .md -> output path under dist
pages.set('README.md', 'about.html');
for (const f of readdirSync(join(root, 'docs')).filter((f) => f.endsWith('.md') && f !== 'todo.md')) {
  pages.set(`docs/${f}`, f === 'README.md' ? 'docs/index.html' : `docs/${f.replace(/\.md$/, '.html')}`);
}

const css = `
:root { color-scheme: dark; }
body { margin: 0; background: #0d0d12; color: #e4e4ea; font: 16px/1.6 system-ui, sans-serif; }
nav { position: sticky; top: 0; background: #16161e; border-bottom: 1px solid #2a2a36; padding: .6rem 1rem; display: flex; gap: 1.2rem; flex-wrap: wrap; z-index: 1; }
nav a { color: #ff7a30; text-decoration: none; font-weight: 600; }
main { max-width: 52rem; margin: 0 auto; padding: 1rem 1.2rem 4rem; }
a { color: #ff9a5c; }
img { max-width: 100%; height: auto; border-radius: 4px; }
pre, code { background: #1a1a24; border-radius: 4px; font-size: .9em; }
code { padding: .1em .3em; }
pre { padding: .8rem 1rem; overflow-x: auto; }
pre code { padding: 0; }
table { border-collapse: collapse; display: block; overflow-x: auto; }
th, td { border: 1px solid #2a2a36; padding: .3rem .6rem; text-align: left; vertical-align: top; }
blockquote { border-left: 3px solid #ff7a30; margin-left: 0; padding-left: 1rem; color: #b8b8c4; }
`;

function rewrite(href: string, from: string): string {
  if (/^([a-z]+:|#|\/\/)/i.test(href)) return href;
  const [path, hash = ''] = href.split('#');
  if (!path) return href;
  const target = posix.normalize(posix.join(posix.dirname(from), path));
  const h = hash ? `#${hash}` : '';
  const page = pages.get(target);
  if (page) return relative(dirname(pages.get(from)!), page).replaceAll('\\', '/') + h;
  if (target.startsWith('docs/images/')) return relative(dirname(pages.get(from)!), target).replaceAll('\\', '/');
  return blob + target + h;
}

for (const [src, out] of pages) {
  const outPath = join(dist, out);
  const toRoot = relative(dirname(outPath), dist).replaceAll('\\', '/') || '.';
  const html = marked.parse(readFileSync(join(root, src), 'utf8'), { async: false }) as string;
  const body = html.replace(/(href|src)="([^"]*)"/g, (_m, attr: string, v: string) => `${attr}="${rewrite(v, src)}"`);
  const title = /<h1[^>]*>(.*?)<\/h1>/s.exec(html)?.[1]?.replace(/<[^>]+>/g, '') ?? 'NINJA 3D';
  mkdirSync(dirname(outPath), { recursive: true });
  writeFileSync(outPath, `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title}</title><style>${css}</style></head><body>
<nav><a href="${toRoot}/index.html">Demo</a><a href="${toRoot}/game/">Game</a><a href="${toRoot}/viewer/">Viewer</a><a href="${toRoot}/scrub/">Scrubber</a><a href="${toRoot}/about.html">About</a><a href="${toRoot}/docs/">How it was made</a><a href="https://github.com/${repo}">GitHub</a></nav>
<main>${body}</main></body></html>`);
}

if (existsSync(join(root, 'docs/images'))) cpSync(join(root, 'docs/images'), join(dist, 'docs/images'), { recursive: true });
writeFileSync(join(dist, '.nojekyll'), '');
console.log(`site: ${pages.size} pages -> ${dist}`);
