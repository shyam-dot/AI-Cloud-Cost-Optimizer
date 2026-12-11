import { useMutation, useQuery } from "@tanstack/react-query";
import { AlertCircle, Bot, Send, User } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { type ChatResponse, fetchAiStatus, sendChatMessage } from "@/lib/api";
import { cn } from "@/lib/utils";

const EXAMPLE_QUESTIONS = [
  "Why did my cloud cost increase?",
  "Which resources are wasting money?",
  "How much can I save?",
  "Why should VM-134 be rightsized?",
];

interface ChatMessage {
  role: "user" | "assistant" | "error";
  content: string;
  context?: ChatResponse["context"];
}

export function AiAssistantPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");

  const statusQuery = useQuery({
    queryKey: ["ai-status"],
    queryFn: fetchAiStatus,
    refetchInterval: 30000,
  });

  const chatMutation = useMutation({
    mutationFn: sendChatMessage,
    onSuccess: (data) => {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: data.answer, context: data.context },
      ]);
    },
    onError: (error: Error) => {
      setMessages((prev) => [...prev, { role: "error", content: error.message }]);
    },
  });

  const ask = (question: string) => {
    const trimmed = question.trim();
    if (!trimmed || chatMutation.isPending) return;
    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setInput("");
    chatMutation.mutate(trimmed);
  };

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">AI Assistant</h1>
          <p className="text-sm text-muted-foreground">
            Ask questions about your cloud spend. The assistant (Ollama +
            Qwen, running locally) only narrates numbers the backend has
            already computed — it never invents costs or savings.
          </p>
        </div>
        {!statusQuery.isLoading && (
          <Badge
            variant="outline"
            className={cn(
              "shrink-0 gap-1.5",
              statusQuery.data?.available
                ? "border-status-good/40 text-status-good"
                : "border-status-warning/40 text-status-warning"
            )}
          >
            <span
              className={cn(
                "h-1.5 w-1.5 rounded-full",
                statusQuery.data?.available ? "bg-status-good" : "bg-status-warning"
              )}
            />
            {statusQuery.data?.available ? `${statusQuery.data.model} ready` : "Ollama unavailable"}
          </Badge>
        )}
      </div>

      {!statusQuery.isLoading && !statusQuery.data?.available && (
        <Card className="border-dashed">
          <CardContent className="flex flex-col items-center gap-2 py-8 text-center">
            <AlertCircle className="h-6 w-6 text-muted-foreground" />
            <p className="text-sm text-muted-foreground">
              Could not reach Ollama at {statusQuery.data?.base_url}. Start it with{" "}
              <code className="rounded bg-muted px-1.5 py-0.5 text-xs">ollama serve</code> and make
              sure the <code className="rounded bg-muted px-1.5 py-0.5 text-xs">{statusQuery.data?.model}</code>{" "}
              model is pulled. The rest of the app works normally without it.
            </p>
          </CardContent>
        </Card>
      )}

      <Card className="flex flex-1 flex-col">
        <CardContent className="flex min-h-[420px] flex-col gap-4 pt-6">
          <div className="flex flex-1 flex-col gap-4 overflow-y-auto">
            {messages.length === 0 ? (
              <div className="flex flex-col gap-3">
                <p className="text-sm text-muted-foreground">Try asking:</p>
                <div className="flex flex-wrap gap-2">
                  {EXAMPLE_QUESTIONS.map((q) => (
                    <button
                      key={q}
                      onClick={() => ask(q)}
                      className="rounded-full border border-border px-3 py-1.5 text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((message, i) => <ChatBubble key={i} message={message} />)
            )}
            {chatMutation.isPending && (
              <ChatBubble
                message={{
                  role: "assistant",
                  content:
                    "Thinking... this runs on local CPU and can take a minute or two for a detailed question.",
                }}
              />
            )}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              ask(input);
            }}
            className="flex items-center gap-2 border-t border-border pt-4"
          >
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about your cloud spend..."
              disabled={chatMutation.isPending}
            />
            <Button type="submit" disabled={chatMutation.isPending || !input.trim()}>
              <Send className="h-4 w-4" />
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

function ChatBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  const isError = message.role === "error";

  return (
    <div className={cn("flex gap-3", isUser && "flex-row-reverse")}>
      <div
        className={cn(
          "flex h-7 w-7 shrink-0 items-center justify-center rounded-full",
          isUser ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"
        )}
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>
      <div
        className={cn(
          "flex max-w-[80%] flex-col gap-2 rounded-lg px-3 py-2 text-sm",
          isUser
            ? "bg-primary text-primary-foreground"
            : isError
              ? "border border-destructive/40 bg-destructive/10 text-destructive"
              : "bg-muted"
        )}
      >
        <p className="whitespace-pre-wrap">{message.content}</p>
        {message.context && (
          <details className="text-xs opacity-80">
            <summary className="cursor-pointer select-none">Data used</summary>
            <pre className="mt-2 max-h-64 overflow-auto rounded bg-background/50 p-2 text-[11px]">
              {JSON.stringify(message.context, null, 2)}
            </pre>
          </details>
        )}
      </div>
    </div>
  );
}
