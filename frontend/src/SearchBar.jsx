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
      position: 'absolute',
      top: '20px',
      left: '50%',
      transform: 'translateX(-50%)',
      zIndex: 10,
      width: '400px',
      maxWidth: '90%',
    }}>
      <input
        ref={inputRef}
        type="text"
        placeholder="Search workflow steps (Esc to clear)..."
        value={searchQuery}
        onChange={(e) => setSearchQuery(e.target.value)}
        style={{
          width: '100%',
          padding: '12px 20px',
          fontSize: '14px',
          border: '1px solid #334155',
          borderRadius: '9999px',
          backgroundColor: '#1e293b',
          color: '#f8fafc',
          boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.3)',
          outline: 'none',
          transition: 'all 0.2s',
        }}
      />
    </div>
  );
}
