import React, { useEffect, useRef, useState } from 'react';
import { Send, Trash2, Sparkles, ShieldAlert, CheckCircle2, Info } from 'lucide-react';
import { useSafeSky } from '../context/SafeSkyContext';
import { extractApiError, safeSkyApi } from '../services/api';
import MascotBadge from '../components/common/MascotBadge';
import AqiBadge from '../components/common/AqiBadge';

const SUGGESTED_QUESTIONS = [
  'Is it safe to go outside today?',
  'How can I protect my family from pollution?',
  'What should I do when PM2.5 increases?',
  'How can I improve indoor air quality?',
  'What are the best sustainable commuting options?',
  "Explain my area's current air quality.",
];

function renderInlineBold(text) {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) =>
    part.startsWith('**') && part.endsWith('**') ? (
      <strong key={idx} className="font-semibold text-[#172554]">
        {part.slice(2, -2)}
      </strong>
    ) : (
      <React.Fragment key={idx}>{part}</React.Fragment>
    )
  );
}

function FormattedReply({ text }) {
  if (!text) return null;
  const blocks = text.split(/\n{2,}/);

  return (
    <div className="space-y-2.5 leading-relaxed">
      {blocks.map((block, bIdx) => {
        const lines = block.split('\n').map((l) => l.trim()).filter(Boolean);
        const isList = lines.length > 0 && lines.every((l) => /^([-•*]|\d+\.)\s+/.test(l));

        if (isList) {
          return (
            <ul key={bIdx} className="list-disc pl-5 space-y-1">
              {lines.map((line, lIdx) => (
                <li key={lIdx}>{renderInlineBold(line.replace(/^([-•*]|\d+\.)\s+/, ''))}</li>
              ))}
            </ul>
          );
        }

        return (
          <div key={bIdx} className="space-y-1">
            {lines.map((line, lIdx) => {
              if (/^([-•*]|\d+\.)\s+/.test(line)) {
                return (
                  <p key={lIdx} className="pl-3">
                    • {renderInlineBold(line.replace(/^([-•*]|\d+\.)\s+/, ''))}
                  </p>
                );
              }
              return <p key={lIdx}>{renderInlineBold(line)}</p>;
            })}
          </div>
        );
      })}
    </div>
  );
}

export default function AssistantPage() {
  const { sessionId, selectedLocation, aqiStandard, airQuality } = useSafeSky();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [error, setError] = useState(null);
  const bottomRef = useRef(null);
  const streamAbortRef = useRef(null);

  useEffect(() => {
    return () => {
      streamAbortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    let active = true;
    safeSkyApi
      .getChatHistory(sessionId)
      .then((res) => {
        if (active && res?.messages) {
          setMessages(res.messages);
        }
      })
      .catch(() => {})
      .finally(() => {
        if (active) setHistoryLoading(false);
      });
    return () => {
      active = false;
    };
  }, [sessionId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const sendMessage = async (textOverride = null) => {
    const text = (textOverride ?? input).trim();
    if (!text || loading) return;

    setError(null);
    if (!textOverride) setInput('');

    const optimisticUser = {
      role: 'user',
      content: text,
      timestamp: new Date().toISOString(),
    };
    const payload = {
      session_id: sessionId,
      message: text,
      latitude: selectedLocation?.latitude,
      longitude: selectedLocation?.longitude,
      location_name: selectedLocation?.name,
      aqi_standard: aqiStandard,
    };

    setMessages((prev) => [...prev, optimisticUser]);
    setLoading(true);

    if (typeof safeSkyApi.streamAssistantChat === 'function') {
      const streamId = `stream_${Date.now()}`;
      let receivedAnyDelta = false;
      let streamError = null;
      const controller = new AbortController();
      streamAbortRef.current = controller;

      try {
        await safeSkyApi.streamAssistantChat(payload, {
          signal: controller.signal,
          onDelta: (chunk) => {
            if (!chunk) return;
            if (!receivedAnyDelta) {
              receivedAnyDelta = true;
              setStreaming(true);
              setMessages((prev) => [
                ...prev,
                {
                  id: streamId,
                  role: 'assistant',
                  content: chunk,
                  streaming: true,
                  timestamp: new Date().toISOString(),
                },
              ]);
            } else {
              setMessages((prev) =>
                prev.map((m) => (m.id === streamId ? { ...m, content: m.content + chunk } : m))
              );
            }
          },
          onDone: (evt) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === streamId
                  ? {
                      ...m,
                      streaming: false,
                      ai_available: evt.ai_available,
                      model_used: evt.model_used,
                      timestamp: evt.timestamp || m.timestamp,
                      structured: {
                        reply: m.content,
                        data_sources_and_timestamps: evt.data_sources_and_timestamps || [],
                      },
                    }
                  : m
              )
            );
          },
          onError: (evt) => {
            streamError = evt?.detail || 'SafeSky AI is temporarily unable to answer right now.';
          },
        });

        if (streamError && !receivedAnyDelta) {
          throw new Error(streamError);
        }
        if (receivedAnyDelta) {
          return;
        }
      } catch (err) {
        if (err?.name === 'AbortError' || receivedAnyDelta) {
          if (streamError) setError(streamError);
          return;
        }
        // Fallback to standard JSON endpoint below if streaming failed before first token
      } finally {
        streamAbortRef.current = null;
        setStreaming(false);
        setLoading(false);
      }
    }

    setLoading(true);
    try {
      const res = await safeSkyApi.chatWithAssistant(payload);

      const assistantMsg = {
        role: 'assistant',
        content: res.structured.reply,
        structured: res.structured,
        ai_available: res.ai_available,
        model_used: res.model_used,
        timestamp: res.timestamp,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      setError(extractApiError(err, 'SafeSky AI could not process your question.'));
    } finally {
      setLoading(false);
      setStreaming(false);
    }
  };

  const handleClearChat = async () => {
    await safeSkyApi.clearChatHistory(sessionId).catch(() => {});
    setMessages([]);
    setError(null);
  };

  return (
    <div className="space-y-4">
      {/* Header Banner */}
      <div className="rounded-2xl sky-banner-bg text-white p-5 shadow-soft flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="rounded-2xl bg-white/90 p-2 shadow-xs">
            <MascotBadge size="md" alt="SafeSky AI Assistant Mascot" />
          </div>
          <div>
            <h1 className="text-xl sm:text-2xl font-extrabold">SafeSky AI Assistant</h1>
            <p className="text-xs sm:text-sm text-sky-50/90">
              Context-aware reasoning grounded in live readings for{' '}
              <strong>{selectedLocation?.name}</strong>
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2.5">
          {airQuality?.active_classification && (
            <AqiBadge classification={airQuality.active_classification} compact />
          )}
          <button
            type="button"
            onClick={handleClearChat}
            className="inline-flex items-center gap-1.5 rounded-xl bg-white/20 hover:bg-white/30 px-3 py-2 text-xs font-semibold text-white transition"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Clear Chat
          </button>
        </div>
      </div>

      {/* Suggested Questions */}
      <div className="flex flex-wrap gap-2.5" aria-label="Suggested questions">
        {SUGGESTED_QUESTIONS.map((q) => (
          <button
            key={q}
            type="button"
            onClick={() => sendMessage(q)}
            disabled={loading}
            className="rounded-full neu-btn-soft px-3.5 py-1.5 text-xs font-medium text-[#1D4ED8] disabled:opacity-50"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Chat Thread */}
      <div className="rounded-3xl neu-panel flex flex-col h-[540px]">
        <div
          aria-live="polite"
          aria-label="Conversation messages"
          className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4"
        >
          {historyLoading ? (
            <p className="text-xs text-[#64748B] text-center py-8">Loading conversation...</p>
          ) : messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto gap-3">
              <MascotBadge size="lg" animate alt="SafeSky friendly greeting" />
              <h2 className="text-lg font-bold text-[#172554]">
                Hi! I’m SafeSky, your air quality companion.
              </h2>
              <p className="text-sm text-[#64748B]">
                Ask me anything about outdoor safety, protecting children or older adults, indoor
                ventilation, or sustainable commuting in {selectedLocation?.name}.
              </p>
            </div>
          ) : (
            messages.map((msg, idx) => {
              const isUser = msg.role === 'user';
              const s = msg.structured;

              return (
                <div
                  key={`${msg.timestamp || idx}-${idx}`}
                  className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}
                >
                  {!isUser && (
                    <div className="shrink-0 mt-1">
                      <MascotBadge size="xs" />
                    </div>
                  )}

                  <div
                    className={`max-w-[85%] sm:max-w-[75%] rounded-2xl px-4 py-3 text-sm ${
                      isUser
                        ? 'neu-btn-primary text-white rounded-br-sm'
                        : 'neu-card text-[#172554] rounded-bl-sm space-y-2.5'
                    }`}
                  >
                    {isUser ? (
                      <p className="leading-relaxed whitespace-pre-line">{msg.content}</p>
                    ) : (
                      <FormattedReply text={msg.content} />
                    )}

                    {!isUser && s && (
                      <div className="space-y-2 pt-1 text-xs">
                        {s.situation_summary && (
                          <div className="rounded-xl bg-white/80 p-2.5 border border-sky-100">
                            <span className="font-semibold text-[#1D4ED8]">Situation: </span>
                            {s.situation_summary}
                          </div>
                        )}
                        {s.what_it_means && (
                          <p className="text-[#172554]">
                            <strong>What it means:</strong> {s.what_it_means}
                          </p>
                        )}
                        {s.recommended_actions?.length > 0 && (
                          <div>
                            <p className="font-semibold text-emerald-700 flex items-center gap-1 mb-1">
                              <CheckCircle2 className="w-3.5 h-3.5" />
                              Recommended Actions
                            </p>
                            <ul className="list-disc pl-5 space-y-0.5">
                              {s.recommended_actions.map((act, i) => (
                                <li key={i}>{act}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                        {s.precautions?.length > 0 && (
                          <div className="rounded-xl bg-amber-50 border border-amber-200 p-2.5 text-amber-900">
                            <p className="font-semibold flex items-center gap-1 mb-1">
                              <ShieldAlert className="w-3.5 h-3.5" />
                              Precautions
                            </p>
                            <ul className="list-disc pl-4 space-y-0.5">
                              {s.precautions.map((pre, i) => (
                                <li key={i}>{pre}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                        {s.explanation && (
                          <p className="text-[#64748B]">
                            <strong>Why this fits:</strong> {s.explanation}
                          </p>
                        )}
                        {s.estimated_impact && (
                          <p className="text-emerald-800">
                            <strong>Estimated impact:</strong> {s.estimated_impact}
                          </p>
                        )}
                        {s.data_sources_and_timestamps?.length > 0 && (
                          <p className="text-[11px] text-[#64748B] flex items-center gap-1 pt-1 border-t border-sky-100">
                            <Info className="w-3 h-3 shrink-0" />
                            {s.data_sources_and_timestamps.join(' · ')}
                          </p>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              );
            })
          )}

          {loading && !streaming && (
            <div className="flex items-center gap-3">
              <MascotBadge size="xs" animate />
              <div className="rounded-2xl neu-inset px-4 py-2.5 text-xs text-[#475569] flex items-center gap-2">
                <Sparkles className="w-3.5 h-3.5 text-[#38BDF8] animate-spin" />
                SafeSky AI is checking live air quality...
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {error && (
          <div role="alert" className="mx-4 mb-2 rounded-xl bg-red-50 border border-red-200 px-3 py-2 text-xs text-red-700">
            {error}
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="p-3 sm:p-4 flex gap-3 items-center"
        >
          <input
            type="text"
            aria-label="Ask SafeSky AI a question"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={`Ask SafeSky AI about air quality in ${selectedLocation?.name || 'your area'}...`}
            className="flex-1 rounded-full neu-input px-5 py-3 text-sm"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="inline-flex items-center gap-2 rounded-full neu-btn-primary px-5 py-3 text-sm font-semibold text-white disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </div>
    </div>
  );
}

