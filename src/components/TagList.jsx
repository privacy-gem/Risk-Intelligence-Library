import React from 'react'

export default function TagList({ tags = [], limit = 6 }) {
  if (!tags || tags.length === 0) return null
  const shown = tags.slice(0, limit)
  const hiddenCount = tags.length - shown.length
  return (
    <div className="tags">
      {shown.map((tag) => (
        <span key={tag} className="tag">
          {tag}
        </span>
      ))}
      {hiddenCount > 0 ? <span className="tag muted">+{hiddenCount}</span> : null}
    </div>
  )
}
