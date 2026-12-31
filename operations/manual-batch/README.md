# Manual daily batch (while GitHub Actions is off)


Used December 30, 2026 for 18 posts. Site limit: 3 new posts per section per day (day zone America/Dawson_Creek), six per run.
Sections: mansions, waterfront, acreage, ranches, beach-properties, penthouses.

1. **Is it still needed?** If the scheduled GitHub workflow is running and publishing again, stop.
2. **Find properties.** Stories or listings dated within the last 14 days, not already in `publisher-state.json` or `reviewed-properties.json` (check the address, not only the link).
   Worked well: hawaiilife.com/blog, sothebysrealty.com/extraordinary-living-blog, stupiddope.com (use its post search, then the listing page it links to), luxhabitat.ae (`datePosted` in the page), realportico, privateislandsonline, small agencies' own sites.
3. **Reject** a listing when: the page or photo limits use (personal/non-commercial only, reproduction prohibited, a printed copyright stamp); photos are renderings, digitally altered, or show a house number; no lead photo of at least 1600x900; the house is sold. Known holds are in `site-sop.json`.
4. **Capture** with the browser: the story page, the listing page (scripts stripped except ld+json; strip any API keys), a lead photo and three gallery photos of at least 900x550. Look at every photo. The shell cannot reach these sites; files travel through the `content-intake` branch using GitHub's upload page, then `git fetch`. Never merge that branch into main and never choose "allow secret".
5. **Write** `batch.json`: a list of objects with `collection, propertyId, title, deck, url, publisher, sourceDate, publishedAt, listingUrl, listingName, credit, photos:[{url,alt}], sourceEvidence:[...], listingEvidence:[...], paragraphs:[[heading,text] x3]`.
   Original wording, concrete details that are in the source or visible in the photo, about 145-160 words, no prices, no superlatives you cannot source. The evidence strings are case-sensitive and must be on the story page and the listing page. The lead photo's URL must be on the listing page.
6. **Build**: `build_records.py DIR`, then `run_batch.py DIR` twice (four attempts per run), `scripts/verify_property_publication.py`, the unit tests, and a full `npm install --no-save && npm run build` in a *copy* of the repo (the build rewrites tracked pages; do not commit that). Confirm every older article is unchanged.
7. **Publish**: one push to main per six posts; wait for the Vercel status.
8. **Check live** in the browser: page 200, all photos load, and the post is in the section page, homepage, journal, feed and sitemap. Then `record_receipt.py`; the next six cannot start before this. Commit the receipt together with the next six. After the last batch run `scripts/refresh_manual_publication_proof.py`, compact `publisher-state.json`, and push once.
