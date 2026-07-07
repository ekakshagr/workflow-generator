import React from 'react';

export default function NodePanel({ selectedNode, knowledge, onClose }) {
  if (!selectedNode) {
    return (
      <div style={{
        width: '380px',
        height: '100%',
        backgroundColor: '#090f19',
        borderLeft: '1px solid #1e293b',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        padding: '30px',
        color: '#64748b',
        textAlign: 'center',
        fontFamily: "'Plus Jakarta Sans', sans-serif",
      }}>
        <div style={{
          width: '72px',
          height: '72px',
          borderRadius: '50%',
          backgroundColor: '#0f172a',
          border: '1px solid #1e293b',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          marginBottom: '20px',
          boxShadow: '0 8px 16px rgba(0,0,0,0.2)',
        }}>
          <svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" fill="none" viewBox="0 0 24 24" stroke="#3b82f6" strokeWidth="1.5">
            <path strokeLinecap="round" strokeLinejoin="round" d="M15.042 9.152c.582.448 1.148.89 1.676 1.345m-1.676-1.345c-.528-.407-1.148-.815-1.859-1.224m3.535 2.569c.528.407 1.01 1.01 1.442 1.808m-1.442-1.808a26.236 26.236 0 00-3.535-2.569m3.535 2.569L12 14.152M9.152 15.042c-.448.582-.89 1.148-1.345 1.676m1.345-1.676c.407-.528.815-1.148 1.224-1.859m-2.569 3.535c-.407.528-1.01 1.01-1.808 1.442m1.808-1.442a26.236 26.236 0 012.569-3.535m-2.569 3.535L5.848 12m10.304-4.848a4.848 4.848 0 11-6.856 6.856 4.848 4.848 0 016.856-6.856z" />
          </svg>
        </div>
        <h3 style={{ margin: '0 0 8px 0', fontSize: '16px', fontWeight: '700', color: '#cbd5e1' }}>
          Node Inspector
        </h3>
        <p style={{ margin: 0, fontSize: '13px', lineHeight: '1.6', color: '#475569' }}>
          Click any step in the workflow diagram to view its details, specific activities, and generated knowledge.
        </p>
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

  const getListIcon = (title) => {
    switch (title) {
      case "Activities":
        return (
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="#10b981" strokeWidth="2.5">
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        );
      case "Possible Outcomes":
        return (
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="#3b82f6" strokeWidth="2.5">
            <path strokeLinecap="round" strokeLinejoin="round" d="M13 5l7 7-7 7M5 5l7 7-7 7" />
          </svg>
        );
      case "Important Notes":
        return (
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="#f59e0b" strokeWidth="2.5">
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        );
      case "Related Documents":
        return (
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="#a855f7" strokeWidth="2.5">
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        );
      default:
        return null;
    }
  };

  const renderSection = (title, items) => {
    if (!items || items.length === 0) return null;
    return (
      <div style={{ marginBottom: '24px' }}>
        <h4 style={{
          margin: '0 0 10px 0',
          fontSize: '11px',
          fontWeight: '700',
          textTransform: 'uppercase',
          letterSpacing: '0.08em',
          color: '#64748b',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          {title}
        </h4>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {items.map((item, idx) => (
            <div
              key={idx}
              style={{
                display: 'flex',
                alignItems: 'flex-start',
                gap: '10px',
                backgroundColor: '#0f172a',
                border: '1px solid #1e293b',
                padding: '10px 12px',
                borderRadius: '8px',
                fontSize: '13px',
                lineHeight: '1.5',
                color: '#cbd5e1',
              }}
            >
              <span style={{ marginTop: '2px', display: 'flex', alignItems: 'center' }}>
                {getListIcon(title)}
              </span>
              <span style={{ flex: 1 }}>{item}</span>
            </div>
          ))}
        </div>
      </div>
    );
  };

  return (
    <div style={{
      width: '380px',
      height: '100%',
      backgroundColor: '#090f19',
      borderLeft: '1px solid #1e293b',
      display: 'flex',
      flexDirection: 'column',
      color: '#f1f5f9',
      boxShadow: '-10px 0 30px rgba(0, 0, 0, 0.5)',
      zIndex: 5,
      fontFamily: "'Plus Jakarta Sans', sans-serif",
    }}>
      {/* Header */}
      <div style={{
        padding: '20px 24px',
        borderBottom: '1px solid #1e293b',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        backgroundColor: '#0f172a',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', overflow: 'hidden' }}>
          <span style={{
            background: 'linear-gradient(135deg, #3b82f6, #1d4ed8)',
            color: '#ffffff',
            padding: '4px 10px',
            borderRadius: '6px',
            fontSize: '12px',
            fontWeight: '800',
            boxShadow: '0 0 10px rgba(59, 130, 246, 0.4)',
            flexShrink: 0,
          }}>
            {stepKnowledge.step_id}
          </span>
          <h3 style={{
            margin: 0,
            fontSize: '15px',
            fontWeight: '700',
            color: '#f8fafc',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap',
            fontFamily: "'Outfit', sans-serif"
          }} title={stepKnowledge.title}>
            {stepKnowledge.title}
          </h3>
        </div>
        <button
          onClick={onClose}
          style={{
            background: 'none',
            border: 'none',
            color: '#64748b',
            cursor: 'pointer',
            padding: '6px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            borderRadius: '6px',
            transition: 'all 0.2s',
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.backgroundColor = '#1e293b';
            e.currentTarget.style.color = '#f8fafc';
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.backgroundColor = 'transparent';
            e.currentTarget.style.color = '#64748b';
          }}
        >
          <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
            <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      {/* Content */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        padding: '24px',
      }}>
        {/* Summary Card */}
        <div style={{
          backgroundColor: '#0f172a',
          border: '1px solid #1e293b',
          borderRadius: '12px',
          padding: '16px',
          marginBottom: '24px',
          boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1)',
        }}>
          <h4 style={{
            margin: '0 0 6px 0',
            fontSize: '11px',
            fontWeight: '700',
            textTransform: 'uppercase',
            letterSpacing: '0.08em',
            color: '#3b82f6'
          }}>
            Summary
          </h4>
          <p style={{
            margin: 0,
            color: '#f1f5f9',
            fontSize: '13.5px',
            lineHeight: '1.6',
            fontWeight: '500'
          }}>
            {stepKnowledge.summary}
          </p>
        </div>

        {/* Description */}
        <div style={{ marginBottom: '24px' }}>
          <h4 style={{
            margin: '0 0 8px 0',
            fontSize: '11px',
            fontWeight: '700',
            textTransform: 'uppercase',
            letterSpacing: '0.08em',
            color: '#64748b'
          }}>
            Description
          </h4>
          <p style={{
            margin: 0,
            color: '#cbd5e1',
            fontSize: '13.5px',
            lineHeight: '1.6',
            whiteSpace: 'pre-wrap'
          }}>
            {stepKnowledge.description}
          </p>
        </div>

        {/* Purpose */}
        {stepKnowledge.purpose && (
          <div style={{
            marginBottom: '24px',
            borderLeft: '3px solid #3b82f6',
            paddingLeft: '14px',
          }}>
            <h4 style={{
              margin: '0 0 4px 0',
              fontSize: '11px',
              fontWeight: '700',
              textTransform: 'uppercase',
              letterSpacing: '0.08em',
              color: '#64748b'
            }}>
              Purpose
            </h4>
            <p style={{
              margin: 0,
              color: '#cbd5e1',
              fontSize: '13px',
              lineHeight: '1.6',
              fontStyle: 'italic'
            }}>
              "{stepKnowledge.purpose}"
            </p>
          </div>
        )}

        {/* Dynamic Lists */}
        {renderSection("Activities", stepKnowledge.activities)}
        {renderSection("Possible Outcomes", stepKnowledge.possible_outcomes)}
        {renderSection("Important Notes", stepKnowledge.important_notes)}
        {renderSection("Related Documents", stepKnowledge.related_documents)}
      </div>
    </div>
  );
}
