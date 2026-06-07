import React, { useState, useEffect } from "react"
import axios from "axios"

export default function Portfolio() {
  const [portfolio, setPortfolio] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const load = () => {
    setLoading(true)
    axios
      .get("/api/portfolio")
      .then((r) => setPortfolio(r.data))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  if (loading) return <div style={styles.loading}>Loading portfolio...</div>
  if (error) return <div style={styles.error}>Error: {error}</div>

  const { account, positions } = portfolio || {}

  return (
    <div>
      <div style={styles.headerRow}>
        <h2 style={styles.heading}>Portfolio</h2>
        <button style={styles.refreshBtn} onClick={load}>Refresh</button>
      </div>

      {account && (
        <div style={styles.summaryGrid}>
          <SummaryItem label="Total Equity" value={`$${Number(account.total_equity).toLocaleString("en-US", { minimumFractionDigits: 2 })}`} />
          <SummaryItem label="Portfolio Value" value={`$${Number(account.portfolio_value).toLocaleString("en-US", { minimumFractionDigits: 2 })}`} />
          <SummaryItem label="Buying Power" value={`$${Number(account.buying_power).toLocaleString("en-US", { minimumFractionDigits: 2 })}`} />
        </div>
      )}

      <div style={styles.card}>
        <h3 style={styles.cardTitle}>Open Positions</h3>
        {!positions || positions.length === 0 ? (
          <div style={styles.empty}>No open positions</div>
        ) : (
          <div style={styles.tableWrapper}>
            <table style={styles.table}>
              <thead>
                <tr>
                  {["Symbol", "Qty", "Avg Cost", "Current Price", "Market Value", "Unrealized P&L", "P&L %"].map((h) => (
                    <th key={h} style={styles.th}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {positions.map((pos, i) => {
                  if (pos.error) return <tr key={i}><td colSpan={7} style={styles.error}>{pos.error}</td></tr>
                  const pnl = pos.unrealized_pnl
                  const pnlPct = pos.unrealized_pnl_pct
                  const pnlColor = pnl >= 0 ? "#00d632" : "#f87171"
                  return (
                    <tr key={i} style={styles.tr}>
                      <td style={{ ...styles.td, fontWeight: 700, color: "#e2e8f0" }}>{pos.symbol}</td>
                      <td style={styles.td}>{pos.quantity}</td>
                      <td style={styles.td}>${Number(pos.average_buy_price).toFixed(2)}</td>
                      <td style={styles.td}>${Number(pos.current_price).toFixed(2)}</td>
                      <td style={styles.td}>${Number(pos.market_value).toFixed(2)}</td>
                      <td style={{ ...styles.td, color: pnlColor }}>${Number(pnl).toFixed(2)}</td>
                      <td style={{ ...styles.td, color: pnlColor }}>{Number(pnlPct).toFixed(2)}%</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}

function SummaryItem({ label, value }) {
  return (
    <div style={styles.summaryCard}>
      <div style={styles.summaryLabel}>{label}</div>
      <div style={styles.summaryValue}>{value}</div>
    </div>
  )
}

const styles = {
  loading: { color: "#94a3b8", textAlign: "center", padding: "48px" },
  error: { color: "#f87171", padding: "12px", background: "#2d1515", borderRadius: "6px", marginBottom: "16px" },
  headerRow: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "20px" },
  heading: { margin: 0, color: "#e2e8f0", fontSize: "20px" },
  refreshBtn: { background: "transparent", border: "1px solid #2d3148", color: "#94a3b8", padding: "8px 16px", borderRadius: "6px", cursor: "pointer", fontSize: "13px" },
  summaryGrid: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "16px", marginBottom: "24px" },
  summaryCard: { background: "#1a1d27", border: "1px solid #2d3148", borderRadius: "8px", padding: "20px" },
  summaryLabel: { color: "#64748b", fontSize: "13px", marginBottom: "8px" },
  summaryValue: { color: "#e2e8f0", fontSize: "22px", fontWeight: 700 },
  card: { background: "#1a1d27", border: "1px solid #2d3148", borderRadius: "8px", padding: "20px" },
  cardTitle: { color: "#e2e8f0", fontSize: "16px", fontWeight: 600, marginTop: 0, marginBottom: "16px" },
  empty: { color: "#64748b", textAlign: "center", padding: "32px" },
  tableWrapper: { overflowX: "auto" },
  table: { width: "100%", borderCollapse: "collapse", fontSize: "13px" },
  th: { color: "#64748b", textAlign: "left", padding: "10px 12px", borderBottom: "1px solid #2d3148", fontWeight: 500 },
  tr: { borderBottom: "1px solid #1e2235" },
  td: { color: "#94a3b8", padding: "12px" },
}
