import React, { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import {
  Send,
  Loader2,
  CheckCircle,
  AlertCircle,
  Clock,
  Plus,
  Mic,
  BarChart3,
  Copy,
  Edit,
  Download,
  RotateCcw,
} from "lucide-react";

interface Message {
  id: string;
  type: "user" | "assistant";
  content: string;
  timestamp: Date;
  validationPassed?: boolean;
  usedFallback?: boolean;
}

export default function ChatInterface() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const hasMessages = messages.length > 0;

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    if (inputRef.current) {
      inputRef.current.style.height = "auto";
      inputRef.current.style.height = `${inputRef.current.scrollHeight}px`;
    }
  }, [inputValue]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      type: "user",
      content: inputValue.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputValue("");
    setIsLoading(true);
    setError(null);

    try {
      const response = await fetch("http://127.0.0.1:8000/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: userMessage.content }),
      });

      const rawData = await response.json();

      if (!response.ok) {
        if (Array.isArray(rawData?.detail) && rawData.detail[0]?.msg) {
          const validationError = rawData.detail[0].msg;
          setMessages((prev) => [
            ...prev,
            {
              id: (Date.now() + 1).toString(),
              type: "assistant",
              content: `⚠️ ${validationError}`,
              timestamp: new Date(),
              validationPassed: false,
              usedFallback: false,
            },
          ]);
          return;
        }

        throw new Error(`HTTP error! status: ${response.status}`);
      }

      if (Array.isArray(rawData?.detail) && rawData.detail[0]?.msg) {
        const validationError = rawData.detail[0].msg;
        setMessages((prev) => [
          ...prev,
          {
            id: (Date.now() + 1).toString(),
            type: "assistant",
            content: `⚠️ ${validationError}`,
            timestamp: new Date(),
            validationPassed: false,
            usedFallback: false,
          },
        ]);
      } else {
        let responseText = rawData.response;

        const match = responseText.match(
          /^content="?(.+?)"?\s*additional_kwargs=/s
        );
        if (match) {
          responseText = match[1]
            .replace(/\\n/g, "\n")
            .replace(/\\"/g, '"')
            .trim();
        }

        const assistantMessage: Message = {
          id: (Date.now() + 1).toString(),
          type: "assistant",
          content: responseText,
          timestamp: new Date(rawData.timestamp),
          validationPassed: rawData.validation_passed ?? false,
          usedFallback: rawData.used_fallback ?? false,
        };

        setMessages((prev) => [...prev, assistantMessage]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "An error occurred");
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const formatTimestamp = (timestamp: Date) =>
    timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  if (!hasMessages && !isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex flex-col items-center justify-center px-4">
        <div className="w-full max-w-2xl">
          <div className="text-center mb-8">
            <h1 className="text-4xl font-bold text-white mb-4">
              Ready to tackle some numbers?
            </h1>
          </div>

          <form
            onSubmit={handleSubmit}
            className="w-full max-w-3xl mx-auto px-4"
          >
            <div className="relative bg-neutral-900 border border-neutral-700 rounded-3xl px-3 py-2">
              <div className="flex items-end gap-2">
                {/* Textarea */}
                <textarea
                  ref={inputRef}
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  placeholder="Ask anything"
                  rows={1}
                  onKeyDown={handleKeyPress}
                  className="w-full bg-transparent px-4 py-4 pr-8 text-white placeholder-gray-400 resize-none focus:outline-none ..."
                />

                {/* Floating send button */}
                <button
                  type="submit"
                  disabled={!inputValue.trim()}
                  className="absolute bottom-3 right-3 bg-white text-black p-2 rounded-full shadow-md hover:bg-gray-200 disabled:opacity-40"
                >
                  <Send className="w-5 h-5" />
                </button>
              </div>
            </div>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 flex flex-col">
      <div className="flex-1 overflow-y-auto">
        <div className="max-w-4xl mx-auto px-4 py-6">
          {messages.map((message) => (
            <div key={message.id} className="mb-8">
              {message.type === "user" ? (
                <div className="flex justify-end mb-6">
                  <div className="max-w-2xl bg-blue-600 text-white rounded-2xl px-6 py-4 ml-12">
                    <div className="whitespace-pre-wrap leading-relaxed break-all">
                      <ReactMarkdown>{message.content}</ReactMarkdown>
                    </div>
                    <div className="text-right text-xs text-blue-200 mt-2 opacity-75">
                      {formatTimestamp(message.timestamp)}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="w-full">
                  <div className="text-white text-lg font-medium leading-relaxed whitespace-pre-wrap mb-6">
                    <ReactMarkdown>{message.content}</ReactMarkdown>
                  </div>

                  <div className="flex items-center gap-4 text-sm text-gray-400 border-t border-gray-700/30 pt-3">
                    <div className="flex items-center gap-1">
                      {message.validationPassed ? (
                        <>
                          <CheckCircle className="w-4 h-4 text-green-400" />
                          <span className="text-green-400">Validated</span>
                        </>
                      ) : (
                        <>
                          <AlertCircle className="w-4 h-4 text-yellow-400" />
                          <span className="text-yellow-400">Unvalidated</span>
                        </>
                      )}
                    </div>
                    <div className="flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      <span>{formatTimestamp(message.timestamp)}</span>
                    </div>
                    {message.validationPassed && (
                      <div className="flex items-center gap-1">
                        <Edit className="w-4 h-4 text-blue-400" />
                        <span className="text-blue-400">
                          {message.usedFallback ? "websearch" : "kb"}
                        </span>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          ))}

          {isLoading && (
            <div className="mb-8">
              <div className="flex items-center gap-3 text-gray-300">
                <Loader2 className="w-5 h-5 animate-spin text-blue-400" />
                <span>Thinking...</span>
              </div>
            </div>
          )}

          {error && (
            <div className="mb-8">
              <div className="flex items-center gap-3 text-red-300 bg-red-900/20 border border-red-500/30 rounded-lg px-4 py-3">
                <AlertCircle className="w-5 h-5 text-red-400" />
                <span>Error: {error}</span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      <div className="bg-gray-800/50 border-t border-gray-700/50 backdrop-blur-sm">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <form onSubmit={handleSubmit} className="relative">
            <div className="relative bg-gray-700/50 border border-gray-600/50 rounded-2xl">
              <textarea
                ref={inputRef}
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Ask anything..."
                disabled={isLoading}
                className="w-full bg-transparent px-6 py-4 pr-32 text-white placeholder-gray-400 resize-none focus:outline-none focus:ring-2 focus:ring-blue-500/50 focus:border-blue-500/50 transition-all duration-200 min-h-[60px] max-h-32 rounded-2xl"
                rows={1}
              />
              <div className="absolute right-3 bottom-3 flex items-center gap-2">
                <button
                  type="submit"
                  disabled={!inputValue.trim() || isLoading}
                  className="p-2 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:bg-gray-600"
                >
                  {isLoading ? (
                    <Loader2 className="w-5 h-5 animate-spin text-white" />
                  ) : (
                    <Send className="w-5 h-5 text-white" />
                  )}
                </button>
              </div>
            </div>
          </form>

          <div className="flex items-center justify-center gap-4 mt-3 text-xs text-gray-500">
            <span>Press Enter to send, Shift+Enter for new line</span>
          </div>
        </div>
      </div>
    </div>
  );
}
