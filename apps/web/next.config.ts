import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Mode 1: Static HTML/CSS/JS export for classic Firebase Hosting
  output: "export",
  images: {
    unoptimized: true,
  },
};

export default nextConfig;
