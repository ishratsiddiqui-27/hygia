import { Container } from "@/components/ui/Container";
import { Button } from "@/components/ui/Button";

export function PageStub({ title, description }: { title: string; description: string }) {
  return (
    <Container className="py-24">
      <p className="text-xs font-semibold uppercase tracking-[0.16em] text-sage">In progress</p>
      <h1 className="mt-3 font-serif text-4xl text-forest">{title}</h1>
      <p className="mt-4 max-w-lg text-muted">{description}</p>
      <Button href="/" variant="secondary" className="mt-8">
        Back to home
      </Button>
    </Container>
  );
}