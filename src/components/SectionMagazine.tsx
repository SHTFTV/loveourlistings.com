import articleIndex from "@/data/articleIndex.json";
import { ArticleFeatureCard } from "./ArticleFeatureCard";
import "./section-magazine.css";

const approvedImages = new Set(["verified-public-source", "verified-original-illustration", "original-editorial"]);
const orderedStories = articleIndex
  .filter((story) => story.image && story.imageCredit && approvedImages.has(story.sourceImageStatus))
  .sort((a, b) => Date.parse(b.publishedAt) - Date.parse(a.publishedAt));

// The developer-supplied Beach House rendering is labelled and stored at its native resolution.
const featuredStories = orderedStories.filter((story) => {
  if (story.sourceImageStatus !== "verified-public-source") return false;
  if (story.sourceMediaKind === "developer-architectural-rendering")
    return story.slug === "beach-house-turnberry-sole-mia-north-miami"
      && story.imageWidth === 1500 && story.imageHeight === 1000 && /rendering/i.test(story.imageCredit);
  return !/rendering|illustration|concept|floor.?plan/i.test(story.sourceMediaKind ?? "")
    && (story.imageOriginalWidth ?? 0) >= 1600 && (story.imageOriginalHeight ?? 0) >= 900
    && (story.imageWidth ?? 0) >= 1600 && (story.imageHeight ?? 0) >= 900;
});

// Use desk picks only for their own issue. New issues displace them without a code change.
const issueOrder = [
  "villa-skyfall-quiet-vista-circle-delray-beach",
  "we-love-penthouses-2026-12-04-6dc18aede7",
  "we-love-acreage-2026-12-10-d58722d3d0",
  "we-love-mansions-2026-12-09-13f3efde17",
];
const effectiveDate = (s: typeof featuredStories[number]) => s.updatedAt || s.publishedAt;
const rank = (slug: string) => issueOrder.includes(slug) ? issueOrder.indexOf(slug) : issueOrder.length;
const latest = [...featuredStories].sort((a,b) =>
  effectiveDate(b).slice(0,10).localeCompare(effectiveDate(a).slice(0,10)) ||
  rank(a.slug)-rank(b.slug) || Date.parse(effectiveDate(b))-Date.parse(effectiveDate(a))
).slice(0,4);
const above = new Set(latest.map(s => s.slug));
const archiveOnly = new Set([
  "grant-ranch-oklahoma-working-land",
  "rooi-els-oceanfront-courtyard",
  "we-love-beach-properties-2026-12-04-eb9814d4d2",
]);

export function MagazineMasthead({ collections, active }: {
  collections: ReadonlyArray<{ slug: string; title: string }>;
  active?: string;
}) {
  return <>
    <header className="lol-magazine-masthead">
      <a className="lol-magazine-brand" href="/" aria-label="Love Our Listings home">
        <img src="/images/love-logo-clean-v6.webp" alt="" width="29" height="39" />
        <span>Love Our Listings</span>
      </a>
      <nav aria-label="Site navigation">
        <a href="/realtors">Markets & agents</a>
        <a href="/celebrity">The spotlight</a>
        <a href="/pricing">For agents</a>
      </nav>
    </header>
    <nav className="lol-magazine-desk-nav" aria-label="Magazine sections">
      <a href="/#journal" aria-current={!active ? "page" : undefined}>Latest</a>
      {collections.map(({ slug, title }) => <a key={slug} href={'/collections/' + slug} aria-current={active === slug ? "page" : undefined}>{title}</a>)}
      <a href="/journal/">Archive</a>
    </nav>
  </>;
}

export function SectionMagazine({ collection, title, intro, id, pageHeading = false, showArchive = false }: {
  collection?: string;
  title: string;
  intro?: string;
  id?: string;
  pageHeading?: boolean;
  showArchive?: boolean;
}) {
  const section = collection ?? "latest";
  const allChoices = collection ? orderedStories.filter((story) => story.collections.includes(collection)) : orderedStories;
  const shown = collection ? featuredStories.filter(story =>
    !archiveOnly.has(story.slug) &&
    (showArchive ? story.collections.includes(collection) : story.collection === collection && !above.has(story.slug))
  ).slice(0,4) : latest;
  const [lead, ...rail] = shown;
  const coverageSlug = collection ? lead?.slug : undefined;
  const selectedSlugs = new Set(shown.map((story) => story.slug));
  const older = showArchive ? allChoices.filter((story) => !selectedSlugs.has(story.slug)) : [];
  const Heading = pageHeading ? "h1" : "h2";
  const archive = collection ? '/collections/' + collection + '#archive' : "/journal/";
  const headingId = 'magazine-' + section + '-heading';

  return <>
    <section className="lol-section-magazine" id={id} data-magazine-section={section} aria-labelledby={headingId}>
      <header className="lol-section-magazine__masthead">
        <p className="lol-mag-kicker">{collection ? "THE COLLECTION" : "THE LOVE OUR LISTINGS JOURNAL"}</p>
        <Heading id={headingId}>{title}</Heading>
        {intro && <p>{intro}</p>}
      </header>
      {lead && <div className="lol-section-magazine__layout">
        <ArticleFeatureCard article={lead} large magazine priority={pageHeading} collectionFeature={lead.slug === coverageSlug ? collection : undefined} />
        <div className="lol-section-magazine__rail">
          {rail.map((story) => <ArticleFeatureCard article={story} key={story.slug} magazine collectionFeature={story.slug === coverageSlug ? collection : undefined} />)}
        </div>
      </div>}
      <footer className="lol-section-magazine__archive" style={{flexWrap:"wrap",gap:"1rem 2rem"}}>
        {collection && !showArchive && allChoices.slice(0, 4)
          .filter(s => s.sourceImageStatus === "original-editorial" && s.image?.startsWith("/images/journal/") && !selectedSlugs.has(s.slug))
          .map(s => <a key={s.slug} href={s.canonicalPath}>{s.title.replace(/^We Love This Listing: /, "")} ↗</a>)}
        <a href={archive}>{collection ? 'Explore the ' + title.toLowerCase() + ' archive' : "Explore the journal archive"} <span aria-hidden="true">↗</span></a>
      </footer>
    </section>
    {showArchive && <section id="archive" className="lol-magazine-archive" aria-labelledby="magazine-archive-title">
      <header className="lol-section-magazine__masthead">
        <h2 id="magazine-archive-title">{title} archive</h2>
      </header>
      {older.length > 0 ? <div className="lol-magazine-archive__grid">{older.map((story) => <ArticleFeatureCard article={story} key={story.slug} magazine />)}</div> : <p>New features will appear here as the collection grows.</p>}
      <p><a className="lol-mag-textlink" href="/journal/">Browse the full journal ↗</a></p>
    </section>}
  </>;
}
