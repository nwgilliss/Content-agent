import React, { useState, useEffect } from "react"
import axios from "axios"

export default function Dashboard() {
  const [account, setAccount] = useState(null)
  const [health, setHealth] = useState(null)
  const [quote, setQuote] = useState(null)
  const [symbol, setSymbol] = useState("AAPL")
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([
      axios.get("/api/health").then((r) => setHealth(r.data)),
      axios.get("/api/account").then((r) => setAccount(r.data)),
    ])
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  const fetchQuote = async () => {
    try {
      const r = await axios.get(`/api/quote/${symbol.toUpperCase()}`)
      setQuote(r.data)
    } catch (e) {
      setQuote({ error: e.message })
    }
  }

  if (loading) return <div style={styles.loading}>Connecting to Robinhood...</div>
  if (error) return <div style={styles.error}>Error: {error}</div>

  return (
    <div>
      {health?.paper_trading && (
        <div style={styles.paperBanner}>PAPER TRADING MODE — No real money will be used</div>
      )}

      <div style={styles.grid}>
        {account && (
          <>
            <StatCard label="Buying Power" value={`$${Number(account.buying_power).toLocaleString("en-US", { minimumFractionDigits: 2 })}`} />
            <StatCard label="Portfolio Value" value={`$${Number(account.portfolio_value).toLocaleString("en-US", { minimumFractionDigits: 2 })}`} />
            <StatCard label="Total Equity" value={`$${Number(account.total_equity).toLocaleString("en-US", { minimumFractionDigits: 2 })}`} />
            <StatCard label="Pattern Day Trader" value={account.pattern_day_trader ? "Yes" : "No"} />
          </>
        )}
      </div>

      <div style={styles.card}>
        <h2 style={styles.cardTitle}>Quick Quote</h2>
        <div style={styles.row}>
          <input
            style={styles.input}
            value={symbol}
            onChange={(e) => setSymbol(e.target.value.toUpperCase())}
            placeholder="Symbol"
            onKeyDown={(e) => e.key === "Enter" && fetchQuote()}
          />
          <button style={styles.btn} onClick={fetchQuote}>Get Quote</button>
        </div>
        {quote && !quote.error && (
          <div style={styles.quoteGrid}>
            <QuoteItem label="Last Price" value={`$${Number(quote.last_trade_price).toFixed(2)}`} />
            <QuoteItem label="Bid" value={`$${Number(quote.bid_price).toFixed(2)}`} />
            <QuoteItem label="Ask" value={`$${Number(quote.ask_price).toFixed(2)}`} />
            <QuoteItem label="Prev Close" value={`$${Number(quote.previous_close).toFixed(2)}`} />
          </div>
        )}
        {quote?.error && <div style={styles.error}>{quote.error}</div>}
      </div>
    </div>
  )
}

function StatCard({ label, value }) {
  return (
    <div style={styles.statCard}>
      <div style={styles.statLabel}>{label}</div>
      <div style={styles.statValue}>{value}</div>
    </div>
  )
}

function QuoteItem({ label, value }) {
  return (
    <div style={styles.quoteItem}>
      <span style={styles.quoteLabel}>{label}</span>
      <span style={styles.quoteValue}>{value}</span>
    </div>
  )
}

const styles = {
  loading: { color: "#94a3b8", textAlign: "center", padding: "48px" },
  error: { color: "#f87171", padding: "12px", background: "#2d1515", borderRadius: "6px", marginBottom: "16px" },
  paperBanner: { background: "#1a2d1a", border: "1px solid #00d632", color: "#00d632", padding: "10px 16px", borderRadius: "6px", marginBottom: "20px", fontWeight: 600, textAlign: "center" },
  grid: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "16px", marginBottom: "24px" },
  statCard: { background: "#1a1d27", border: "1px solid #2d3148", borderRadius: "8px", padding: "20px" },
  statLabel: { color: "#64748b", fontSize: "13px", marginBottom: "8px" },
  statValue: { color: "#e2e8f0", fontSize: "22px", fontWeight: 700 },
  card: { background: "#1a1d27", border: "1px solid #2d3148", borderRadius: "8px", padding: "20px", marginBottom: "20px" },
  cardTitle: { color: "#e2e8f0", fontSize: "16px", fontWeight: 600, marginTop: 0, marginBottom: "16px" },
  row: { display: "flex", gap: "8px", marginBottom: "16px" },
  input: { flex: 1, background: "#0f1117", border: "1px solid #2d3148", color: "#e2e8f0", padding: "10px 12px", borderRadius: "6px", fontSize: "14px" },
  btn: { background: "#00d632", border: "none", color: "#000", padding: "10px 20px", borderRadius: "6px", cursor: "pointer", fontWeight: 600, fontSize: "14px" },
  quoteGrid: { display: "grid", gridTemplateColumns: "repeat(2, 1fr)", gap: "12px" },
  quoteItem: { display: "flex", justifyContent: "space-between", padding: "8px 12px", background: "#0f1117", borderRadius: "6px" },
  quoteLabel: { color: "#64748b", fontSize: "13px" },
  quoteValue: { color: "#e2e8f0", fontSize: "14px", fontWeight: 600 },
}
