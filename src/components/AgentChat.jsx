import React, { useState, useRef, useEffect } from "react"
import axios from "axios"

export default function AgentChat() {
  const [messages, setMessages] = useState([
    { role: "assistant", type: "text", content: "Hello! I'm your trading agent. Ask me to analyze a stock, review your portfolio, or make a trade. I'll explain my reasoning every step of the way." },
  ])
  const [input, setInput] = useState("")
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  const sendMessage = async () => {
    const text = input.trim()
    if (!text || loading) return
    setInput("")
    setMessages((prev) => [...prev, { role: "user", type: "text", content: text }])
    setLoading(true)

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      })

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ""

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split("\n")
        buffer = lines.pop()

        for (const line of lines) {
          if (!line.trim()) continue
          try {
            const event = JSON.parse(line)
            setMessages((prev) => {
              const last = prev[prev.length - 1]
              if (event.type === "text") {
                if (last?.role === "assistant" && last?.type === "text") {
                  return [...prev.slice(0, -1), { ...last, content: event.content }]
                }
                return [...prev, { role: "assistant", type: "text", content: event.content }]
              }
              if (event.type === "tool_call") {
                return [...prev, { role: "tool", type: "tool_call", name: event.name, input: event.input }]
              }
              if (event.type === "tool_result") {
                return [...prev, { role: "tool", type: "tool_result", name: event.name, result: event.result }]
              }
              return prev
            })
          } catch {
            // skip malformed lines
          }
        }
      }
    } catch (e) {
      setMessages((prev) => [...prev, { role: "assistant", type: "text", content: `Error: ${e.message}` }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={styles.container}>
      <div style={styles.messages}>
        {messages.map((msg, i) => (
          <MessageBubble key={i} msg={msg} />
        ))}
        {loading && (
          <div style={styles.thinking}>
            <span style={styles.dot} />
            <span style={styles.dot} />
            <span style={styles.dot} />
            Agent is thinking...
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div style={styles.inputRow}>
        <input
          style={styles.input}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && sendMessage()}
          placeholder="Ask the agent to analyze a stock, check your portfolio, or make a trade..."
          disabled={loading}
        />
        <button style={{ ...styles.sendBtn, opacity: loading ? 0.5 : 1 }} onClick={sendMessage} disabled={loading}>
          Send
        </button>
      </div>
    </div>
  )
}

function MessageBubble({ msg }) {
  if (msg.role === "user") {
    return <div style={styles.userMsg}>{msg.content}</div>
  }
  if (msg.role === "assistant") {
    return <div style={styles.assistantMsg}>{msg.content}</div>
  }
  if (msg.type === "tool_call") {
    return (
      <div style={styles.toolCard}>
        <div style={styles.toolHeader}>Tool: {msg.name}</div>
        <pre style={styles.toolPre}>{JSON.stringify(msg.input, null, 2)}</pre>
      </div>
    )
  }
  if (msg.type === "tool_result") {
    return (
      <div style={{ ...styles.toolCard, borderColor: "#1a4d2e" }}>
        <div style={{ ...styles.toolHeader, color: "#00d632" }}>Result: {msg.name}</div>
        <pre style={styles.toolPre}>{JSON.stringify(msg.result, null, 2)}</pre>
      </div>
    )
  }
  return null
}

const styles = {
  container: { display: "flex", flexDirection: "column", height: "calc(100vh - 120px)" },
  messages: { flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: "12px", paddingBottom: "16px" },
  userMsg: { alignSelf: "flex-end", background: "#00d632", color: "#000", padding: "10px 16px", borderRadius: "16px 16px 4px 16px", maxWidth: "70%", fontSize: "14px", fontWeight: 500 },
  assistantMsg: { alignSelf: "flex-start", background: "#1a1d27", border: "1px solid #2d3148", color: "#e2e8f0", padding: "12px 16px", borderRadius: "4px 16px 16px 16px", maxWidth: "80%", fontSize: "14px", lineHeight: 1.6, whiteSpace: "pre-wrap" },
  toolCard: { background: "#0f1117", border: "1px solid #2d3148", borderRadius: "8px", padding: "12px", fontSize: "12px" },
  toolHeader: { color: "#94a3b8", marginBottom: "8px", fontWeight: 600, fontFamily: "monospace" },
  toolPre: { margin: 0, color: "#94a3b8", overflowX: "auto", fontSize: "11px" },
  thinking: { display: "flex", alignItems: "center", gap: "8px", color: "#64748b", fontSize: "13px", padding: "8px" },
  dot: { width: "6px", height: "6px", background: "#00d632", borderRadius: "50%", display: "inline-block", animation: "pulse 1.4s infinite" },
  inputRow: { display: "flex", gap: "8px", paddingTop: "16px", borderTop: "1px solid #2d3148" },
  input: { flex: 1, background: "#1a1d27", border: "1px solid #2d3148", color: "#e2e8f0", padding: "12px 16px", borderRadius: "8px", fontSize: "14px", outline: "none" },
  sendBtn: { background: "#00d632", border: "none", color: "#000", padding: "12px 24px", borderRadius: "8px", cursor: "pointer", fontWeight: 700, fontSize: "14px" },
}
