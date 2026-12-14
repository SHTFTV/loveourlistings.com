import chromium from '@sparticuz/chromium';import {chromium as pw} from 'playwright-core';import fs from 'node:fs';import sharp from 'sharp';
const b=await pw.launch({args:chromium.args,executablePath:await chromium.executablePath(),headless:true});
let results=[];
for(let w of [390,1360]){
 const p=await b.newPage({viewport:{width:w,height:1200}});
 for(let slug of ["halle-berry-hollywood-hills-compound-sale","villa-di-lemma-montecito-75-million-ellen-degeneres"]){
 const article=fs.readFileSync('dist/journal/'+slug+'/index.html','utf8').replaceAll('src="/','src="file://'+process.cwd()+'/dist/').replaceAll('href="/','href="file://'+process.cwd()+'/dist/');
 fs.writeFileSync('testproof.html',article);
 await p.goto('file://'+process.cwd()+'/testproof.html');
 results.push([w,await p.evaluate(()=>[document.body.scrollWidth,document.querySelector('figure img[src*="source-properties"]').naturalWidth]),(await sharp(await p.screenshot()).resize({height:440}).jpeg().toBuffer()).toString('base64')])
 }}
fs.writeFileSync('dist/pages.json',JSON.stringify(results));await b.close();