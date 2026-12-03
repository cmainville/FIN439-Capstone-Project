// Developer-only DOM smoke test. The deployed app has no Node dependency.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const app = {innerHTML: ''};
const listeners = {};
let simulationRequest = null;
const demo = {portfolio: {
  weights: {VTI:.4,VXUS:.25,XLE:.15,IWM:.05,IAU:.15},
  annual_return:.1374,volatility:.1327,drawdown:-.17,mandate_pass:true,
  mandate_reasons:[],benchmark:{ticker:'VTI'},sample:{start:'2021-01',end:'2026-09',source:'fixture'},
  hhi:.26,largest:['VTI',.4],direct_stock_weight:0,
  growth:[1,1.01],growth_dates:['2026-08','2026-09'],benchmark_growth:[1,1.02]
}, ibm:{value:182.29,price:231.4},names:{VTI:'Vanguard Total Stock Market ETF'}};
const context = vm.createContext({
  console, structuredClone, Intl, URLSearchParams,
  setTimeout,clearTimeout,performance:{now:()=>0},
  requestAnimationFrame:fn=>fn(),
  localStorage:{getItem:()=>null,setItem:()=>{}},
  sessionStorage:{getItem:()=>null,setItem:()=>{}},
  window:{Plotly:null},
  document:{getElementById:id=>id==='app'?app:null,addEventListener:(type,fn)=>{listeners[type]=fn},querySelector:()=>null,
            createElement:()=>({remove:()=>{}}),
            body:{append:()=>{}}},
  fetch:async (url,options)=>{if(url==='/api/simulate')simulationRequest=JSON.parse(options.body);return {ok:true,json:async()=>url==='/api/demo'?demo:url==='/api/research/ibm-sensitivity'?{value_per_share:170.18,margin_of_safety:-.3597}:url==='/api/simulate'?null:{connections:{}}}},
  AbortController
});
vm.runInContext(fs.readFileSync('webapp/static/app.js','utf8'),context);
setTimeout(async()=>{
  for (const page of ['Home','Dashboard','Portfolio','Research','Simulation','AI Assistant','Settings','Methodology']) {
    vm.runInContext(`state.page=${JSON.stringify(page)}; render()`,context);
    assert(app.innerHTML.includes('<main'), `${page} did not render`);
    assert(app.innerHTML.includes('data-page="Dashboard"'), `${page} lost navigation`);
  }
  vm.runInContext("state.page='Home';render()",context);
  assert(app.innerHTML.includes('Explore Demo') && app.innerHTML.includes('Build My Portfolio'), 'Home actions missing');
  vm.runInContext("state.mode='Live';state.page='Dashboard';render()",context);
  assert(app.innerHTML.includes('Build from your preferences'), 'Live empty state missing');
  vm.runInContext(`state.page='Research';state.researchTicker='AAPL';state.research={ticker:'AAPL',name:'Apple',classification:'Stock',warnings:[],source:'SEC',retrieved_at:'2026-12-01',ai_research:{delivery:'private_cache',validated:{findings:[{kind:'business_model',claim:'Sells devices',evidence_id:'SEC-AAPL-id',excerpt:'Device filing passage',material:true}]},source_metadata:{}}};render()`,context);
  assert(app.innerHTML.includes('Business model') && app.innerHTML.includes('Principal risks'), 'Research sections missing');
  assert(app.innerHTML.includes('Research report is incomplete'), 'Missing research evidence not disclosed');
  vm.runInContext(`state.research.preliminary_valuation={ticker:'AAPL',review_status:'preliminary_unapproved',range:{bear:80,base:100,bull:120},valuation:{value_per_share:100,valuation_upside:-.2,enterprise_value:1000,debt:100,equity_value:900,margin_of_safety:-.25,forecast:[]}};state.research.valuation_preparation={recovery:{depreciation_amortization:{status:'constructed_estimate',value:4000000,definition:'Same-period SEC components',source_ids:['SEC-AAPL-da']}},forecast:{drivers:{growth:{value:.05,rationale:'Historical growth',source_ids:['SEC-AAPL-revenue'],limitation:'Future uncertainty'}},model:'fixture',delivery:'private_cache'},missing:[]};render()`,context);
  assert(app.innerHTML.includes('Preliminary valuation') && app.innerHTML.includes('constructed_estimate'), 'Preliminary valuation evidence missing');
  vm.runInContext(`state.research.suggestions={ready_to_approve:false};state.researchInputs={debt_millions:78.114,working_capital_millions:1.5,operating_cash_reserve_millions:2,tax_rate:.22,wacc:.09,terminal_growth:.025};render()`,context);
  for(const [id,value] of [['dcf-debt_millions','78.114'],['dcf-working_capital_millions','1.5'],['dcf-operating_cash_reserve_millions','2'],['dcf-tax_rate','22.00']])
    assert(app.innerHTML.includes(`id="${id}" type="number" value="${value}"`), `${id} did not receive prepared input`);
  vm.runInContext(`state.research.valuation_preparation.valuation_failure='Nonpositive terminal FCFF';state.research.suggestions.ready_to_approve=false;render()`,context);
  assert(app.innerHTML.includes('Calculation blocked') && app.innerHTML.includes('Nonpositive terminal FCFF'), 'Financial calculation failure was not explained');
  assert(!app.innerHTML.includes('classification, annual data or quote'), 'Unrelated missing-input diagnosis shown for failed DCF');
  vm.runInContext(`state.mode='Demo';state.page='Research';state.research={ticker:'IBM',name:'IBM',valuation:{as_of:'2026-09-01',base:182.29},recorded_ai:{attempts:[]}};state.ibmSensitivity={value_per_share:182.29,margin_of_safety:-.2694};state.ibmWaccShift=0;state.ibmTerminal=2.5;render()`,context);
  const fields = {'ibm-wacc-shift':{value:'0'},'ibm-terminal':{value:'2'},
    'ibm-sensitivity-status':{innerHTML:''},'ibm-last-result':{dataset:{},querySelectorAll:()=>[{textContent:''},{textContent:''}]}};
  context.document.getElementById=id=>id==='app'?app:fields[id]||null;
  listeners.input({target:{id:'ibm-terminal',value:'2',matches:()=>false}});
  assert.strictEqual(vm.runInContext('state.ibmInputsDirty',context),true,'Edited input did not stale the result');
  assert(fields['ibm-sensitivity-status'].innerHTML.includes('Recalculation needed'), 'Stale notice missing');
  assert.strictEqual(fields['ibm-last-result'].dataset.outdated,'true','Last result not marked outdated');
  vm.runInContext('render()',context);
  assert(app.innerHTML.includes('Last calculated base value · outdated'), 'Stale result lost its label');
  vm.runInContext(`navigate('Simulation')`,context);
  assert.strictEqual(vm.runInContext('state.page',context),'Research','Stale result transferred into Simulation');
  await listeners.click({target:{closest:selector=>selector==='[data-action]'?{dataset:{action:'recalc-ibm'}}:null}});
  assert.strictEqual(vm.runInContext('state.ibmInputsDirty',context),false,'Recalculation did not clear stale status');
  assert(app.innerHTML.includes('Edited base value') && app.innerHTML.includes('$170.18'), 'Recalculated result not displayed');
  await vm.runInContext(`state.page='Simulation';evaluateSimulation()`,context);
  assert.strictEqual(simulationRequest.terminal_growth_percent,2,'Simulation did not receive calculated terminal growth');
  assert.strictEqual(simulationRequest.wacc_shift_points,0,'Simulation did not receive calculated WACC shift');
  context.document.getElementById=id=>id==='app'?app:null;
  vm.runInContext(`state.page='AI Assistant';state.mode='Live';state.conversation=[
    {role:'user',text:'What does the filing say?',context:assistantContext().key},
    {role:'assistant',context:assistantContext().key,record:{model:'fixture',
      validated:{findings:[{kind:'summary',claim:'Demand conditions warrant review',evidence_id:'SEC-AAPL-risk',excerpt:'Dated filing passage',metrics:{}}],
      rejected:[{reason:'numerical prose must use a verified metric ID instead',material:true}],unresolved_material:true},
      evidence:{'SEC-AAPL-risk':'Dated filing passage'},attempts:[{prompt:'fixture prompt',response:'fixture response'}]}}
  ];render()`,context);
  assert(app.innerHTML.includes('Ask AI') && app.innerHTML.includes('New Conversation'), 'Conversation controls missing');
  assert(app.innerHTML.includes('Demand conditions warrant review'), 'Supported finding missing from answer');
  assert(!app.innerHTML.includes('Active Context'), 'Legacy context panel remains');
  assert(app.innerHTML.includes('<details') && app.innerHTML.includes('Validation and review'), 'Evidence panels missing');
  assert(!app.innerHTML.split('<div class="answer-evidence">')[0].includes('numerical prose'), 'Technical rejection exposed in primary answer');
  vm.runInContext(`state.researchTicker='MSFT';render()`,context);
  assert(app.innerHTML.includes('Investment context changed'), 'Changed investment context was not marked');
  await listeners.click({target:{closest:selector=>selector==='[data-action]'?{dataset:{action:'new-conversation'}}:null}});
  assert.strictEqual(vm.runInContext('state.conversation.length',context),0,'New Conversation did not clear history');
  assert(app.innerHTML.includes('What would you like to examine?'), 'Conversation reset empty state missing');
  assert.strictEqual(vm.runInContext(`formatVerifiedMetric({value:2942000000,unit:'USD',definition:'revenue'})`,context),'$2.94B');
  assert.strictEqual(vm.runInContext(`formatVerifiedMetric({value:.146,unit:'fraction',definition:'historical volatility'})`,context),'14.6%');
  assert.strictEqual(vm.runInContext(`formatVerifiedMetric({value:.146,unit:'fraction',definition:'unitless ratio'})`,context),'0.146');
  console.log('Eight pages, conversation UI, collapsed evidence, reset state and financial formatting passed in the DOM harness.');
},0);
