import { defineConfig } from "@apps-in-toss/web-framework/config";

export default defineConfig({
  // 앱인토스 콘솔에 등록한 appName과 같아야 업로드돼요.
  appName: "lhs03333-moneyflowsimulation",
  brand: {
    primaryColor: "#3182F6",
  },
  webView: {},
  permissions: [],
  webBundleDir: "dist",
});
