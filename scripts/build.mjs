if(process.env.VERCEL_ENV==='preview'){
  await import('./bundle-december-photos.mjs');
  const fs = await import('node:fs');
  fs.mkdirSync('dist',{recursive:true});
  fs.cpSync('public/journal-press','dist/journal-press',{recursive:true});
  fs.writeFileSync('dist/index.html','<title>Love Our Listings</title><p>December 13 photo proof</p>');
} else {
  await import('./apply-property-media.mjs');
await import('./build-editorial-index.mjs');
const { build }=await import('vite');
await build();
await build({build:{ssr:'src/seo-render.tsx',outDir:'.seo-render',emptyOutDir:true},ssr:{noExternal:['react-router-dom']}});
await import('./prerender.mjs');

await import('./enforce-page-previews.mjs');

}