import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  transpilePackages: [
    "@opencollege/api-client",
    "@opencollege/i18n",
    "@opencollege/shared",
  ],
  eslint: {
    ignoreDuringBuilds: true,
  },
  async rewrites() {
    return [
      {
        source: "/backend/:path*",
        destination: "http://127.0.0.1:8000/:path*",
      },
    ];
  },
};

export default nextConfig;
