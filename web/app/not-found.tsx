import Link from "next/link";

export default function NotFound() {
  return (
    <div className="law-head">
      <h1 className="title">There is no such page</h1>
      <p className="lead">
        The Act has Articles 1 to 113 (plus six added in 2026), 14 annexes and 180 recitals.{" "}
        <Link href="/">Search the Act</Link>
      </p>
    </div>
  );
}
