// Public site only. Capture real rendered theme at two viewport sizes.
const { chromium } = require('playwright');
const fs = require('node:fs/promises');
const pages = [
  ['portada','https://onacodinenca.cat/'],
  ['esports','https://onacodinenca.cat/etiquetes/esports'],
  ['tu-jugues','https://onacodinenca.cat/programa/tu-jugues']
];
(async()=>{
  await fs.mkdir('visual-audit',{recursive:true});
  const browser=await chromium.launch({headless:true});
  try {
    for(const [device,viewport] of Object.entries({desktop:{width:1440,height:1000},mobile:{width:390,height:844}})){
      const ctx=await browser.newContext({viewport,deviceScaleFactor:1,isMobile:device==='mobile',hasTouch:device==='mobile',locale:'ca-ES',timezoneId:'Europe/Madrid'});
      for(const [name,url] of pages){
        const page=await ctx.newPage();
        const response=await page.goto(url,{waitUntil:'domcontentloaded',timeout:45000});
        if(!response?.ok()) throw Error(name+' HTTP '+response?.status());
        await page.evaluate(()=>Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,5000))]));
        const blocked=await page.evaluate(()=>/one moment, please|just a moment|attention required|access denied/i.test(document.title)||/please wait while your request is being verified|checking your browser|verify you are human/i.test(document.body?.innerText||''));
        if(blocked) throw Error(name+' '+device+': verificació anti-bot; cal una captura des d’un navegador amb accés normal.');
        const hasContent=await page.locator('a[href],h1,h2,h3').count();
        if(hasContent<3) throw Error(name+' '+device+': contingut editorial insuficient; auditoria no vàlida.');
        await page.screenshot({path:'visual-audit/'+name+'-'+device+'.png',fullPage:true,animations:'disabled'});
        const audit=await page.evaluate(()=>{
          const keys=['fontFamily','fontSize','fontWeight','lineHeight','letterSpacing','color','backgroundColor','borderColor','borderWidth','borderRadius','marginTop','marginBottom','paddingTop','paddingRight','paddingBottom','paddingLeft','gap','display','maxWidth','width','textDecorationLine'];
          const sample=e=>{let s=getComputedStyle(e),b=e.getBoundingClientRect();return {tag:e.tagName,id:e.id,className:typeof e.className==='string'?e.className:'',text:e.innerText?.trim().replace(/\s+/g,' ').slice(0,100),rect:{x:b.x,y:b.y,width:b.width,height:b.height},styles:Object.fromEntries(keys.map(k=>[k,s[k]]))}};
          let samples={};for(const selector of ['body','header','nav','main','aside','footer','h1','h2','h3','h4','h5','h6','p','a','button','input','select','table','th','td','article','.block','.block-title','.region','.views-row']){
            samples[selector]=[...document.querySelectorAll(selector)].filter(e=>e.getBoundingClientRect().width>0&&e.getBoundingClientRect().height>0).slice(0,8).map(sample);
          }
          return {url:location.href,title:document.title,viewport:{width:innerWidth,height:innerHeight},stylesheetUrls:[...document.querySelectorAll('link[rel~="stylesheet"]')].map(e=>e.href),fonts:[...document.fonts].map(f=>({family:f.family,weight:f.weight,status:f.status})),samples};
        });
        await fs.writeFile('visual-audit/'+name+'-'+device+'.json',JSON.stringify(audit,null,2));
        await page.close();
      }
      await ctx.close();
    }
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
