// Static assets for the December 13 issue. No discovery, publishing or runtime image calls.
import fs from 'node:fs';
import { createHash } from 'node:crypto';
const registryPath = 'operations/property-media.json';
const registry = JSON.parse(fs.readFileSync(registryPath, 'utf8'));
const assets = JSON.parse(fs.readFileSync('operations/december-13-media.json','utf8'));
const fingerprint = bytes => createHash('sha256').update(bytes).digest('hex');
const cache = 'node_modules/.cache/lol-print';
fs.mkdirSync(cache,{recursive:true});
function dimensions(bytes) {
  if (bytes.toString('ascii',0,4)==='RIFF' && bytes.toString('ascii',8,12)==='WEBP') {
    const fmt=bytes.toString('ascii',12,16);
    if(fmt==='VP8X')return [bytes.readUIntLE(24,3)+1,bytes.readUIntLE(27,3)+1];
    if(fmt==='VP8 ')return [bytes.readUInt16LE(26)&16383,bytes.readUInt16LE(28)&16383];
  }
  if(bytes.readUInt16BE(0)===0xffd8) {
    for(let i=2; i+9<bytes.length && bytes[i]===255;){
      const type=bytes[i+1];
      if ([192,193,194,195,197,198,199,201,202,203,205,206,207].includes(type)) {
        return [bytes.readUInt16BE(i+7),bytes.readUInt16BE(i+5)];
      }
      if(type===218 || type===217)break;
      const size=bytes.readUInt16BE(i+2);
      if(size<2)break;
      i+=2+size;
    }
  }
  throw Error('Invalid property media format');
}
async function download(url) {
  const res=await fetch(url,{signal:AbortSignal.timeout(9500),headers:{Accept:'image/jpeg,image/*;q=0.8'}});
  if(!res.ok || !res.headers.get('content-type')?.startsWith('image/')) throw Error('Image HTTP '+res.status);
  if(Number(res.headers.get('content-length'))>15000000)throw Error('Image too large');
  return Buffer.from(await res.arrayBuffer());
}
const results=await Promise.allSettled(assets.map(async entry=>{
  const dest='public'+entry.imageUrl;
  const cached=cache+'/'+fingerprint(entry.originalImageUrl);
  const bytes=fs.existsSync(dest)?fs.readFileSync(dest):fs.existsSync(cached)?fs.readFileSync(cached):await download(entry.originalImageUrl);
  fs.mkdirSync('public/journal-press',{recursive:true});
  fs.writeFileSync('public/journal-press/'+entry.slug+'.txt',bytes.toString('base64'));
  const [width,height]=dimensions(bytes);
  const digest=fingerprint(bytes);
  const rendering=entry.selection==='developer-architectural-rendering' && entry.digest && entry.digest===digest;
  if(entry.digest && !rendering)throw Error('Rendering checksum mismatch');
  fs.mkdirSync('public/journal-press',{recursive:true});
  fs.writeFileSync('public/journal-press/'+entry.slug+'.txt',bytes.toString('base64'));
  if(width<(rendering?1500:1600)||height<900)throw Error(entry.slug+' native dimensions '+width+'x'+height);
  fs.writeFileSync(dest,bytes);
  if(!entry.digest) fs.writeFileSync(cached,bytes);
  registry.articles[entry.slug]={...entry,status:'verified-public-source',width,height,originalWidth:width,originalHeight:height,
    imageSha256:digest,originalImageSha256:digest,ownBrandFrame:true};
  console.log('Journal media',entry.slug,width,height,digest);
}));
fs.writeFileSync('public/journal-press/manifest.json', JSON.stringify(assets.map(({slug},i)=>({slug,media:registry.articles[slug],error:results[i].reason?.message}))));
fs.writeFileSync(registryPath,JSON.stringify(registry,null,2)+'\n');
