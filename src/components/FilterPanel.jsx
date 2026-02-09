import React from 'react'

function Select({ label, value, options, onChange }) {
  return (
    <label className="filter-group">
      <span>{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((option) => (
          <option key={option} value={option}>
            {option}
          </option>
        ))}
      </select>
    </label>
  )
}

export default function FilterPanel({ filters, setFilters, facets }) {
  return (
    <div className="filters">
      <h3>Filters</h3>
      <Select
        label="Category"
        value={filters.category}
        options={facets.categories}
        onChange={(category) => setFilters({ ...filters, category })}
      />
      <Select
        label="Sub-category"
        value={filters.subcategory}
        options={facets.subcategories}
        onChange={(subcategory) => setFilters({ ...filters, subcategory })}
      />
      <button
        className="clear"
        onClick={() => setFilters({ q: '', category: 'All', subcategory: 'All' })}
      >
        Clear all
      </button>
    </div>
  )
}
