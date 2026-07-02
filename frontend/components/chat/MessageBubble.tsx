import { NebulaCore } from "@/components/ui/NebulaCore";

type Props = {
  role: "user" | "assistant";
  content: string;
};

export function MessageBubble({ role, content }: Props) {
  const isUser = role === "user";
  return (
    <div className={`flex gap-3 ${isUser ? "flex-row-reverse" : ""}`}>
      {!isUser && (
        <div className="mt-1 shrink-0">
          <NebulaCore size={24} />
        </div>
      )}
      <div
        className={`max-w-[70%] rounded-2xl px-4 py-2.5 text-[15px] leading-relaxed ${
          isUser
            ? "bg-accent-violet text-white"
            : "bg-surface text-text-primary border border-border"
        }`}
      >
        <p className="whitespace-pre-wrap">{content}</p>
      </div>
    </div>
  );
}
