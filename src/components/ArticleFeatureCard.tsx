import articleIndex from '../data/articleIndex.json';
import './editorial-card.css';
export type FeatureArticle = typeof articleIndex[number];
export function ArticleFeatureCard({article:a,large=false,magazine=false,priority=false,collectionFeature}:{article:FeatureArticle;large?:boolean;magazine?:boolean;priority?:boolean;collectionFeature?:string}){
 const photos=(magazine?[a.image]:a.photos?.length?a.photos:[a.image]).filter((src):src is string=>Boolean(src)).slice(0,6);
 const title=magazine?a.title.replace(/^We Love This Listing:\s*/i,''):a.title;
 const price='price' in a && typeof a.price==='string'?a.price:'';
 return <article className={'lol-story-card lol-article-feature'+(large?' is-lead':'')} data-article-slug={a.slug} data-collection-feature={collectionFeature}>
  {a.image&&!magazine&&<div className="lol-source-media-brand"><img src="/images/love-logo-clean-v6.webp" alt="" width="20" height="26"/><span>WE LOVE THIS LISTING</span></div>}
  {photos.length>0&&<a className="lol-photo-set" href={a.canonicalPath} aria-label={magazine?title:undefined}>{photos.map(src=><img key={src} src={src} alt={magazine?a.imageAlt||'':''} width={magazine?a.imageWidth:undefined} height={magazine?a.imageHeight:undefined} loading={priority?'eager':'lazy'} fetchPriority={priority?'high':undefined}/>)}{magazine&&(!a.rasterBranded||!large)&&<span className="lol-magazine-photo-brand" aria-label="Love Our Listings"><img src="/images/love-logo-clean-v6.webp" alt="" width="14" height="19"/><span>LOL</span></span>}</a>}
  <div className="lol-story-card-copy"><p className="lol-mag-kicker">{a.collection.replaceAll('-',' ')}</p><h3><a href={a.canonicalPath}>{title}</a></h3>{price&&<p className="lol-listing-price">{price}</p>}{(!magazine||large)&&<p>{a.deck}</p>}<time dateTime={a.publishedAt}>{a.dateLabel}</time>
   {a.image&&a.imageCredit&&<p className="lol-listing-photo-credit"><a href={a.imageSourceUrl||a.canonicalPath} target="_blank" rel="noopener noreferrer">{a.imageCredit}{a.sourceMediaKind==="original-editorial-illustration"?" · Story source":a.sourceMediaKind?.includes("tour-host")?" · Original tour preview":" · Property image source"} ↗</a></p>}
   {a.watchUrl&&a.tourCredit&&<p className="lol-listing-photo-credit">Original tour: {a.tourCredit}</p>}
   {(!magazine||large)&&<div className="lol-article-actions"><a href={a.canonicalPath}>Read the story ↗</a>{a.watchUrl&&<a href={a.watchUrl} target="_blank" rel="noopener noreferrer">Watch the original tour ↗</a>}</div>}
  </div>
 </article>;
}
export function CollectionFeatures({collection,all=false}:{collection:string;all?:boolean}){
 const choices=articleIndex.filter(a=>a.collections.includes(collection));
 const preferred=collection==='acreage'?'grant-ranch-oklahoma-working-land':collection==='beach-properties'?'rooi-els-oceanfront-courtyard':null;
 const lead=choices.find(a=>a.slug===preferred)||choices[0];
 if(!lead)return null;
 return <section className="lol-collection-features" data-collection-feature={collection} aria-label={collection.replaceAll('-',' ')+' featured articles'}><div className="lol-mag-section-heading"><div><p className="lol-mag-kicker">FROM THE MAGAZINE</p><h3>{all?'Stories in this collection':'A home worth a closer look.'}</h3></div><a className="lol-mag-textlink" href={'/collections/'+collection}>Explore the collection ↗</a></div><div className={all?'lol-mag-three':'lol-collection-feature-card'}>{(all?choices:[lead]).map(a=><ArticleFeatureCard key={a.slug} article={a}/>)}</div></section>;
}
