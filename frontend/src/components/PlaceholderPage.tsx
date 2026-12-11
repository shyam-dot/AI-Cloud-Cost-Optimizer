import { Card, CardContent } from "@/components/ui/card";

export function PlaceholderPage({
  title,
  description,
  phase,
}: {
  title: string;
  description: string;
  phase: string;
}) {
  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        <p className="text-sm text-muted-foreground">{description}</p>
      </div>
      <Card>
        <CardContent className="pt-6 text-sm text-muted-foreground">
          Not implemented yet — arrives in {phase}.
        </CardContent>
      </Card>
    </div>
  );
}
