import React from 'react'

export default function SearchBar({ value, onChange }) {
  return (
    <div className="search">
      <input
        type="search"
        placeholder="Search by title, category, sub-category, tags, mitigations…"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
      <span className="search-hint">Press enter to refine</span>
    </div>
  )
}
