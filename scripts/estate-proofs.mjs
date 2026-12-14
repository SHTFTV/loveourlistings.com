import fs from 'node:fs';
import sharp from 'sharp';
import crypto from 'node:crypto';
const urls=["https://cdn-tor.buminteractif.com/2026/12/01165105/imgi_4_932152762_18653858146047151_4195659488837137301_n.jpeg","https://cdn-tor.buminteractif.com/2026/12/01165105/imgi_4_934106586_18653857987047151_2021544414705489923_n.jpeg","https://cdn-tor.buminteractif.com/2026/12/01165105/imgi_4_938720182_18653857942047151_4331372453679121360_n.jpeg","https://www.independent.com/_emdash/api/media/file/01M9DSQDSTE9NV7YY797MEFB63.01M9DSQEWGG1F5B98Y005NV5XB.jpeg","https://ssl.cdn-redfin.com/photo/40/bigphoto/697/26996697_1.jpg","https://ssl.cdn-redfin.com/photo/40/mbphotov3/697/genMid.26996697_8_1.jpg","https://bosqueculture.com/trades/october-2026/img/hv31.jpg","https://bosqueculture.com/trades/october-2026/img/hvhg01.jpg","https://bosqueculture.com/trades/october-2026/img/hv47.jpg"];
const out='dist/estate-proofs';
fs.mkdirSync(out,{recursive:true});
const proof=await Promise.all(urls.map(async(url,i)=>{try{
const r=await fetch(url,{signal:AbortSignal.timeout(20000)});
if(!r.ok)return [i,r.status];
const data=Buffer.from(await r.arrayBuffer());
const {width,height}=await sharp(data).metadata();
if(width<1600||height<900)return [i,width,height];
const pic=await sharp(data).rotate().resize(1600,900,{withoutEnlargement:true}).jpeg({quality:90}).toBuffer();
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const parts=pic.toString('base64').match(/.{1,40000}/g);
parts.forEach((p,j)=>fs.writeFileSync(out+'/'+i+'-'+j+'.txt',p));
fs.writeFileSync(out+'/'+i+'.jpg',pic);
return [i,width,height,parts.length,hash(data),hash(pic)];
}catch(e){return [i,e.message]}}));fs.writeFileSync(out+'/index.json',JSON.stringify(proof));console.log('Estate photo proofs',proof);