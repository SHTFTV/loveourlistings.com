import fs from 'node:fs';
import path from 'node:path';
import {approvedSourcePhoto,approvedOriginalIllustration} from './source-photo.mjs';
const root=process.cwd();
const readJSON=(p,d={})=>fs.existsSync(p)?JSON.parse(fs.readFileSync(p,'utf8')):d;
const decode=s=>(s||'').replace(/\\u([0-9a-f]{4})/gi,(m,h)=>{const n=parseInt(h,16);return n>=0x80?String.fromCharCode(n):m}).replace(/&amp;/g,'&').replace(/&quot;/g,'"').replace(/&#x27;|&#39;/g,"'").replace(/&lt;/g,'<').replace(/&gt;/g,'>');
const meta=(html,key)=>decode(html.match(new RegExp('<meta[^>]+(?:name|property)="'+key+'"[^>]+content="([^"]*)"','i'))?.[1]);
const prior=readJSON(path.join(root,'operations/prior-posts.json'),[]);
const manifest=readJSON(path.join(root,'public/journal/published.json'),[]);
const media=new Map(manifest.map(x=>[x.slug,x]));
const pipeline=new Map(readJSON(path.join(root,'operations/publisher-state.json'),{articles:[]}).articles.map(x=>[x.slug,x]));
const propertyMedia=readJSON(path.join(root,'operations/property-media.json'),{articles:{}}).articles;
const linkedListings=new Map(readJSON(path.join(root,'operations/curated-journal.json'),[]).map(a=>[a.slug,a]));
const oldSources=new Map(prior.map(x=>[x.slug,x.sourceUrls]));
const reviewedProperties=readJSON(path.join(root,'operations/reviewed-properties.json'),{items:{}}).items;
const sourceKey=u=>u?.replace(/\/$/,'');
// Explicit editorial taxonomy, grounded in the existing property features.
const extra={
 'grant-ranch-oklahoma-working-land':['acreage'],
 'muddy-creek-ranch-working-map':['acreage'],
 'red-rock-ranch-oklahoma-working-land':['acreage'],
 'rooi-els-oceanfront-courtyard':['beach-properties'],
 'te-whau-waiheke-island-home':['beach-properties'],
 'black-point-honolulu-oceanfront':['beach-properties'],
 'diamond-head-oceanfront-connected-rooms':['beach-properties'],
};
const sellerGuides=new Set(['abbotsford-luxury-real-estate-agent-raphaelle-beaudoin']);
const knownPrimary={'the-pod-severna-park-waterfront':'waterfront','hanapepe-loop-oahu-island-home':'waterfront','diamond-head-oceanfront-connected-rooms':'waterfront'};
const articles=[];
for(const dir of fs.readdirSync(path.join(root,'public/journal'),{withFileTypes:true}).filter(x=>x.isDirectory())){
 const file=path.join(root,'public/journal',dir.name,'index.html');if(!fs.existsSync(file))continue;
 const html=fs.readFileSync(file,'utf8'),slug=dir.name,record=media.get(slug),article=html.match(/<article\b[^>]*>([\s\S]*?)<\/article>/i)?.[1]||html;
 const collection=record?.collection||article.match(/href="\/collections\/([a-z-]+)"[^>]*>Explore the/i)?.[1]||knownPrimary[slug]||(sellerGuides.has(slug)?'seller-guides':null);
 if(!collection)throw new Error('Missing reviewed taxonomy for '+slug);
 const publishedAt=html.match(/"datePublished"\s*:\s*"([^"]+)"/)?.[1]||prior.find(x=>x.slug===slug)?.datePublished;
 if(!publishedAt)throw new Error('Missing original publication date for '+slug);
 const title=decode(article.match(/<h1\b[^>]*>([\s\S]*?)<\/h1>/i)?.[1].replace(/<[^>]+>/g,''));
 const price=decode((article.match(/<p class="lol-listing-price">([\s\S]*?)<\/p>/i)?.[1]||'').replace(/<[^>]+>/g,'').trim());
 const sourceUrls=oldSources.get(slug)||(pipeline.get(slug)?.source?.url?[pipeline.get(slug).source.url]:[]);
 const sourceImage=propertyMedia[slug]||record?.sourceImage||pipeline.get(slug)?.sourceImage;
 const linked=linkedListings.get(slug);
 if(linked){
  const images=new Set(linked.photos);
  if(!linked.photoSource?.startsWith('https://')||images.size<2||linked.photos[0]!==linked.image||!html.includes(linked.photoSource)||!html.includes(linked.sourceUrl)||
     [...images].some(url=>!url.startsWith('https://')||!html.includes('src="'+url+'"')||/\.svg|illustration|placeholder/i.test(url)))throw Error('Missing exact listing gallery for '+slug);
 }
 const sourceDerived=!!linked||sourceUrls.length>0||slug.startsWith('we-love-');
 const source=pipeline.get(slug)?.source;
 const reviewedRecord=Object.entries(reviewedProperties).find(([key,r])=>source&&sourceKey(r.item?.url||key)===sourceKey(source.url)&&(r.propertyId??null)===(source.propertyId??null)&&r.summaryHash===source.summaryHash)?.[1];
 const approved=Boolean((approvedSourcePhoto(sourceImage,sourceUrls,{record:reviewedRecord,source})||approvedOriginalIllustration(sourceImage,sourceUrls)));
 const figure=article.match(/<figure\b[^>]*>([\s\S]*?)<\/figure>/i)?.[1]||'';
 const originalImage=figure.match(/<img[^>]+src="([^"]+)"/)?.[1];
 const image=linked?linked.image:approved?sourceImage.imageUrl:!sourceDerived?originalImage||null:null;
 const gallery=html.match(/<!-- CURATED_GALLERY_START -->([\s\S]*?)<!-- CURATED_GALLERY_END -->/i)?.[1]||html.match(/<div\b[^>]*class="lol-gallery"[^>]*>([\s\S]*?)<\/div>/i)?.[1]||'';
 const photos=[];
 if(image)photos.push(image);
 for(const match of gallery.matchAll(/<img\b[^>]*\bsrc="([^"]*)"/gi)){
  const src=match[1];
  if(!src||src.includes('/love-logo-')||photos.includes(src))continue;
  photos.push(src);
  if(!linked&&photos.length>=8)break;
 }
 const watch=article.match(/https:\/\/(?:www\.)?youtube\.com\/watch\?v=[\w-]+/)?.[0]||((article.match(/youtube\.com\/embed\/([\w-]+)/)?.[1])? 'https://www.youtube.com/watch?v='+article.match(/youtube\.com\/embed\/([\w-]+)/)[1]:null);
 const caption=decode(figure.match(/<figcaption[^>]*>([\s\S]*?)<\/figcaption>/i)?.[1].replace(/<[^>]+>/g,'')||'');
 const canonical=html.match(/rel="canonical"[^>]+href="https:\/\/(?:www\.)?loveourlistings\.com([^"#]+)"/)?.[1]||'/journal/'+slug+'/';
 const updatedAt=record?.updatedAt && Date.parse(record.updatedAt)>Date.parse(publishedAt) ? record.updatedAt : null;
 articles.push({updatedAt,...(prior.find(p=>p.slug===slug)?.curatedFeed?{curatedFeed:true}:{}),...(approved&&sourceImage.rasterBranded?{rasterBranded:true}:{}),...(price?{price}:{}),slug,title,deck:meta(html,'description'),publishedAt,dateLabel:(updatedAt?'Updated ':'')+new Intl.DateTimeFormat('en-US',{year:'numeric',month:'long',day:'numeric',timeZone:publishedAt.length===10?'UTC':'America/Vancouver'}).format(new Date(updatedAt||publishedAt)),collection,collections:sellerGuides.has(slug)?[]:[...new Set([collection,...(extra[slug]||[])])],canonicalPath:canonical,image,photos,imageAlt:linked?linked.imageAlt:approved?(sourceImage.sourceImageAlt||title):caption,imageCredit:linked?linked.imageCredit:approved?sourceImage.credit:caption,imageSourceUrl:linked?linked.photoSource:approved?sourceImage.sourceUrl:null,imageWidth:linked?linked.photoWidth:approved?sourceImage.width:sellerGuides.has(slug)?1600:1200,imageHeight:linked?linked.photoHeight:approved?sourceImage.height:sellerGuides.has(slug)?900:700,imageOriginalWidth:linked?linked.photoWidth:approved?sourceImage.originalWidth:null,imageOriginalHeight:linked?linked.photoHeight:approved?sourceImage.originalHeight:null,sourceMediaKind:linked?'linked-listing-gallery':approved?(sourceImage.isIllustration?"original-editorial-illustration":sourceImage.selection):null,watchUrl:watch,sourceDerived,sourceImageStatus:linked?'linked-listing-gallery':approved?sourceImage.status:sourceDerived?'not-verified':'original-editorial',tourCredit:watch?(caption.match(/Original film: ([^.]+)\./)?.[1]||caption.match(/Original listing tour from ([^,]+),/)?.[1]||'Original publisher tour'):null,sourceImageEvidence:linked?linked.image:approved?sourceImage.originalImageUrl:null});
}
articles.sort((a,b)=>b.publishedAt.localeCompare(a.publishedAt));
fs.mkdirSync(path.join(root,'src/data'),{recursive:true});
fs.writeFileSync(path.join(root,'src/data/articleIndex.json'),JSON.stringify(articles,null,2)+'\n');
const slugs=['waterfront','mansions','penthouses','ranches','acreage','beach-properties'];
const coverage=slugs.map(collection=>{const suitable=articles.filter(a=>a.collections.includes(collection));if(!suitable.length)throw new Error('No genuine existing feature for '+collection);const a=suitable.find(x=>x.image && x.sourceImageStatus==="verified-public-source")||suitable[0];return {collection,articleSlug:a.slug,title:a.title,publishedAt:a.publishedAt,verifiedPropertyMedia:a.sourceImageStatus==='verified-public-source',sourceImageStatus:a.sourceImageStatus,articleCount:suitable.length,selection:'Existing genuine suitable feature; retain original publication date, never claim it is newly published today'};});
fs.mkdirSync(path.join(root,'operations'),{recursive:true});fs.writeFileSync(path.join(root,'operations/seo-category-coverage.json'),JSON.stringify({generatedAt:new Date().toISOString(),articleCount:articles.length,collections:coverage},null,2)+'\n');
console.log('Built editorial index:',articles.length,'existing articles and6genuine category features; verified property media:',coverage.filter(x=>x.verifiedPropertyMedia).length);
