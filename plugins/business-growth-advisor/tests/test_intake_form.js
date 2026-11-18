// Deterministic form serialization checks in a DOM stub; not a visual browser test.
'use strict';
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'../skills/industry-intake/assets/intake.html'),'utf8');
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
const nodes=new Map();
function node(){return {value:'',textContent:'',options:[],addEventListener(){},appendChild(x){this.options.push(x)},dispatchEvent(){},click(){}};}
const context={document:{getElementById(id){if(!nodes.has(id))nodes.set(id,node());return nodes.get(id)},createElement(){return node()}},window:{print(){}},console,JSON,Blob,URL,Event:class{}};
vm.createContext(context);vm.runInContext(script,context);
const build=(values,prior=null)=>{context.testValues=values;context.testPrior=prior;return JSON.parse(vm.runInContext('JSON.stringify(makeRecord(testValues,testPrior))',context));};
const values={business_name:'Synthetic Form Only',client_id:'synthetic-form',industry:'Professional services',goal:'Review scope'};
const fresh=build(values);assert.equal(fresh.schema_version,2);assert.equal(fresh.profile.goal,'Review scope');assert.equal(fresh.profile.period,undefined);
assert.throws(()=>build({...values,client_id:'../other'}));assert.throws(()=>build({...values,business_name:''}));
const prior={...fresh,version:7,metrics:[{id:'m1',name:'Revenue',actual:100}],decisions:[{decision:'Prior',reason:'Synthetic'}],profile:{...fresh.profile,constraints:{hours:4}}};
const resumed=build({...values,constraints:JSON.stringify({hours:4})},prior);
assert.deepEqual(resumed.metrics,prior.metrics);assert.deepEqual(resumed.decisions,prior.decisions);assert.equal(resumed.version,7);assert.deepEqual(resumed.profile.constraints,{hours:4});
assert.throws(()=>build({...values,client_id:'different-client'},prior));
assert(!/fetch\s*\(|XMLHttpRequest|localStorage/.test(script));
console.log('Form serialization, identity, history, object preservation and no-auto-upload checks passed. DOM stub only.');
