import { defineConfig } from "vite";

// 상대 경로로 빌드해야 data/*.json fetch가 미니앱 안에서도 맞게 동작해요.
export default defineConfig({
  base: "./",
});
