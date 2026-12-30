import Link from "next/link";

export default function NotFound() {
  return (
    <main id="main" className="page" tabIndex={-1}>
      <h1>There is no such page</h1>
      <p>
        The Act has Articles 1 to 113 (plus six added in 2026), 14 annexes and 180 recitals.{" "}
        <Link href="/en/">Browse the Act</Link> or <Link href="/">ask a question</Link>.
      </p>
    </main>
  );
}
