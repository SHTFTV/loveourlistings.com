import { PropertyBands, propertyCollections } from "@/components/PropertyBands";
import { MagazineFooter } from "@/components/Magazine";
import { MagazineMasthead, SectionMagazine } from "@/components/SectionMagazine";
import "@/components/magazine.css";

export default function Index() {
  return <div className="lol-magazine">
    <MagazineMasthead collections={propertyCollections} />
    <main>
      <SectionMagazine id="journal" title="The latest" intro="Extraordinary homes and the people who bring them to life." pageHeading />
      <PropertyBands />
    </main>
    <MagazineFooter />
  </div>;
}
