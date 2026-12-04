import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const securityHeaders = {
  "Content-Security-Policy":
    "default-src 'self'; base-uri 'self'; form-action 'self'; object-src 'none'; " +
    "frame-ancestors 'none'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; " +
    "connect-src 'self' ws:",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
  "Referrer-Policy": "no-referrer",
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
};

const developmentSecurityHeaders = {
  ...securityHeaders,
  "Content-Security-Policy":
    "default-src 'self'; script-src 'self' 'sha256-Z2/iFzh9VMlVkEOar1f/oSHWwQk3ve1qk/C2WdsC4Xk='; " +
    "base-uri 'self'; form-action 'self'; object-src 'none'; frame-ancestors 'none'; " +
    "img-src 'self' data:; style-src 'self' 'unsafe-inline'; connect-src 'self' ws:",
};

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("/node_modules/recharts/") || id.includes("/node_modules/d3-")) {
            return "charts";
          }
        },
      },
    },
  },
  server: {
    port: 5173,
    headers: developmentSecurityHeaders,
    proxy: {
      "/api": "http://127.0.0.1:5000",
    },
  },
  preview: {
    headers: securityHeaders,
  },
});
