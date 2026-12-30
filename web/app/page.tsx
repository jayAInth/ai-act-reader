import { Search } from "@/components/search";
import { Toc } from "@/components/toc";
import { contents } from "@/lib/law";

export default function Home() {
  return (
    <>
      <Search />
      <section className="browse">
        <h2>Or open it by chapter</h2>
        <Toc groups={contents("en")} lang="en" />
      </section>
    </>
  );
}
