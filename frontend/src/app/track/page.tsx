import { Container } from "@/components/ui/Container";
import { TrackReports } from "@/components/TrackReports";

export const metadata = { title: "Track a report — HYGIA" };

export default function TrackPage() {
  return (
    <Container className="max-w-3xl py-12">
      <h1 className="font-serif text-4xl text-forest">Every report has a next step.</h1>
      <p className="mt-3 text-muted">
        Follow the status of reports you submitted. Demo mode shows reports saved on this device.
      </p>
      <div className="mt-8">
        <TrackReports />
      </div>
    </Container>
  );
}