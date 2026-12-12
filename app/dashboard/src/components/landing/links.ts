// Addresses shared by the landing page and the setup guide. BASE_URL is "/product_leeview/" on GitHub Pages.

const BASE: string = import.meta.env.BASE_URL;

export const HOME_URL = BASE;
export const DOCS_URL = `${BASE}docs/`;
export const REPO_URL = "https://github.com/devams23/product_leeview";

export const DOCKER_RUN =
  "docker run -d --name leeview -p 127.0.0.1:8000:8000 -v leeview-data:/data --restart unless-stopped ghcr.io/devams23/leeview";

/** The sections of the landing page, as links that work from either page. */
export function sectionLinks(onHome: boolean): [label: string, href: string][] {
  const at = (id: string) => (onHome ? `#${id}` : `${HOME_URL}#${id}`);
  return [
    ["Install", at("install")],
    ["How it works", at("how")],
    ["Debrief", at("debrief")],
    ["Open source", at("open-source")],
  ];
}
