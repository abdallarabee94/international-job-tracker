import test from "node:test";
import assert from "node:assert/strict";
import "../duplicates.js";
const {compare,find,link,parseLedger}=globalThis.CareerOSDuplicates;
const job=(company,title,url="",extra={})=>({company,title,url,...extra});

test("same company and title is the same job whatever the CV",()=>{
 assert.equal(compare(job("Acme Inc.","IT Support Agent (Remote)","",{cv:"a.pdf"}),job("ACME","IT Support Agent","",{cv:"b.pdf"})),"same");
 assert.equal(compare(job("Envision Employment Solutions","Customer Care Analyst"),job("Envision","Customer Care Analyst")),"same");
});
test("same link is the same job, tracking parameters ignored",()=>{
 assert.equal(compare(job("A","X","https://jobs.lever.co/acme/123/apply?utm_source=x"),job("B","Y","https://jobs.lever.co/acme/123")),"same");
 assert.notEqual(link("https://a.example/careers/?gh_jid=1"),link("https://a.example/careers/?gh_jid=2"));
 assert.equal(link("https://a.example/"),"");
});
test("level or region makes it similar, not the same",()=>{
 assert.equal(compare(job("Acme","IT Support Engineer Level 1"),job("Acme","IT Support Engineer Level 2")),"similar");
 assert.equal(compare(job("Acme","Customer Support Specialist Egypt"),job("Acme","Customer Support Specialist Egypt (Arabic)")),"similar");
});
test("other jobs and companies are not flagged",()=>{
 assert.equal(compare(job("Acme","IT Support Engineer"),job("Acme","Billing Agent")),"");
 assert.equal(compare(job("Acme","IT Support Engineer"),job("Other","IT Support Engineer")),"");
 assert.equal(compare(job("",""),job("","")),"");
});
test("an exact match wins over an earlier similar one",()=>{
 const r=find(job("Acme","IT Support Engineer Level 2"),[job("Acme","IT Support Engineer Level 1"),job("Acme","IT Support Engineer Level 2")]);
 assert.equal(r.match,"same");
});
test("ledger files are checked",()=>{
 assert.throws(()=>parseLedger('{"entries":[]}'));
 const l=parseLedger(JSON.stringify({format:"CareerOS-Applied-Ledger",entries:[{company:"A",title:"B",state:"applied"},{company:"A",title:"B",state:"released"},null]}));
 assert.equal(l.entries.length,1);
});
