import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: false,
  output: "standalone",
  serverExternalPackages: ["@copilotkit/runtime"],
  turbopack: {
    root: __dirname,
  },
};

export default nextConfig;
