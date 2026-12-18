const test=require("node:test"),assert=require("node:assert/strict");
const {validateOrigin,safeRelativePath,childEnvironment}=require("../companion-host.cjs");
test("companion origin permits exact HTTPS and loopback HTTP only",()=>{assert.equal(validateOrigin("https://odeistudio.vercel.app"),"https://odeistudio.vercel.app");assert.equal(validateOrigin("http://127.0.0.1:3002"),"http://127.0.0.1:3002");for(const v of ["http://example.com","https://example.com/path","file:///tmp/app"])assert.throws(()=>validateOrigin(v))});
test("companion file bridge rejects traversal",()=>{assert.equal(safeRelativePath("src/main.ts"),"src/main.ts");assert.equal(safeRelativePath("src\\main.ts"),"src/main.ts");for(const v of ["","../secret","src/../secret","/etc/passwd","C:\\secret","a//b","a/./b","a\0b"])assert.throws(()=>safeRelativePath(v))});
test("companion child gets only required environment and public verification keys",()=>{const e=childEnvironment({PATH:"/usr/bin",ODEI_PATCH_APPROVAL_ISSUER:"https://api.example",ODEI_PATCH_APPROVAL_PUBLIC_KEYS:"{}",ODEI_PATCH_APPROVAL_PRIVATE_KEY:"secret",MONGODB_URI:"secret",API_SECRET:"secret"},"https://odeistudio.vercel.app",4321);assert.equal(e.PATH,"/usr/bin");assert.equal(e.ODEI_COMPANION_PORT,"4321");assert.equal(e.ODEI_PATCH_APPROVAL_PUBLIC_KEYS,"{}");assert.equal(e.ODEI_PATCH_APPROVAL_PRIVATE_KEY,undefined);assert.equal(e.MONGODB_URI,undefined);assert.equal(e.API_SECRET,undefined)});

const { CompanionHost } = require("../companion-host.cjs");
test("native patch application stays disabled unless issuer and pinned public keys are both configured", () => {
  const missingKeys = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: { ODEI_PATCH_APPROVAL_ISSUER: "https://api.example" } });
  const complete = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: { ODEI_PATCH_APPROVAL_ISSUER: "https://api.example", ODEI_PATCH_APPROVAL_PUBLIC_KEYS: "{}" } });
  assert.equal(missingKeys.allowPatchApply, false);
  assert.equal(complete.allowPatchApply, true);
});
test("read-only desktop workspaces reject apply challenges and patch writes", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  await assert.rejects(host.createApplyChallenge(), /read-only/);
  await assert.rejects(host.applyApprovedPatch({}), /not enabled/);
});
test("approved native patch bridge rejects unsafe paths and malformed file operations before transport", async () => {
  const host = new CompanionHost({ executablePath: "unused", origin: "https://odeistudio.vercel.app", environment: {} });
  host.access = "approval-gated";
  await assert.rejects(host.applyApprovedPatch({
    organizationId: "org", projectId: "project", proposalId: "proposal", proposalVersion: 1,
    challenge: "C".repeat(43), capability: "signed", files: [{
      path: "../outside.txt", operation: "update", base_sha256: "a".repeat(64),
      result_sha256: "b".repeat(64), content: "x",
    }],
  }), /traversal/);
});
test("partial signing configuration is omitted rather than starting a broken writable companion", () => {
  const env = childEnvironment({ ODEI_PATCH_APPROVAL_ISSUER: "https://api.example" }, "https://odeistudio.vercel.app", 8765);
  assert.equal(env.ODEI_PATCH_APPROVAL_ISSUER, undefined);
  assert.equal(env.ODEI_PATCH_APPROVAL_PUBLIC_KEYS, undefined);
});
