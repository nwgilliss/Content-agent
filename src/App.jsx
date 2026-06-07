import React, { useState } from "react"
import Dashboard from "./components/Dashboard"
import AgentChat from "./components/AgentChat"
import Portfolio from "./components/Portfolio"

const NAV = ["Dashboard", "Agent Chat", "Portfolio"]

export default function App() {
  const [activeTab, setActiveTab] = useState("Dashboard")

  return (
    <div style={styles.app}>
      <header style={styles.header}>
        <h1 style={styles.title}>Robinhood Trading Agent</h1>
        <nav style={styles.nav}>
          {NAV.map((tab) => (
            <button
              key={tab}
              style={{ ...styles.navBtn, ...(activeTab === tab ? styles.navBtnActive : {}) }}
              onClick={() => setActiveTab(tab)}
            >
              {tab}
            </button>
          ))}
        </nav>
      </header>
      <main style={styles.main}>
        {activeTab === "Dashboard" && <Dashboard />}
        {activeTab === "Agent Chat" && <AgentChat />}
        {activeTab === "Portfolio" && <Portfolio />}
      </main>
    </div>
  )
}

const styles = {
  app: { minHeight: "100vh", background: "#0f1117", color: "#e2e8f0", fontFamily: "system-ui, sans-serif" },
  header: { background: "#1a1d27", borderBottom: "1px solid #2d3148", padding: "16px 24px", display: "flex", alignItems: "center", gap: "32px" },
  title: { margin: 0, fontSize: "20px", fontWeight: 700, color: "#00d632" },
  nav: { display: "flex", gap: "8px" },
  navBtn: { background: "transparent", border: "1px solid #2d3148", color: "#94a3b8", padding: "8px 16px", borderRadius: "6px", cursor: "pointer", fontSize: "14px" },
  navBtnActive: { background: "#00d632", border: "1px solid #00d632", color: "#000" },
  main: { padding: "24px", maxWidth: "1200px", margin: "0 auto" },
}
