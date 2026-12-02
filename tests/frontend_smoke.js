// Developer-only DOM smoke test. The deployed app has no Node dependency.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

const app = {innerHTML: ''};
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
  window:{Plotly:null},
  document:{getElementById:id=>id==='app'?app:null,addEventListener:()=>{},querySelector:()=>null,
            body:{append:()=>{}}},
  fetch:async url=>({ok:true,json:async()=>url==='/api/demo'?demo:{connections:{}}}),
  AbortController
});
vm.runInContext(fs.readFileSync('webapp/static/app.js','utf8'),context);
setTimeout(()=>{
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
  assert(app.innerHTML.includes('No source-supported finding available'), 'Missing research evidence not disclosed');
  vm.runInContext(`state.research.preliminary_valuation={ticker:'AAPL',review_status:'preliminary_unapproved',range:{bear:80,base:100,bull:120},valuation:{value_per_share:100,valuation_upside:-.2,enterprise_value:1000,debt:100,equity_value:900,margin_of_safety:-.25,forecast:[]}};state.research.valuation_preparation={recovery:{depreciation_amortization:{status:'constructed_estimate',value:4000000,definition:'Same-period SEC components',source_ids:['SEC-AAPL-da']}},forecast:{drivers:{growth:{value:.05,rationale:'Historical growth',source_ids:['SEC-AAPL-revenue'],limitation:'Future uncertainty'}},model:'fixture',delivery:'private_cache'},missing:[]};render()`,context);
  assert(app.innerHTML.includes('Preliminary valuation') && app.innerHTML.includes('constructed_estimate'), 'Preliminary valuation evidence missing');
  console.log('Eight pages render in the DOM harness; Home and Demo/Live navigation present.');
},0);
