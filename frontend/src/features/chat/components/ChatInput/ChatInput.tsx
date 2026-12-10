import { Send } from "lucide-react";
import "./ChatInput.css";

interface ChatInputProps {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  disabled?: boolean;
}

export default function ChatInput({ value, onChange, onSend, disabled }: ChatInputProps) {
  return (
    <div className="input-row">
      <input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => e.key === "Enter" && onSend()}
        placeholder={disabled ? "Processing a document..." : "Ask about your documents..."}
        disabled={disabled}
      />
      <button className="send-btn" onClick={onSend} disabled={disabled}>
        <Send size={16} />
      </button>
    </div>
  );
}
