import type { NextConfig } from "next";

const config: NextConfig = {
  transpilePackages: ["@grievancegrid/api-client"],
  poweredByHeader: false,
  devIndicators: false,
  async headers(){
    return [{source:"/:path*",headers:[
      {key:"X-Frame-Options",value:"DENY"},
      {key:"Content-Security-Policy",value:"frame-ancestors 'none'; base-uri 'self'; object-src 'none'"},
      {key:"X-Content-Type-Options",value:"nosniff"},
      {key:"Referrer-Policy",value:"no-referrer"},
      {key:"Permissions-Policy",value:"camera=(self), microphone=(self), geolocation=(self)"}
    ]}];
  },
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${process.env.GG_API_ORIGIN ?? "http://127.0.0.1:8000"}/api/v1/:path*`,
      },
    ];
  },
};

export default config;
