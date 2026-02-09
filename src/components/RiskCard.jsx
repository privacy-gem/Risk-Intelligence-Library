import React from 'react'
export default function RiskCard({ risk, onOpen }) {
  const tags = []
  if (risk.references_tags?.tags?.length) {
    tags.push(...risk.references_tags.tags)
  }
  if (risk.references_tags?.references?.length) {
    tags.push(...risk.references_tags.references)
  }

  return (
    <article className="card" onClick={onOpen} role="button" tabIndex={0}>
      <div className="card-id">ID: {risk.risk_id || 'N/A'}</div>
      <div className="card-header">
        <span className="chip">{risk.category || 'Uncategorized'}</span>
      </div>
      <h3>{risk.title || 'Untitled risk'}</h3>
      <p className="card-desc">{risk.description || 'No description provided.'}</p>
      {tags.length ? (
        <div className="card-tags">
          {tags.map((tag) => (
            <span key={`${risk.risk_id}-${tag}`} className="tag subtle">
              {tag}
            </span>
          ))}
        </div>
      ) : null}
    </article>
  )
}
