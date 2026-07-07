import React, { useEffect, useRef } from 'react';

export default function SearchBar({ searchQuery, setSearchQuery }) {
  const inputRef = useRef(null);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        setSearchQuery('');
        if (inputRef.current) {
          inputRef.current.blur();
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [setSearchQuery]);

  return (
    <div style={{
      position: 'relative',
      width: '380px',
      maxWidth: '100%',
      zIndex: 10,
    }}>
      {/* Search Icon */}
      <span style={{
        position: 'absolute',
        left: '14px',
        top: '50%',
        transform: 'translateY(-50%)',
        color: '#64748b',
        fontSize: '14px',
        pointerEvents: 'none',
        display: 'flex',
        alignItems: 'center',
      }}>
        <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
          <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
      </span>

      {/* Input Field */}
      <input
        ref={inputRef}
        type="text"
        placeholder="Search workflow steps..."
        value={searchQuery}
        onChange={(e) => setSearchQuery(e.target.value)}
        style={{
          width: '100%',
          padding: '10px 48px 10px 38px',
          fontSize: '13.5px',
          fontWeight: '500',
          border: '1px solid #334155',
          borderRadius: '20px',
          backgroundColor: '#0f172a',
          color: '#f8fafc',
          outline: 'none',
          boxSizing: 'border-box',
          transition: 'all 0.2s cubic-bezier(0.4, 0, 0.2, 1)',
          boxShadow: 'inset 0 2px 4px rgba(0,0,0,0.1)',
        }}
        onFocus={(e) => {
          e.target.style.borderColor = '#3b82f6';
          e.target.style.boxShadow = '0 0 0 3px rgba(59, 130, 246, 0.15), inset 0 2px 4px rgba(0,0,0,0.1)';
          e.target.style.backgroundColor = '#0b0f19';
        }}
        onBlur={(e) => {
          e.target.style.borderColor = '#334155';
          e.target.style.boxShadow = 'inset 0 2px 4px rgba(0,0,0,0.1)';
          e.target.style.backgroundColor = '#0f172a';
        }}
      />

      {/* Esc Badge or Clear Button */}
      {searchQuery ? (
        <button
          onClick={() => {
            setSearchQuery('');
            if (inputRef.current) inputRef.current.focus();
          }}
          style={{
            position: 'absolute',
            right: '12px',
            top: '50%',
            transform: 'translateY(-50%)',
            border: 'none',
            background: '#1e293b',
            color: '#94a3b8',
            cursor: 'pointer',
            fontSize: '10px',
            fontWeight: 'bold',
            borderRadius: '50%',
            width: '18px',
            height: '18px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: 0,
            transition: 'background-color 0.2s',
          }}
          onMouseEnter={(e) => e.target.style.backgroundColor = '#334155'}
          onMouseLeave={(e) => e.target.style.backgroundColor = '#1e293b'}
        >
          ✕
        </button>
      ) : (
        <span style={{
          position: 'absolute',
          right: '14px',
          top: '50%',
          transform: 'translateY(-50%)',
          backgroundColor: '#1e293b',
          color: '#64748b',
          fontSize: '9px',
          fontWeight: '700',
          padding: '2px 6px',
          borderRadius: '4px',
          border: '1px solid #334155',
          pointerEvents: 'none',
        }}>
          ESC
        </span>
      )}
    </div>
  );
}
