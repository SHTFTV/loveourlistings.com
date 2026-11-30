import { useEffect } from "react";
import { useParams } from "react-router-dom";
import FooterFull from "./FooterFull";
import { MagazineMasthead, SectionMagazine } from "./SectionMagazine";
import "./property-bands.css";
export const propertyCollections=[{"slug":"mansions","title":"Mansions","label":"EXCEPTIONAL SCALE","image":"/images/love-estate-card-v3.webp","copy":"Architecture with presence. Homes made for a larger life.","h1":"Look beyond the room count","p1":"A substantial home is defined by how its spaces work together: arrival, privacy, entertaining, guest accommodation and everyday living. Start with the way you want to live rather than square footage alone.","h2":"Plan the ownership brief","p2":"Consider grounds, maintenance, access and the team needed to care for the property. Bring your priorities to a local real estate professional and ask for current, independently verified property information."},{"slug":"waterfront","title":"Waterfront","label":"LIFE AT THE WATER’S EDGE","image":"/images/love-listings-hero-v3.webp","copy":"Ocean, lake and river settings. A different perspective every day.","h1":"Define your relationship with the water","p1":"A panoramic outlook, direct frontage and practical water access are different experiences. Decide whether your priority is a view, boating, swimming or simply the feeling of living near the shore.","h2":"Understand the setting","p2":"Ask local professionals about boundaries, access, seasonal conditions and maintenance. A beautiful photograph is a starting point; the property documents and local review establish what belongs to the home."},{"slug":"acreage","title":"Acreage","label":"ROOM TO BREATHE","image":"https://images.unsplash.com/photo-1564013799919-ab600027ffc6?w=1200&q=85","copy":"More land. More privacy. Space for what comes next.","h1":"Decide what the land needs to do","p1":"Privacy, gardens, a workshop or a future lifestyle change each creates a different acreage brief. Separate the land you will actively use from the land you want as a buffer.","h2":"Review the practical details","p2":"Ask qualified local advisers about permitted uses, access, water, servicing and existing structures. Confirm those details for the specific property before relying on a possible future use."},{"slug":"ranches","title":"Ranches","label":"LAND WITH PURPOSE","image":"https://images.unsplash.com/photo-1600585154340-be6161a56a0c?w=1200&q=85","copy":"Country living, working land and an entirely different pace.","h1":"A lifestyle home or a working property?","p1":"Equestrian interests, agricultural operations and a private country retreat call for different buildings, land and daily commitments. Write the operating brief before the architectural wish list.","h2":"Look at the whole property","p2":"Ask about access, outbuildings, water, fencing and land-use restrictions with professionals who know the area. Establish what equipment, infrastructure and ongoing care are actually included."},{"slug":"beach-properties","title":"Beach properties","label":"COASTAL BY NATURE","image":"https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?w=1200&q=85","copy":"Open horizons. Coastal homes with a sense of escape.","h1":"Find your version of coastal living","p1":"A quiet year-round residence, a seasonal retreat and a lively beach neighbourhood offer very different rhythms. Visit with your everyday routine in mind, not only a holiday itinerary.","h2":"Consider life beyond the view","p2":"Review practical access, outdoor space, exposure and maintenance with local advisers. If occasional letting matters, confirm the applicable rules and property-specific permissions rather than assuming they exist."},{"slug":"penthouses","title":"Penthouses","label":"ABOVE THE EVERYDAY","image":"https://images.unsplash.com/photo-1600566753190-17f0baa2a6c3?w=1200&q=85","copy":"City outlooks, private terraces and carefully considered space.","h1":"Think in terms of light and layout","p1":"Views draw attention; orientation, circulation, storage and outdoor space shape daily life. Consider privacy and the relationship between entertaining areas and quieter rooms.","h2":"Read the building as carefully as the home","p2":"Review building services, access, common-property responsibilities and the relevant ownership documents with your advisers. Ask for current information rather than relying on a general description of amenities."}];

export function PropertyBands({ only }: { only?: string[] } = {}) {
  const collections = propertyCollections.filter(({ slug }) => !only || only.includes(slug));
  return <div id={only ? undefined : "collections"}>
    {collections.map(({ slug, title, copy }) => <SectionMagazine key={slug} collection={slug} title={title} intro={copy} />)}
  </div>;
}

export function PropertyCollection() {
  const { slug } = useParams();
  const collection = propertyCollections.find((entry) => entry.slug === slug);

  useEffect(() => {
    if (!collection) return;
    const title = collection.title + " & Luxury Property Guides | Love Our Listings";
    const canonical = "https://www.loveourlistings.com/collections/" + collection.slug;
    document.title = title;
    for (const [attribute, key, value] of [
      ["name", "description", collection.copy],
      ["property", "og:title", title],
      ["property", "og:description", collection.copy],
      ["property", "og:url", canonical],
    ]) {
      document.querySelector('meta[' + attribute + '="' + key + '"]')?.setAttribute("content", value);
    }
    document.querySelector('link[rel="canonical"]')?.setAttribute("href", canonical);
  }, [collection]);

  if (!collection) return <main><h1>Collection not found</h1><a href="/">Return home</a></main>;

  return <div className="lol-magazine property-collection-page">
    <MagazineMasthead collections={propertyCollections} active={collection.slug} />
    <main>
      <SectionMagazine collection={collection.slug} title={collection.title} intro={collection.copy} pageHeading showArchive />
      <section className="property-collection-story" aria-labelledby="collection-guide-heading">
        <h2 id="collection-guide-heading">{collection.h1}</h2>
        <p>{collection.p1}</p>
        <h3>{collection.h2}</h3>
        <p>{collection.p2}</p>
        <a href="/realtors">Explore the markets and local professionals ↗</a>
      </section>
    </main>
    <FooterFull />
  </div>;
}
