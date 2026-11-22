import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev server on 127.0.0.1 only, forwarding the API and the images to the FastAPI backend.
const backend = "http://127.0.0.1:8790";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: { "/api": backend, "/images": backend },
  },
});
