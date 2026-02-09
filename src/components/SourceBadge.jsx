import React from 'react'

export default function SourceBadge({ source }) {
  if (!source) return null
  return (
    <div className="source">
      <span className="source-doc">{source.document || 'Unknown source'}</span>
      {source.location ? <span className="source-loc">{source.location}</span> : null}
      {typeof source.confidence === 'number' ? (
        <span className="source-conf">{Math.round(source.confidence * 100)}%</span>
      ) : null}
    </div>
  )
}
