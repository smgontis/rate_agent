import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactStrictMode: false,
  serverExternalPackages: ["@copilotkit/runtime"],
  turbopack: {
    root: __dirname,
  },
};

export default nextConfig;
