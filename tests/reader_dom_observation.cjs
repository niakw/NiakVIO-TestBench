#!/usr/bin/env node
'use strict';
// Bounded, generic browser DOM witness. Observe the source-owned page and a
// selected reader's iframe; do not request the external iframe/media document.
// Never print raw player URLs, responses, cookies, HTML or signed parameters.
const assert=require('node:assert/strict');

function projectedIframe(raw, base, expectedId, expectedType) {
  try {
    const url=new URL(String(raw||''),base);
    if(!['https:','http:'].includes(url.protocol)) return null;
    const type=expectedType==='movie'?'movie':'tv';
    const parts=url.pathname.split('/').filter(Boolean);
    const exactId=String(expectedId);
    // Reject incidental appearances in other IDs or unrelated query parameters.
    const idPosition=parts.findIndex(x=>x===exactId);
    const mediaPosition=parts.findIndex(x=>x===type);
    const paired=mediaPosition>=0&&idPosition===mediaPosition+1;
    return {
      host:url.hostname.toLowerCase().slice(0,120),
      shape:paired?url.pathname.replace('/'+exactId,'/{tmdbId}').slice(0,160):'unmatched',
      mediaIdentityMatched:paired,
      protocolRelative:String(raw||'').startsWith('//'),
    };
  }catch{return null;}
}

function checkFixtureParser() {
  const base='https://catalogue.example/movies/969681';
  assert.equal(projectedIframe('//reader.example/embed/movie/969681',base,'969681','movie').mediaIdentityMatched,true);
  assert.equal(projectedIframe('//reader.example/embed/movie/969680',base,'969681','movie').mediaIdentityMatched,false);
  assert.equal(projectedIframe('//reader.example/embed/tv/969681',base,'969681','movie').mediaIdentityMatched,false);
  assert.equal(projectedIframe('javascript:alert(1)',base,'969681','movie'),null);
  assert.equal(projectedIframe('//reader.example/embed/movie/1969681',base,'969681','movie').mediaIdentityMatched,false);
}
checkFixtureParser();

async function main(){
  if(process.argv[2]==='--self-test'){
    console.log(JSON.stringify({parser:'pass',negativeControls:4,nativePlayback:false}));
    return;
  }
  const [site,tmdbId,label,mediaType]=process.argv.slice(2);
  assert(/^https:\/\/[^?#]+$/i.test(site||''),'one explicit HTTPS detail URL is required');
  assert(/^[1-9][0-9]{0,11}$/.test(tmdbId||''),'expected numeric TMDB identity');
  assert(['movie','tv'].includes(mediaType),'expected media namespace');
  assert(/^Server\s+[1-9][0-9]{0,2}$/i.test(label||''),'server label must be bounded');
  const sourceOrigin=new URL(site).origin;
  const { chromium }=require('playwright-core');
  let browser;
  const summary={observer:'reader_dom_v1',status:'not_started',sourceHost:new URL(site).hostname,
    sourcePathShape:new URL(site).pathname.replace('/'+tmdbId,'/{tmdbId}'),
    expectedMediaType:mediaType,selectedLabel:label,
    selectedLabelVisible:false,selectionAttempted:false,selectionSucceeded:false,
    httpStatus:null,iframeCount:0,identityBoundIframeCount:0,
    iframeSources:[],mediaDownloaded:false,nativePlayback:false,
    publicationAuthority:false};
  try{
    const executablePath=process.env.CHROME_BIN;
    if(!executablePath) throw new Error('BROWSER_NOT_AVAILABLE');
    browser=await chromium.launch({executablePath,headless:true,
      args:['--no-sandbox','--disable-dev-shm-usage']});
    const page=await browser.newPage({viewport:{width:1366,height:900}});
    page.setDefaultTimeout(7500);
    // Observe React/Next hydration, without navigating to third-party players.
    await page.route('**/*',route=>{
      const request=route.request();
      const resource=request.resourceType();
      const next=request.url();
      let crossDocument=false;
      try{crossDocument=resource==='document'&&new URL(next).origin!==sourceOrigin;}catch{}
      if(resource==='media'||crossDocument) return route.abort();
      return route.continue();
    });
    let response=null;
    try{response=await page.goto(site,{waitUntil:'domcontentloaded',timeout:26000});}
    catch(e){summary.status='navigation_failed';summary.errorType=String(e.name||'Error').slice(0,35);}
    if(response){
      summary.httpStatus=response.status();
      await page.waitForTimeout(3000);
      const labelPattern=new RegExp('^\\s*'+label.replace(/\s+/g,'\\s+')+'(?:\\b|\\s|\\()','i');
      const trigger=page.locator('button').filter({hasText:/server\s+\d+/i}).first();
      let choices=page.locator('button,[role="option"],[role="menuitem"]').filter({hasText:labelPattern});
      summary.selectedLabelVisible=(await choices.count())>0;
      // The visible active server label is a control, not a proof of iframe.
      try{if(await trigger.count()){summary.selectionAttempted=true;await trigger.click({timeout:5000});}}
      catch{}
      choices=page.locator('button,[role="option"],[role="menuitem"]').filter({hasText:labelPattern});
      try{
        if(await choices.count()){await choices.last().click({timeout:5000});summary.selectionSucceeded=true;}
      }catch{}
      await page.waitForTimeout(4000);
      const attrs=await page.locator('iframe[src]').evaluateAll(items=>items.slice(0,64)
        .map(n=>n.getAttribute('src')||''));
      summary.iframeCount=attrs.length;
      summary.iframeSources=attrs.map(x=>projectedIframe(x,site,tmdbId,mediaType))
        .filter(Boolean).slice(0,16);
      summary.identityBoundIframeCount=summary.iframeSources.filter(x=>x.mediaIdentityMatched).length;
      summary.status=summary.identityBoundIframeCount?'identity_bound_iframe_observed'
        :summary.httpStatus>=400?'http_blocked'
        :summary.iframeCount?'unmatched_iframe_observed':'dom_rendered_no_iframe';
    }
  }catch(e){
    summary.status='browser_error';
    summary.errorType=String(e.name||'Error').slice(0,35);
    summary.errorCode=String(e.code||'').slice(0,35);
  }finally{try{await browser?.close();}catch{}}
  console.log(JSON.stringify(summary));
  if(summary.status!=='identity_bound_iframe_observed') process.exitCode=2;
}
main().catch(e=>{console.error('READER_DOM_OBSERVATION_FAILED '+String(e.name||'Error'));process.exitCode=2;});
