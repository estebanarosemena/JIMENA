import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development, /api is forwarded to the backend, as nginx does in production.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { "/api": process.env.VITE_BACKEND_URL || "http://localhost:8000" },
  },
});
