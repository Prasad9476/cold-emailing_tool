// Smoke tests for index.html. Setup: npm i jsdom   Run: node tests/smoke.test.js
const { JSDOM } = require("jsdom");
const fs = require("fs");
const path = require("path");

const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const dom = new JSDOM(html, { runScripts: "dangerously", url: "https://example.test/", pretendToBeVisual: true });
const w = dom.window;
w.scrollTo = () => {};
w.alert = () => {};

let fail = 0;
const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fail++; };
const ev = s => w.eval(s);
const errs = [];
w.addEventListener("error", e => errs.push(e.message));

ok(ev("S.length") >= 20, "dataset has " + ev("S.length") + " startups");
ok(ev("new Set(S.map(s=>s.id)).size") === ev("S.length"), "startup ids are unique");
ok(ev("S.every(s=>s.d&&s.tags&&s.tags.length&&s.founders&&s.founders.length)"), "every startup has domain, tags, founders");
ok(ev("S.every(s=>s.founders.every(f=>f.n&&f.r&&f.col&&/^https:\\/\\//.test(f.source)))"), "every founder has name, role, college, https source");
ok(ev("S.every(s=>s.d in SIG)"), "every startup domain has a domain signal");
ok(ev("esc('<img src=x onerror=1>\"\\'')").indexOf("<") === -1, "esc() neutralises HTML");
ok(ev("csvCell('=CMD()')").indexOf("'=") !== -1, "csvCell() neutralises formulas");
ok(ev("isValidEmail('not-an-email')") === false && ev("isValidEmail('a@b.in')") === true, "isValidEmail()");
ev("st.p.cv = SAMPLE_CV; extract(SAMPLE_CV);");
ok(!!ev("st.p.college"), "extract() found a college: " + ev("st.p.college"));
const r = ev("rank().slice(0,3).map(o=>o.f.n+':'+o.why.length)");
ok(r.length === 3, "rank() returns results, top 3 = " + r.join(", "));
ok(ev("rank().every(o=>o.why&&o.why.length>0)"), "every ranked row has a reason");
ev("go(1)");
ok(w.document.querySelectorAll("#v .card").length > 0, "People screen renders cards");
ok(errs.length === 0, "no script errors" + (errs.length ? ": " + errs[0] : ""));

process.exit(fail ? 1 : 0);
