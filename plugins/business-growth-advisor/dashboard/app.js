/* Auth0 SPA authorization code + PKCE. No client secret or tokens in persistent storage. */
"use strict";
const AUTH_DOMAIN="dev-qh3bxdit2ii2d1r0.us.auth0.com";
const production = document.documentElement.dataset.bgaEnvironment === "production";
const CLIENT_ID = production ? "hjdP1pOm3UN3A7NCLLZUcbTgeVmS1xNm" : "yPg2TDLTDZJ9bLoPrli3dZGR298Su3ff";
const AUDIENCE = production ? "https://advisor.smartwebadvisors.com/api" : "https://api.smartwebadvisors.com/bga";
const CALLBACK=window.location.origin+"/callback";
const API_BASE=window.location.origin+"/api";
const encoder=new TextEncoder();
let accessToken=null;
let tokenExpiry=0;
let selectedClient=null;
function base64url(bytes){let binary="";for(const b of bytes)binary+=String.fromCharCode(b);return btoa(binary).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");}
function randomValue(){return base64url(crypto.getRandomValues(new Uint8Array(32)));}
async function challenge(verifier){return base64url(new Uint8Array(await crypto.subtle.digest("SHA-256",encoder.encode(verifier))));}
function show(message){const status=document.getElementById("auth-status");if(status)status.textContent=message;}
function setAuthenticated(value){document.getElementById("login-button").hidden=value;document.getElementById("logout-button").hidden=!value;document.getElementById("clients-panel").hidden=!value;}
async function login(){
 const verifier=randomValue(),state=randomValue();
 sessionStorage.setItem("bga_pkce_verifier",verifier);sessionStorage.setItem("bga_oauth_state",state);
 const url=new URL("https://"+AUTH_DOMAIN+"/authorize");
 for(const [key,value] of Object.entries({response_type:"code",client_id:CLIENT_ID,redirect_uri:CALLBACK,scope:"openid profile email read:clients write:clients",audience:AUDIENCE,code_challenge_method:"S256",code_challenge:await challenge(verifier),state}))url.searchParams.set(key,value);
 if (production) url.searchParams.set("connection", "bga-production-google");
 location.assign(url.toString());
}
async function callback(){
 const params=new URLSearchParams(location.search);
 const error=params.get("error");if(error)throw new Error("Authentication failed: "+error);
 const state=sessionStorage.getItem("bga_oauth_state"),verifier=sessionStorage.getItem("bga_pkce_verifier"),code=params.get("code");
 sessionStorage.removeItem("bga_oauth_state");sessionStorage.removeItem("bga_pkce_verifier");
 if(!state||!verifier||!code||params.get("state")!==state)throw new Error("Invalid or expired login attempt");
 const body=new URLSearchParams({grant_type:"authorization_code",client_id:CLIENT_ID,code,code_verifier:verifier,redirect_uri:CALLBACK});
 const response=await fetch("https://"+AUTH_DOMAIN+"/oauth/token",{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body,cache:"no-store"});
 if(!response.ok)throw new Error("Token exchange failed ("+response.status+")");
 const result=await response.json();if(!result.access_token||!result.expires_in)throw new Error("Incomplete authentication response");
 accessToken=result.access_token;tokenExpiry=Date.now()+result.expires_in*1000;
 history.replaceState({},"",location.origin+"/");
 show("Signed in. Loading authorized clients…");
 try {
  await loadClients();
  if (accessToken) setAuthenticated(true);
 } catch (error) {
  accessToken = null;
  tokenExpiry = 0;
  setAuthenticated(false);
  throw error;
 }
}
async function loadClients(){
 if(!accessToken||Date.now()>=tokenExpiry){accessToken=null;setAuthenticated(false);show("Your session expired. Sign in again.");return;}
 const response=await fetch(API_BASE+"/v1/clients?limit=50",{headers:{Authorization:"Bearer "+accessToken},cache:"no-store"});
 if(response.status===401||response.status===403)throw new Error("API authorization denied. Check your workspace claim and permissions.");
 if(!response.ok)throw new Error("Client API unavailable ("+response.status+"). No records were changed.");
 const result=await response.json();if(!Array.isArray(result.items))throw new Error("Unexpected client response");
 selectedClient=null;document.getElementById("assessment-form").hidden=true;const list=document.getElementById("clients");list.replaceChildren();document.getElementById("client-detail").replaceChildren();
 for(const item of result.items){const li=document.createElement("li");const button=document.createElement("button");button.type="button";button.textContent=(item.business_name||item.client_id)+" — "+item.client_id;button.addEventListener("click",()=>loadClient(item.client_id,item.record_version).catch(e=>show(e.message)));li.append(button);list.append(li);}
 show(result.items.length+" authorized client(s) loaded.");
}
async function loadClient(clientId,recordVersion){
 if(!accessToken||Date.now()>=tokenExpiry){accessToken=null;setAuthenticated(false);show("Your session expired. Sign in again.");return;}
 const response=await fetch(API_BASE+"/v1/clients/"+encodeURIComponent(clientId),{headers:{Authorization:"Bearer "+accessToken},cache:"no-store"});
 if(response.status===401||response.status===403)throw new Error("API authorization denied.");
 if(!response.ok)throw new Error("Unable to load client ("+response.status+").");
 const record=await response.json();
 if(record.client_id!==clientId)throw new Error("Client identity mismatch in API response.");
 selectedClient={record,recordVersion};
 const detail=document.getElementById("client-detail");detail.replaceChildren();
 const heading=document.createElement("h3");heading.textContent=record.profile?.business_name||clientId;
 const description=document.createElement("p");description.textContent="Client ID: "+clientId+" · Schema version: "+record.schema_version;
 const pre=document.createElement("pre");pre.style.whiteSpace="pre-wrap";pre.style.overflowWrap="anywhere";pre.textContent=JSON.stringify(record,null,2);
 detail.append(heading,description,pre);populateAssessment(record);show("Client record loaded. Review the assessment draft before saving.");
}
async function createClient(event){
 event.preventDefault();
 const form=document.getElementById("intake-form"),submit=document.getElementById("intake-submit");
 if(!accessToken||Date.now()>=tokenExpiry){accessToken=null;setAuthenticated(false);show("Your session expired. Sign in again.");return;}
 const data=new FormData(form),id=String(data.get("client_id")||"").trim(),name=String(data.get("business_name")||"").trim();
 if(!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(id)||id.length>64){show("Client ID must be lowercase letters, numbers, and single hyphens (max 64).");return;}
 if(!name){show("Business name is required.");return;}
 const intake={};
 for(const field of ["industry","primary_challenge","inquiry_process","follow_up_process","capacity","profitability","goals"]){
  const value=String(data.get(field)||"").trim();if(value)intake[field]=value;
 }
 const record={schema_version:2,client_id:id,profile:{business_name:name,mode:"consultant"},intake};
 submit.disabled=true;
 try{
  const response=await fetch(API_BASE+"/v1/clients",{method:"POST",headers:{"Authorization":"Bearer "+accessToken,"Content-Type":"application/json"},body:JSON.stringify(record),cache:"no-store"});
  if(response.status===409)throw new Error("That client ID already exists. No record was overwritten.");
  if(response.status===401||response.status===403)throw new Error("Authorization denied. Sign in with write:clients permission.");
  if(!response.ok)throw new Error("Client was not saved ("+response.status+").");
  form.reset();await loadClients();show("New intake record saved. Assessment and priorities have not been generated.");
 }catch(error){show(error.message);}
 finally{submit.disabled=false;}
}
function populateAssessment(record){
 const form=document.getElementById("assessment-form");
 form.hidden=false;
 form.elements.namedItem("reviewed").checked=false;
 const fields=["diagnosis_summary","evidence","unknowns"];
 for(const field of fields)form.elements.namedItem(field).value="";
 for(let i=1;i<=3;i++){
  for(const field of ["problem","action","owner","due_date","review_date","metric","stop_condition"])
   form.elements.namedItem("p"+i+"_"+field).value="";
 }
 const existing=record.extensions?.consultant_assessment;
 if(existing){
  for(const field of fields)form.elements.namedItem(field).value=existing[field]||"";
  for(let i=1;i<=3;i++){
   const priority=existing.priorities?.[i-1]||{};
   for(const field of ["problem","action","owner","due_date","review_date","metric","stop_condition"])
    form.elements.namedItem("p"+i+"_"+field).value=priority[field]||"";
  }
 }else{
  form.elements.namedItem("evidence").value=Object.entries(record.intake||{}).map(([key,value])=>key+": "+value).join("\n");
 }
}
function suggestAssessment(){
 if(!selectedClient){show("Select a client before preparing suggestions.");return;}
 const form=document.getElementById("assessment-form");
 const intake=selectedClient.record.intake||{};
 const known=Object.entries(intake).filter(([,value])=>typeof value==="string"&&value.trim());
 const unknown=["primary_challenge","inquiry_process","follow_up_process","capacity","profitability","goals"].filter(key=>!String(intake[key]||"").trim());
 const lines=known.map(([key,value])=>key.replaceAll("_"," ")+": "+value);
 const suggestions=[
  {problem:"Inquiry-to-booking process needs verification",action:"Map inquiries, response times, follow-up, and booked jobs using actual records",metric:"Inquiry count, booked count, and verified booking rate",stop_condition:"Pause changes if records or available capacity cannot be confirmed"},
  {problem:"Job profitability is not yet verified",action:"Review recent jobs for revenue, direct costs, and contribution margin",metric:"Verified margin by job or service",stop_condition:"Pause pricing decisions until costs and margins are supported"},
  {problem:"Growth capacity and goals need confirmation",action:"Confirm available hours, delivery capacity, and a measurable 30-day goal",metric:"Available capacity and agreed goal baseline",stop_condition:"Do not increase demand if delivery capacity is unknown"}
 ];
 form.elements.namedItem("diagnosis_summary").value="Preliminary review required. The client intake identifies: "+(intake.primary_challenge||"no confirmed primary challenge")+". These are investigation priorities, not verified diagnoses.";
 form.elements.namedItem("evidence").value=lines.length?lines.join("\n"):"No intake answers were provided beyond the business profile.";
 form.elements.namedItem("unknowns").value=unknown.length?"Unanswered intake fields: "+unknown.join(", "):"Verify all intake claims against records before drawing conclusions.";
 for(let i=1;i<=3;i++){
  const item=suggestions[i-1];
  for(const field of ["problem","action","metric","stop_condition"])form.elements.namedItem("p"+i+"_"+field).value=item[field];
  for(const field of ["owner","due_date","review_date"])form.elements.namedItem("p"+i+"_"+field).value="";
 }
 form.elements.namedItem("reviewed").checked=false;
 show("Rule-based investigation draft prepared. Not AI-generated or saved. Verify evidence, assign owners and dates, then review before saving.");
}
async function saveAssessment(event){
 event.preventDefault();
 const form=document.getElementById("assessment-form"),button=document.getElementById("assessment-submit");
 if(!selectedClient){show("Select a client first.");return;}
 if(!form.elements.namedItem("reviewed").checked){show("Confirm consultant review before saving.");return;}
 if(!accessToken||Date.now()>=tokenExpiry){accessToken=null;setAuthenticated(false);show("Session expired. Sign in again.");return;}
 const data=new FormData(form),priorities=[];
 for(let i=1;i<=3;i++){
  const item={priority:"P"+i};
  for(const field of ["problem","action","owner","due_date","review_date","metric","stop_condition"])item[field]=String(data.get("p"+i+"_"+field)||"").trim();
  if(!item.problem||!item.action||!item.owner||!item.metric||!item.stop_condition){show("All three priorities need a problem, action, owner, metric, and stop condition.");return;}
  priorities.push(item);
 }
 const assessment={status:"consultant-reviewed",diagnosis_summary:String(data.get("diagnosis_summary")||"").trim(),evidence:String(data.get("evidence")||"").trim(),unknowns:String(data.get("unknowns")||"").trim(),priorities};
 if(!assessment.diagnosis_summary){show("Add an assessment summary before saving.");return;}
 const {record,recordVersion}=selectedClient;
 const updated={...record,extensions:{...(record.extensions||{}),consultant_assessment:assessment}};
 button.disabled=true;
 try{
  const response=await fetch(API_BASE+"/v1/clients/"+encodeURIComponent(record.client_id),{method:"PUT",headers:{"Authorization":"Bearer "+accessToken,"Content-Type":"application/json","If-Match":String(recordVersion)},body:JSON.stringify(updated),cache:"no-store"});
  if(response.status===409)throw new Error("Another change was saved. Reload this client before editing; nothing was overwritten.");
  if(response.status===401||response.status===403)throw new Error("Authorization denied. No changes saved.");
  if(!response.ok)throw new Error("Assessment not saved ("+response.status+").");
  const result=await response.json();
  selectedClient={record:updated,recordVersion:result.record_version};
  form.elements.namedItem("reviewed").checked=false;
  show("Consultant-reviewed assessment and three priorities saved as record version "+result.record_version+".");
 }catch(error){show(error.message);}
 finally{button.disabled=false;}
}
function logout(){accessToken=null;tokenExpiry=0;sessionStorage.removeItem("bga_pkce_verifier");sessionStorage.removeItem("bga_oauth_state");setAuthenticated(false);selectedClient=null;document.getElementById("assessment-form").hidden=true;document.getElementById("clients").replaceChildren();document.getElementById("client-detail").replaceChildren();show("Signed out locally.");const url=new URL("https://"+AUTH_DOMAIN+"/v2/logout");url.searchParams.set("client_id",CLIENT_ID);url.searchParams.set("returnTo",location.origin);location.assign(url.toString());}
document.getElementById("login-button").addEventListener("click",()=>login().catch(e=>show(e.message)));
document.getElementById("logout-button").addEventListener("click",logout);
document.getElementById("intake-form").addEventListener("submit",createClient);
document.getElementById("assessment-form").addEventListener("submit",saveAssessment);
document.getElementById("suggest-assessment").addEventListener("click",suggestAssessment);
if(location.pathname==="/callback")callback().catch(e=>{history.replaceState({},"",location.origin+"/");show(e.message);});
else if(new URLSearchParams(location.search).has("code")){history.replaceState({},"",location.origin+"/");show("Unexpected authentication response path.");}
else show(production ? "Sign in with your work Google account." : "Sign in to access your consulting workspace.");
