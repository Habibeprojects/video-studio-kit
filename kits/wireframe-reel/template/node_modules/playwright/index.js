// Film pages and kit templates require("playwright"). This hands them the studio's own copy (tools/node),
// whose Chromium the installer downloaded, so versions always match. STUDIO comes from tools/env.sh.
const path = require("path");
const fs = require("fs");
let studio = process.env.STUDIO;
if (!studio) { let d = __dirname; while (d !== path.dirname(d) && !fs.existsSync(path.join(d, "tools", "env.sh"))) d = path.dirname(d); studio = d; }
module.exports = require(path.join(studio, "tools", "node", "node_modules", "playwright"));
