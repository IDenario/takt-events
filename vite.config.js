import { defineConfig } from "vite";
import tailwindcss from "@tailwindcss/vite";
import fs from "node:fs";
export default defineConfig({
  base: "./",
  plugins: [
    tailwindcss(),
    {
      name: "offline",
      closeBundle() {
        if (!fs.existsSync("dist/assets")) return;
        const files = [
          "./",
          "index.html",
          "events.json",
          "manifest.webmanifest",
          "192.png",
          "512.png",
          ...fs.readdirSync("dist/assets").map((s) => "assets/" + s),
        ];
        fs.writeFileSync(
          "dist/sw.js",
          "const files=" +
            JSON.stringify(files) +
            ', version="takt-' +
            Date.now() +
            '";\n' +
            fs.readFileSync("worker.js"),
        );
      },
    },
  ],
});
