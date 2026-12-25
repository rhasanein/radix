import adapter from "@sveltejs/adapter-static";
import { sveltekit } from "@sveltejs/kit/vite";
import { defineConfig } from "vite";

// The page is built to plain files with relative links, so any static host can
// serve it from any folder.
export default defineConfig({
  plugins: [sveltekit({ adapter: adapter() })],
});
