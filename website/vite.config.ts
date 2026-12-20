import { defineConfig, type Plugin } from "vite";

// SITE_BASE is the path the host serves the site under. SITE_URL is the public address used for og:image; the default
// is the intended Cloudflare Pages project, not yet created, and the deploy step overrides it if the host gives another.
const SITE_URL = (process.env.SITE_URL ?? "https://trqa-agent-agreement.pages.dev/").replace(/\/?$/, "/");

function siteUrl(): Plugin {
  return {
    name: "site-url",
    transformIndexHtml: { order: "post", handler: (html) => html.replaceAll("%SITE_URL%", SITE_URL) },

  };
}

export default defineConfig({
  base: process.env.SITE_BASE ?? "/",
  plugins: [siteUrl()],
  build: {
    outDir: "dist", emptyOutDir: true, assetsDir: "static", assetsInlineLimit: 0,
    rollupOptions: { input: { main: "index.html", notfound: "404.html" } },
  },
});
