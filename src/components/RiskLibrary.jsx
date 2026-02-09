import React, { useMemo, useState, useEffect } from 'react'
import RiskCard from './RiskCard.jsx'
import RiskDetail from './RiskDetail.jsx'
import SearchBar from './SearchBar.jsx'
import FilterPanel from './FilterPanel.jsx'

function normalizeText(value) {
  return (value || '').toString().toLowerCase()
}

function matchesQuery(risk, query) {
  if (!query) return true
  const sub = risk.sub_category ? [risk.sub_category] : []
  const tags = (risk.references_tags && risk.references_tags.tags) || []
  const haystack = [
    risk.title,
    risk.description,
    risk.category,
    ...sub,
    ...tags,
    ...(risk.mitigations || []).map((m) => (typeof m === 'string' ? m : m.control_name))
  ]
    .map(normalizeText)
    .join(' ')
  return haystack.includes(query)
}

function parseInitialState() {
  const params = new URLSearchParams(window.location.search)
  return {
    q: params.get('q') || '',
    category: params.get('category') || 'All',
    subcategory: params.get('subcategory') || 'All'
  }
}

export default function RiskLibrary({ risks }) {
  const [selected, setSelected] = useState(null)
  const [filters, setFilters] = useState(parseInitialState)

  useEffect(() => {
    const params = new URLSearchParams()
    if (filters.q) params.set('q', filters.q)
    if (filters.category !== 'All') params.set('category', filters.category)
    if (filters.subcategory !== 'All') params.set('subcategory', filters.subcategory)
    const url = `${window.location.pathname}?${params.toString()}`
    window.history.replaceState({}, '', url)
  }, [filters])

  const facets = useMemo(() => {
    const categories = new Set()
    const subcategories = new Set()
    risks.forEach((risk) => {
      if (risk.category) categories.add(risk.category)
      if (risk.sub_category) subcategories.add(risk.sub_category)
    })
    return {
      categories: ['All', ...Array.from(categories).sort()],
      subcategories: ['All', ...Array.from(subcategories).sort()]
    }
  }, [risks])

  const filtered = useMemo(() => {
    const q = normalizeText(filters.q)
    return risks.filter((risk) => {
      if (filters.category !== 'All' && risk.category !== filters.category) return false
      if (filters.subcategory !== 'All') {
        if (risk.sub_category !== filters.subcategory) return false
      }
      return matchesQuery(risk, q)
    })
  }, [filters, risks])

  return (
    <div className="library">
      <aside className="sidebar">
        <FilterPanel filters={filters} setFilters={setFilters} facets={facets} />
      </aside>
      <section className="content">
        <SearchBar value={filters.q} onChange={(q) => setFilters({ ...filters, q })} />
        <div className="results-meta">
          <span>{filtered.length} risks</span>
          <span className="meta-pill">Curated</span>
        </div>
        <div className="grid">
          {filtered.map((risk) => (
            <RiskCard key={risk.risk_id || risk.id} risk={risk} onOpen={() => setSelected(risk)} />
          ))}
        </div>
      </section>
      {selected ? (
        <RiskDetail risk={selected} onClose={() => setSelected(null)} />
      ) : null}
    </div>
  )
}
