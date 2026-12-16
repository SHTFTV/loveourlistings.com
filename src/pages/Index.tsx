import { PropertyBands, propertyCollections } from "@/components/PropertyBands";
import { MagazineFooter } from "@/components/Magazine";
import { MagazineMasthead, SectionMagazine } from "@/components/SectionMagazine";
import "@/components/magazine.css";

export default function Index() {
  return <div className="lol-magazine">
    <MagazineMasthead collections={propertyCollections} />
    <main>
      <a href="#world-prices" style={{display:"block",textAlign:"center",padding:"18px 12px 0",color:"#88392e",fontSize:"15px"}}>Seven luxury markets · Explore the price guide ↓</a>
      <SectionMagazine id="journal" title="The latest" intro="Extraordinary homes and the people who bring them to life." pageHeading />
      <WorldPrices />
      <PropertyBands />
    </main>
    <MagazineFooter />
  </div>;
}

const markets = [
  {
    "place": "Belize",
    "kind": "Private islands",
    "price": "US$1.2M–15M+",
    "note": "How do you get from the mainland to the front door? Compare boat access, dock condition and the island’s water and power systems before you compare acreage.",
    "links": [
      [
        "Private Islands Online",
        "https://www.privateislandsonline.com/region/central-america/belize"
      ],
      [
        "Belize Real Estate MLS",
        "https://belizerealestatemls.com/property-city/islands/"
      ]
    ]
  },
  {
    "place": "Mallorca",
    "kind": "Cliffside and sea-view villas",
    "price": "US$3M–15M+",
    "note": "In Cala Llamp, look at the route from the terrace to the water. A villa with a sweeping view may still be a drive from the nearest swimming spot.",
    "links": [
      [
        "JamesEdition",
        "https://www.jamesedition.com/real_estate/sea-view--villa-mallorca-spain"
      ],
      [
        "Abode2 · Cala Llamp",
        "https://www.abode2.com/contemporary-cliffside-home-in-mallorcas-coveted-cala-llamp/"
      ]
    ]
  },
  {
    "place": "Zermatt",
    "kind": "Alpine residences",
    "price": "CHF 4.5M–11.5M+",
    "note": "Trace the route home from the piste. A property beside a lift and one you can ski back to offer different ends to the day. Ask a local specialist about buyer eligibility.",
    "links": [
      [
        "JamesEdition",
        "https://www.jamesedition.com/real_estate/ski-in-ski-out--zermatt-switzerland"
      ],
      [
        "Investors in Property",
        "https://www.investorsinproperty.com/resorts/switzerland/zermatt"
      ]
    ]
  },
  {
    "place": "Dubai",
    "kind": "Branded and trophy penthouses",
    "price": "AED 17M–80M+",
    "note": "Compare interior floor area separately from terraces, then look at which hotel services are included and which carry an additional charge.",
    "links": [
      [
        "Luxhabitat",
        "https://www.luxhabitat.ae/penthouses-for-sale/dubai/"
      ],
      [
        "JamesEdition",
        "https://www.jamesedition.com/real_estate/penthouse-dubai-united-arab-emirates"
      ]
    ]
  },
  {
    "place": "Tuscany",
    "kind": "Vineyards and historic estates",
    "price": "€3.2M–15M+",
    "note": "A farmhouse overlooking vines and a working winery can share the same view. Check whether the price includes productive vineyards, cellar equipment and the wine business.",
    "links": [
      [
        "Lionard · Italy",
        "https://www.lionard.com/find/vineyard/italy/all/all"
      ],
      [
        "JamesEdition · Tuscany",
        "https://www.jamesedition.com/real_estate/vineyard--tuscany-italy"
      ]
    ]
  },
  {
    "place": "Montana",
    "kind": "Ranches and recreational acreage",
    "price": "US$2.3M–20M+",
    "note": "Start with a map of the deeded acreage. Then compare year-round access, water, grazing arrangements and the condition of barns and guest cabins.",
    "links": [
      [
        "Fay Ranches",
        "https://fayranches.com/ranches-for-sale/rocky-mountain-land-properties-for-sale/montana-properties/"
      ],
      [
        "Sotheby’s International Realty",
        "https://www.sothebysrealty.com/eng/sales/mt-usa/farm-ranch-lstyle"
      ]
    ]
  },
  {
    "place": "Beverly Hills",
    "kind": "Modern architectural estates",
    "price": "US$8M–70M+",
    "note": "Compare privacy, usable outdoor space and sightlines in Trousdale Estates. For another hillside market, explore the Bird Streets in nearby Los Angeles.",
    "links": [
      [
        "RubyHome · Trousdale",
        "https://www.rubyhome.com/beverly-hills-ca/trousdale-estates/"
      ],
      [
        "RubyHome · Bird Streets",
        "https://www.rubyhome.com/hollywood-hills/bird-streets/"
      ]
    ]
  }
];

function WorldPrices() {
  return <section id="world-prices" aria-labelledby="world-prices-title">
    <style>{`
      #world-prices{max-width:1440px;padding:clamp(32px,6vw,92px) 5.5vw;margin:auto;color:#202622;scroll-margin-top:80px}
      #world-prices h2{font:normal clamp(36px,5vw,72px)/1.08 Georgia,serif;letter-spacing:-.035em;margin:14px 0}
      #world-prices p{max-width:71ch;font:16px/1.6 Georgia,serif;margin:0 0 20px}
      #world-prices small{font:600 11px/1.5 Arial,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#873d32}
      #world-prices details{border-top:1px solid #b7b0a6}
      #world-prices details:last-child{border-bottom:1px solid #b7b0a6}
      #world-prices summary{display:grid;grid-template-columns:1.2fr 1.5fr 1fr 24px;align-items:center;gap:16px;cursor:pointer;padding:22px 0;list-style:none}
      #world-prices summary::-webkit-details-marker{display:none}
      #world-prices summary:after{content:"+";font:26px Georgia;text-align:center}
      #world-prices details[open] summary:after{content:"−"}
      #world-prices summary:hover,#world-prices details[open] summary{color:#873d32}
      #world-prices summary strong{font:normal clamp(23px,2.4vw,36px)/1.15 Georgia,serif}
      #world-prices summary span{font:15px/1.45 Arial,sans-serif}
      #world-prices summary b{font:normal clamp(19px,2vw,26px)/1.3 Georgia,serif;text-align:right;font-variant-numeric:tabular-nums}
      #world-prices .market-notes{padding:0 0 26px}
      #world-prices a{display:inline-block;color:#80342a;text-decoration:underline;text-underline-offset:4px;margin:0 24px 8px 0;font:600 14px/1.5 Arial,sans-serif}
      @media(max-width:760px){
        #world-prices summary{grid-template-columns:1fr 24px;gap:6px}
        #world-prices summary>*{grid-column:1}
        #world-prices summary b{text-align:left}
        #world-prices summary:after{grid-column:2;grid-row:1}
      }
    `}</style>
    <small>Market guide · December 2026</small>
    <h2 id="world-prices-title">Seven ways to live around the world</h2>
    <p>From a private island in Belize to a ski home in Zermatt, what comes with the asking price? Choose a destination to see what to compare and where to browse.</p>
    <p>These illustrative price ranges are editorial guides. Individual asking prices and availability change. M means million, and + means some properties exceed the upper figure.</p>
    {markets.map(m => <details key={m.place}>
      <summary><strong>{m.place}</strong><span>{m.kind}</span><b>{m.price}</b></summary>
      <div className="market-notes">
        <p>{m.note}</p>
        {m.links.map(([label, url]) => <a key={url} href={url} target="_blank" rel="noopener noreferrer">{label} ↗</a>)}
      </div>
    </details>)}
  </section>;
}
