import React from 'react';

export default function NodePanel({ selectedNode, knowledge, onClose }) {
  if (!selectedNode) {
    return (
      <div style={{
        width: '350px',
        height: '100%',
        backgroundColor: '#1e293b',
        borderLeft: '1px solid #334155',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        padding: '20px',
        color: '#64748b',
        textAlign: 'center',
      }}>
        <svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.5">
          <path strokeLinecap="round" strokeLinejoin="round" d="M11.25 11.25l.041-.02a.75.75 0 111.084 1.085l-.042.022a.75.75 0 01-1.084-1.085zM12 18.75A6.75 6.75 0 1012 5.25a6.75 6.75 0 000 13.5z" />
        </svg>
        <p style={{ marginTop: '12px', fontSize: '14px' }}>Click a node to view full details and execution context.</p>
      </div>
    );
  }

  // Find step knowledge
  const stepId = selectedNode.id;
  const stepKnowledge = knowledge.steps?.find(s => s.step_id === stepId) || {
    step_id: stepId,
    title: selectedNode.data?.label || stepId,
    summary: "No summary details available.",
    description: "No description available.",
    purpose: "",
    activities: [],
    possible_outcomes: [],
    important_notes: [],
    related_documents: []
  };

  const renderList = (title, items) => {
    if (!items || items.length === 0) return null;
    return (
      <div style={{ marginBottom: '20px' }}>
        <h4 style={{ margin: '0 0 8px 0', fontSize: '12px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#94a3b8' }}>
          {title}
        </h4>
        <ul style={{ margin: 0, paddingLeft: '20px', color: '#e2e8f0', fontSize: '13px', lineHeight: '1.6' }}>
          {items.map((item, idx) => (
            <li key={idx} style={{ marginBottom: '4px' }}>{item}</li>
          ))}
        </ul>
      </div>
    );
  };

  return (
    <div style={{
      width: '380px',
      height: '100%',
      backgroundColor: '#1e293b',
      borderLeft: '1px solid #334155',
      display: 'flex',
      flexDirection: 'column',
      color: '#f1f5f9',
      boxShadow: '-4px 0 20px rgba(0, 0, 0, 0.4)',
      zIndex: 5,
    }}>
      {/* Header */}
      <div style={{
        padding: '20px',
        borderBottom: '1px solid #334155',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span style={{
            backgroundColor: '#3b82f6',
            color: '#ffffff',
            padding: '2px 8px',
            borderRadius: '4px',
            fontSize: '12px',
            fontWeight: 'bold',
          }}>
            {stepKnowledge.step_id}
          </span>
          <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 'bold' }}>{stepKnowledge.title}</h3>
        </div>
        <button
          onClick={onClose}
          style={{
            background: 'none',
            border: 'none',
            color: '#94a3b8',
            cursor: 'pointer',
            padding: '4px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            borderRadius: '4px',
          }}
          onMouseEnter={(e) => e.target.style.backgroundColor = '#334155'}
          onMouseLeave={(e) => e.target.style.backgroundColor = 'transparent'}
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
            <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      {/* Content */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        padding: '20px',
      }}>
        <div style={{ marginBottom: '20px' }}>
          <h4 style={{ margin: '0 0 6px 0', fontSize: '12px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#94a3b8' }}>
            Summary
          </h4>
          <p style={{ margin: 0, color: '#e2e8f0', fontSize: '13.5px', lineHeight: '1.5' }}>
            {stepKnowledge.summary}
          </p>
        </div>

        <div style={{ marginBottom: '20px' }}>
          <h4 style={{ margin: '0 0 6px 0', fontSize: '12px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#94a3b8' }}>
            Description
          </h4>
          <p style={{ margin: 0, color: '#cbd5e1', fontSize: '13.5px', lineHeight: '1.6' }}>
            {stepKnowledge.description}
          </p>
        </div>

        {stepKnowledge.purpose && (
          <div style={{ marginBottom: '20px' }}>
            <h4 style={{ margin: '0 0 6px 0', fontSize: '12px', textTransform: 'uppercase', letterSpacing: '0.05em', color: '#94a3b8' }}>
              Purpose
            </h4>
            <p style={{ margin: 0, color: '#cbd5e1', fontSize: '13.5px', lineHeight: '1.6' }}>
              {stepKnowledge.purpose}
            </p>
          </div>
        )}

        {renderList("Activities", stepKnowledge.activities)}
        {renderList("Possible Outcomes", stepKnowledge.possible_outcomes)}
        {renderList("Important Notes", stepKnowledge.important_notes)}
        {renderList("Related Documents", stepKnowledge.related_documents)}
      </div>
    </div>
  );
}
