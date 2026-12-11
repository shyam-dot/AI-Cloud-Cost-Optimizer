import { BrainCog } from "lucide-react";

import { ApiErrorNotice } from "@/components/ApiErrorNotice";

export function ModelNotTrainedNotice({ message }: { message: string }) {
  return (
    <ApiErrorNotice
      title="Model not trained yet"
      message={message}
      icon={BrainCog}
      hint="python scripts/train_models.py"
    />
  );
}
