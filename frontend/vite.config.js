import { defineConfig } from "vite"

export default defineConfig({
  build: {
    outDir: "../custom_components/basketiq/frontend",
    emptyOutDir: true,
    lib: { entry: "src.ts", formats: ["es"], fileName: () => "panel.js" },
  },
})
