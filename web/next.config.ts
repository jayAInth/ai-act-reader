import type { NextConfig } from "next";

const config: NextConfig = {
  // Article links end with a slash since the first version. The API is called without one.
  trailingSlash: true,
  skipTrailingSlashRedirect: true,
  poweredByHeader: false,
  agentRules: false,
  devIndicators: false,
  turbopack: { root: import.meta.dirname },
  redirects: async () => [
    { source: "/evaluation", destination: "/how-it-works/", permanent: true },
    { source: "/evaluation/", destination: "/how-it-works/", permanent: true },
  ],
  headers: async () => [
    {
      source: "/:path*",
      headers: [
        { key: "x-content-type-options", value: "nosniff" },
        { key: "referrer-policy", value: "strict-origin-when-cross-origin" },
        { key: "x-frame-options", value: "DENY" },
      ],
    },
  ],
};

export default config;
