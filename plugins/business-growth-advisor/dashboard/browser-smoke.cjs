/* Isolated Chromium smoke tests: no Auth0 credentials, production traffic, or live records. */
const { chromium } = require("playwright");
const http = require("node:http");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const root = process.argv[2] ? path.resolve(process.argv[2]) : __dirname;
const production = fs.readFileSync(path.join(root,"index.html"),"utf8").includes('data-bga-environment="production"');
const record = {schema_version:2,client_id:"synthetic-browser-client",profile:{business_name:"Synthetic Browser Client"},intake:{primary_challenge:"Unverified lead follow-up",capacity:"Unknown"}};
let saved = null;
let version = 1;
const server = http.createServer((req,res)=>{
  const pathname = new URL(req.url,"http://localhost").pathname;
  if(pathname.startsWith("/api/")){
    res.setHeader("Content-Type","application/json");
    if(req.headers.authorization!=="Bearer synthetic-browser-token"){res.writeHead(401);return res.end("{}");}
    if(pathname==="/api/v1/clients"&&req.method==="GET")return res.end(JSON.stringify({items:[{client_id:record.client_id,business_name:record.profile.business_name,record_version:version}]}));
    if(pathname==="/api/v1/clients/"+record.client_id&&req.method==="GET")return res.end(JSON.stringify(saved||record));
    if(pathname==="/api/v1/clients/"+record.client_id&&req.method==="PUT"){
      if(req.headers["if-match"]!==String(version)){res.writeHead(409);return res.end("{}");}
      let body="";req.on("data",c=>body+=c);req.on("end",()=>{saved=JSON.parse(body);version++;res.end(JSON.stringify({client_id:record.client_id,record_version:version}));});return;
    }
    res.writeHead(404);return res.end("{}");
  }
  const file=pathname==="/app.js"?"app.js":"index.html";
  res.setHeader("Content-Type",file.endsWith(".js")?"application/javascript":"text/html");
  res.end(fs.readFileSync(path.join(root,file)));
});
(async()=>{
 await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
 const base="http://127.0.0.1:"+server.address().port;
 const browser=await chromium.launch({headless:true});
 try{
  const page=await browser.newPage();
  const errors=[];page.on("pageerror",e=>errors.push(e.message));
  await page.goto(base);
  assert.equal(await page.title(),"Business Growth Advisor");
  assert.equal(await page.locator("#clients-panel").isVisible(),false);
  assert.equal(await page.locator("#login-button").isVisible(),true);
  const authorization = page.waitForRequest("https://dev-qh3bxdit2ii2d1r0.us.auth0.com/authorize?*");
  await page.route("https://dev-qh3bxdit2ii2d1r0.us.auth0.com/authorize?*",route=>route.fulfill({status:200,body:"Synthetic authorization"}));
  await page.locator("#login-button").click();
  const login = new URL((await authorization).url()).searchParams;
  assert.equal(login.get("client_id"), production ? "hjdP1pOm3UN3A7NCLLZUcbTgeVmS1xNm" : "yPg2TDLTDZJ9bLoPrli3dZGR298Su3ff");
  assert.equal(login.get("audience"), production ? "https://advisor.smartwebadvisors.com/api" : "https://api.smartwebadvisors.com/bga");
  assert.equal(login.get("connection"), production ? "bga-production-google" : null);
  assert.equal(login.get("redirect_uri"), base+"/callback");
  assert.equal(login.get("code_challenge_method"), "S256");
  await page.goto(base);
  // Synthetic OAuth callback exercises browser PKCE state handling, not live Auth0.
  await page.route("https://dev-qh3bxdit2ii2d1r0.us.auth0.com/oauth/token",route=>route.fulfill({status:200,contentType:"application/json",body:JSON.stringify({access_token:"synthetic-browser-token",expires_in:3600})}));
  await page.evaluate(()=>{sessionStorage.setItem("bga_oauth_state","synthetic-state");sessionStorage.setItem("bga_pkce_verifier","synthetic-verifier");});
  await page.goto(base+"/callback?code=synthetic-code&state=synthetic-state");
  await page.getByRole("button",{name:/Synthetic Browser Client/}).click();
  await page.locator("#suggest-assessment").click();
  assert.match(await page.locator('[name="unknowns"]').inputValue(),/Unanswered intake fields/);
  assert.equal(await page.locator('[name="p1_owner"]').inputValue(),"");
  for(let i=1;i<=3;i++)await page.locator('[name="p'+i+'_owner"]').fill("Test Consultant");
  await page.locator('[name="reviewed"]').check();
  await page.locator("#assessment-submit").click();
  await page.getByRole("status").getByText(/saved as record version 2/).waitFor();
  assert.equal(saved.extensions.consultant_assessment.priorities.length,3);
  assert.equal(saved.client_id,record.client_id);
  assert.equal(saved.intake.capacity,"Unknown");
  assert.deepEqual(errors,[]);
  console.log("PASS: Chromium validated "+(production?"production":"staging")+" authorization settings, synthetic OAuth callback, client workflow and reviewed save.");
 }finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;server.close();});
