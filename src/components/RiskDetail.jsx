import React from 'react'
const Field = ({ label, value }) => {
  if (!value || (Array.isArray(value) && value.length === 0)) return null
  const display = Array.isArray(value) ? value.join(', ') : value
  return (
    <div className="detail-field">
      <span className="detail-label">{label}</span>
      <span className="detail-value">{display}</span>
    </div>
  )
}

const MitigationList = ({ mitigations }) => {
  if (!mitigations || mitigations.length === 0) return null
  const normalized = mitigations.map((item) =>
    typeof item === 'string'
      ? { control_name: item, control_type: null }
      : item
  )
  return (
    <div className="detail-field">
      <span className="detail-label">Mitigations</span>
      <div className="mitigation-list">
        {normalized.map((mitigation, idx) => (
          <div key={`${mitigation.control_name}-${idx}`} className="mitigation-item">
            <div className="mitigation-name">{mitigation.control_name}</div>
            {mitigation.control_type ? (
              <div className="mitigation-meta">{mitigation.control_type}</div>
            ) : null}
          </div>
        ))}
      </div>
    </div>
  )
}

export default function RiskDetail({ risk, onClose }) {
  return (
    <div className="detail-backdrop" onClick={onClose}>
      <div className="detail" onClick={(e) => e.stopPropagation()}>
        <button className="close" onClick={onClose} aria-label="Close detail">
          Close
        </button>
        <div className="detail-header">
          <p className="kicker">{risk.category || 'Uncategorized'}</p>
          <div className="detail-id">ID: {risk.risk_id || 'N/A'}</div>
          <h2>{risk.title || 'Untitled risk'}</h2>
          <p className="detail-desc">{risk.description || 'No description provided.'}</p>
        </div>
        <div className="detail-grid">
          <Field label="Sub-category" value={risk.sub_category} />
          <MitigationList mitigations={risk.mitigations} />
        </div>
        {risk.raw_fields && Object.keys(risk.raw_fields).length ? (
          <div className="detail-raw">
            <h4>Raw Fields</h4>
            <pre>{JSON.stringify(risk.raw_fields, null, 2)}</pre>
          </div>
        ) : null}
      </div>
    </div>
  )
}
