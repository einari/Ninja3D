/**
 * URL of a file in the shared asset folder (<repo>/assets, served as the
 * site root). Pages live at different depths (/ and /viewer/), so paths are
 * resolved against the site root rather than the page.
 */
const ROOT = new URL(import.meta.env.DEV ? '/' : (document.querySelector<HTMLMetaElement>('meta[name=asset-root]')?.content ?? './'), location.href);

export function asset(path: string): string {
  return new URL(path, ROOT).href;
}
