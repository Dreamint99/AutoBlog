import { defaultOgImages } from "@/lib/og";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { getSite } from "@/lib/data";
import { siteBaseUrl } from "@/lib/sites.config";
import { JsonLd, breadcrumbSchema } from "@/lib/seo";
import Link from "next/link";
import { Shell } from "@/sites/ninetymins/Chrome";
import { Livescore, type LsEvent } from "@/sites/ninetymins/Livescore";
import { getScores } from "@/sites/ninetymins/live";
import { HUBS } from "@/sites/ninetymins/events/catalog";
import { sitePrefix } from "@/lib/public-path";
import { fixtures } from "@/sites/ninetymins/engine";

export const dynamic = "force-dynamic";

type P = { params: Promise<{ site: string }> };

export async function generateMetadata({ params }: P): Promise<Metadata> {
  const site = getSite((await params).site);
  if (!site || site.id !== "ninetymins") return {};
  const title = `Live Cricket Scores Today — Tests, ODIs, T20s & Leagues | ${site.name}`;
  const description = "Live cricket scores and today's matches: internationals, T20 leagues and domestic cricket, updated automatically, with match pages for every game.";
  return {
    title,
    description,
    metadataBase: new URL(siteBaseUrl(site)),
    alternates: { canonical: "/cricket" },
    openGraph: { images: defaultOgImages(), title, description, type: "website", url: "/cricket" },
  };
}

export default async function CricketPage({ params }: P) {
  const site = getSite((await params).site);
  if (!site || site.id !== "ninetymins") notFound();
  const base = siteBaseUrl(site);
  const s = sitePrefix(site.id);
  const day = new Date().toISOString().slice(0, 10).replace(/-/g, "");
  let initial: LsEvent[] = [];
  try {
    initial = (await getScores("cricket")) as LsEvent[];
  } catch {}

  // Every cricket tournament with fixtures in the rolling window gets a crawlable link to its hub and to its upcoming match pages
  // (the minor domestic/women's tournaments were otherwise only reachable through hubs nothing linked to).
  type Grp = { league: string; name: string; items: { path: string; label: string; when: string }[] };
  const groups: Grp[] = [];
  try {
    const rows = await fixtures("league LIKE 'cricket-%' AND starts>=? AND starts<?", [new Date(Date.now() - 36 * 3600000).toISOString(), new Date(Date.now() + 8 * 864e5).toISOString()], 300);
    for (const f of rows.slice().sort((a, b) => a.starts.localeCompare(b.starts))) {
      let g = groups.find((x) => x.league === f.league);
      if (!g) groups.push((g = { league: f.league, name: f.ev.leagueName || f.league, items: [] }));
      if (g.items.length < 6)
        g.items.push({ path: f.path, label: `${f.ev.home.name} vs ${f.ev.away.name}`, when: new Date(f.starts).toUTCString().slice(5, 11) });
    }
  } catch {}

  return (
    <Shell site={site}>
      <JsonLd data={breadcrumbSchema([{ name: site.name, url: `${base}/` }, { name: "Live cricket", url: `${base}/cricket` }])} />
      <div className="lv-page">
        <div className="nm-wrap lv-top">
          <h1>
            Live cricket <span>· today&apos;s matches, updated live</span>
          </h1>
        </div>
        <div className="nm-wrap">
          <Livescore initial={initial} day={day} sport="cricket" />
        </div>
        {groups.length ? (
          <section className="nm-wrap nv-sec" aria-labelledby="nv-cr-fx">
            <div className="nv-sec-head">
              <h2 id="nv-cr-fx">Cricket fixtures by tournament</h2>
            </div>
            {groups.map((g) => (
              <div key={g.league}>
                <h3>
                  <Link href={`${s}/league/${g.league}`}>{g.name}: fixtures, scores &amp; standings</Link>
                </h3>
                <ul>
                  {g.items.map((i) => (
                    <li key={i.path}>
                      <Link href={`${s}${i.path}`}>{i.label}</Link> <small>{i.when}</small>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </section>
        ) : null}
        <section className="nm-wrap nv-sec" aria-labelledby="nv-cr-ev">
          <div className="nv-sec-head">
            <h2 id="nv-cr-ev">Competitions ahead</h2>
            <Link href={`${s}/event`}>All hubs</Link>
          </div>
          <ul className="nv-tiles">
            {HUBS.filter((h) => h.sport === "cricket").map((h) => (
              <li key={h.slug}>
                <Link href={`${s}/event/${h.slug}`}>
                  <b>{h.h1}</b>
                  <small>{h.window}</small>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </Shell>
  );
}
