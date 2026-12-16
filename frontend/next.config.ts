import type { NextConfig } from "next";

// All API calls go to the same origin (/api/*) and are proxied to FastAPI, so the session cookie is
// first-party and no secret or backend URL is exposed to the browser.
const backendUrl = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

// `npm run build:showcase` writes a static site of the sample chat to out-showcase/ (see lib/showcase.ts).
const showcase = process.env.NEXT_PUBLIC_SHOWCASE === "1";

const nextConfig: NextConfig = {
  // Static export doesn't support cache components, rewrites or headers (headers are in showcase/_headers).
  ...(showcase
    ? { output: "export" as const, distDir: "out-showcase" }
    : { cacheComponents: true, partialPrefetching: true }),
  poweredByHeader: false,
  experimental: {
    // AI calls (Ask AI) can take longer than the 30s default proxy timeout.
    proxyTimeout: 180_000,
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  ...(showcase ? {} : {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backendUrl}/api/:path*` }];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "X-Frame-Options", value: "DENY" },
        ],
      },
    ];
  },
  }),
};

export default nextConfig;
