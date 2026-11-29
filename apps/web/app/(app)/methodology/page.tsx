import type { Metadata } from "next";
import { PageHeader } from "@/components/page-header";
import { BOUNDARY_CREDIT } from "@/components/map/credit";
import { SeverityLabel } from "@/components/severity-swatch";
import { SEVERITY_CLASSES } from "@/lib/severity";
import classes from "@tigaman/contracts/drought-classes.json";

export const metadata: Metadata = { title: "Methodology" };

const fmt = (n: number) => (n < 0 ? `−${Math.abs(n).toFixed(1)}` : n.toFixed(1));
function range(lower: number | null, upper: number | null) {
  if (lower == null && upper != null) return `SPI-3 ≤ ${fmt(upper)}`;
  if (upper == null && lower != null) return `SPI-3 > ${fmt(lower)}`;
  return `${fmt(lower!)} < SPI-3 ≤ ${fmt(upper!)}`;
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="border-t border-line pt-6">
      <h2 className="mb-3 text-lg font-semibold text-ink">{title}</h2>
      <div className="flex max-w-[68ch] flex-col gap-3 text-[15px] leading-relaxed text-ink">{children}</div>
    </section>
  );
}

const Status = ({ done }: { done: boolean }) => (
  <span className={done ? "font-medium text-forest" : "font-medium text-ink-muted"}>{done ? "Implemented" : "Proposed"}</span>
);

export default function Page() {
  return (
    <article className="flex flex-col gap-8 pb-8">
      <PageHeader
        title="Methodology"
        purpose="What TIGAMAN measures, where the numbers come from, how the two models work, and what this prototype cannot tell you."
      />

      <Section title="Objectives">
        <p>
          TIGAMAN is a master&rsquo;s research prototype. It reports each Eastern Visayas province&rsquo;s drought status for a month
          and gives an experimental outlook for the next month, in words a farmer or resident can read. It also lets a thesis
          panel trace every number back to its source.
        </p>
        <p>It is not an official forecast and does not replace PAGASA advisories.</p>
      </Section>

      <Section title="Coverage">
        <p>
          Six provinces of Region VIII: Biliran, Eastern Samar, Leyte (with Tacloban City and Ormoc City), Northern Samar, Samar and
          Southern Leyte. Values are monthly and province-wide; the system does not resolve individual municipalities.
        </p>
      </Section>

      <Section title="Data sources">
        <p>
          Rainfall is planned to come from CHIRPS (Climate Hazards Group InfraRed Precipitation with Station data), a gridded
          satellite and station product, summed to monthly totals per province. ENSO state comes from NOAA&rsquo;s Oceanic Niño
          Index (ONI), the three-month running mean of sea surface temperature anomalies in the Niño 3.4 region. ONI at or above
          +0.5 is El Niño and at or below −0.5 is La Niña.
        </p>
        <p>
          <strong className="font-semibold">Current state:</strong> every observation and outlook in the prototype is synthetic
          demonstration data and is labelled that way on screen. Real CHIRPS and ONI series are not loaded yet.
        </p>
      </Section>

      <Section title="SPI-3 and the drought classes">
        <p>
          The Standardized Precipitation Index over three months (SPI-3) compares the latest three months of rainfall with the
          long-term record for the same province and season. Zero is normal; negative values are drier than normal. The classes
          below are read from the project&rsquo;s single threshold file, so the map, the tables and the models all use the same
          cut-offs.
        </p>
        <table className="w-full text-sm">
          <caption className="sr-only">SPI-3 drought classes</caption>
          <thead>
            <tr className="border-b border-line text-left text-xs text-ink-muted">
              <th scope="col" className="py-2 pr-3 font-medium">Class</th>
              <th scope="col" className="py-2 font-medium">SPI-3 range</th>
            </tr>
          </thead>
          <tbody>
            {classes.classes.map((c, i) => (
              <tr key={c.id} className="border-b border-line last:border-0">
                <td className="py-2 pr-3">
                  <SeverityLabel classId={SEVERITY_CLASSES[i].id} />
                </td>
                <td className="num py-2">{range(c.lower_exclusive, c.upper_inclusive)}</td>
              </tr>
            ))}
            <tr>
              <td className="py-2 pr-3">
                <SeverityLabel classId={null} />
              </td>
              <td className="py-2 text-ink-muted">SPI-3 missing. Shown as its own state, never as &ldquo;No drought&rdquo;.</td>
            </tr>
          </tbody>
        </table>
        <p>
          Regional summaries count provinces in each class. TIGAMAN does not average SPI-3 across provinces, because an average can
          hide one province in severe drought behind five wet ones.
        </p>
      </Section>

      <Section title="The two models">
        <p>
          A <strong className="font-semibold">Decision Tree classifier</strong> predicts next month&rsquo;s drought class directly.
          A <strong className="font-semibold">K-nearest-neighbours (KNN) regressor</strong> predicts next month&rsquo;s SPI-3
          value, and the class is then derived from the same thresholds. Both use inputs available by the data cutoff: the
          province, observed SPI-3, monthly rainfall and the ONI for the observation month.
        </p>
        <p>
          The outlook shows both results and says whether their classes match. Agreement is not a confidence score: two models
          trained on the same short record can agree and still be wrong.
        </p>
      </Section>

      <Section title="Workflow">
        <ol className="list-decimal space-y-1.5 pl-5">
          <li>Import monthly rainfall and ONI, with the date each value became available.</li>
          <li>Compute SPI-3 per province and assign its class from the threshold file.</li>
          <li>Build model inputs for month t using only values available by the cutoff.</li>
          <li>Run both models for month t + 1 and record the issue time, cutoff and model versions.</li>
          <li>Evaluate on held-out months and publish the metrics on the Evaluation page.</li>
        </ol>
        <ul className="space-y-1 text-sm">
          <li>Steps 1 and 2 (with synthetic data), dashboard, map and exports: <Status done /></li>
          <li>Outlooks from a deterministic mock provider: <Status done /></li>
          <li>Real CHIRPS and ONI ingestion: <Status done={false} /></li>
          <li>Trained scikit-learn models and their evaluation (steps 3 to 5 with real models): <Status done={false} /></li>
        </ul>
      </Section>

      <Section title="Limitations">
        <ul className="list-disc space-y-1.5 pl-5">
          <li>The data shown today is synthetic. It demonstrates the system and says nothing about real conditions.</li>
          <li>Province averages hide local differences inside a province.</li>
          <li>SPI-3 reflects rainfall only. It ignores temperature, soil moisture and irrigation.</li>
          <li>A one-month outlook from a short record carries real uncertainty, and the models have not been evaluated yet.</li>
        </ul>
      </Section>

      <Section title="Sources and credits">
        <ul className="list-disc space-y-1.5 pl-5">
          <li>CHIRPS: Climate Hazards Center, UC Santa Barbara (planned rainfall source).</li>
          <li>Oceanic Niño Index: NOAA Climate Prediction Center (planned ENSO source).</li>
          <li>{BOUNDARY_CREDIT}.</li>
        </ul>
      </Section>
    </article>
  );
}
