import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In dev, forward API calls to the FastAPI server so the browser sees one origin.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/ask": "http://localhost:8000",
      "/health": "http://localhost:8000",
    },
  },
});
