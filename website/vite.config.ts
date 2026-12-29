import { defineConfig, type Plugin } from "vite";

// Keep canonical and sharing URLs on the published site; deployments can override SITE_URL.
const SITE_URL = (process.env.SITE_URL ?? "https://harsh-retrieval-agent-agreement.dhruv249983.chatgpt.site/").replace(/\/?$/, "/");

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
