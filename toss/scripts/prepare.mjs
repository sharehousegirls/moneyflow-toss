// web/ 의 화면과 데이터를 미니앱 빌드용으로 복사해요. web/index.html 이 원본이고 여기서는 고치지 않아요.
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(dirname(fileURLToPath(import.meta.url)));
const web = join(here, "..", "web");

let html = readFileSync(join(web, "index.html"), "utf8");
html = html.replace("</body>", '<script type="module" src="./src/toss.js"></script>\n</body>');
writeFileSync(join(here, "index.html"), html);

rmSync(join(here, "public", "data"), { recursive: true, force: true });
mkdirSync(join(here, "public"), { recursive: true });
cpSync(join(web, "data"), join(here, "public", "data"), { recursive: true });
console.log("web/index.html, web/data → toss/ 복사 완료");
