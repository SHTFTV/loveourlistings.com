import articleIndex from "@/data/articleIndex.json";
import coverage from "../../operations/seo-category-coverage.json";
import { ArticleFeatureCard } from "./ArticleFeatureCard";
import "./section-magazine.css";

const approvedImages = new Set(["verified-public-source", "verified-original-illustration", "original-editorial"]);
const orderedStories = articleIndex
  .filter((story) => story.image && story.imageCredit && approvedImages.has(story.sourceImageStatus))
  .sort((a, b) => Date.parse(b.publishedAt) - Date.parse(a.publishedAt));

// Feature only actual, sufficiently large property photography; keep illustrations in the archive.
const featuredStories = orderedStories.filter((story) =>
  story.sourceImageStatus === "verified-public-source" &&
  !/rendering|illustration|concept|floor.?plan/i.test(story.sourceMediaKind ?? "") &&
  (story.imageOriginalWidth ?? 0) >= 1600 && (story.imageOriginalHeight ?? 0) >= 900 &&
  (story.imageWidth ?? 0) >= 1600 && (story.imageHeight ?? 0) >= 900
);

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
  const choices = collection ? featuredStories.filter((story) => story.collections.includes(collection)) : featuredStories;
  const coverageSlug = collection ? coverage.collections.find((entry) => entry.collection === collection)?.articleSlug : undefined;
  const featured = choices.slice(0, 4);
  const coverageStory = coverageSlug ? allChoices.find((story) => story.slug === coverageSlug) : undefined;
  const shown = coverageStory && !featured.some((story) => story.slug === coverageStory.slug) ? [...featured, coverageStory] : featured;
  const [lead, ...rail] = shown;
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
      <footer className="lol-section-magazine__archive">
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
