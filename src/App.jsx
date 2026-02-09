import React, { useEffect, useMemo, useState } from 'react'
import RiskLibrary from './components/RiskLibrary.jsx'
import { sampleRisks } from './data/sampleRisks.js'

export default function App() {
  const [risks, setRisks] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    let active = true
    async function load() {
      try {
        const res = await fetch('/data/risks.json', { cache: 'no-store' })
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        const data = await res.json()
        if (active) {
          setRisks(Array.isArray(data) ? data : data.risks || [])
        }
      } catch (err) {
        if (active) {
          setError('Falling back to sample data. Run the ingestion script to load real risks.')
          setRisks(sampleRisks)
        }
      } finally {
        if (active) setLoading(false)
      }
    }
    load()
    return () => {
      active = false
    }
  }, [])

  const stats = useMemo(() => {
    return {
      total: risks.length
    }
  }, [risks])

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-text">
          <p className="kicker">Tech Hive Advisory</p>
          <h1>Risk Library</h1>
          <p className="subhead">Search, filter, and inspect risks across AI, Privacy, and Security domains.</p>
        </div>
        <div className="header-stats">
          <div className="stat">
            <span className="stat-label">Total Risks</span>
            <span className="stat-value">{stats.total}</span>
          </div>
          <div className="stat">
            <span className="stat-label">Domains Covered</span>
            <span className="stat-value">AI, Privacy, Security</span>
          </div>
        </div>
      </header>

      {error ? <div className="banner">{error}</div> : null}
      {loading ? (
        <div className="loading">Loading risk library…</div>
      ) : (
        <RiskLibrary risks={risks} />
      )}
    </div>
  )
}
