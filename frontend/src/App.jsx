import React, { useState, useEffect } from 'react';
import SearchBar from './SearchBar.jsx';
import WorkflowGraph from './WorkflowGraph.jsx';
import NodePanel from './NodePanel.jsx';

export default function App() {
  const [data, setData] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedNode, setSelectedNode] = useState(null);

  useEffect(() => {
    // Try to load from script tag injected by Python
    const scriptTag = document.getElementById('workflow-data');
    if (scriptTag) {
      try {
        const parsed = JSON.parse(scriptTag.textContent);
        setData(parsed);
      } catch (err) {
        console.error('Failed to parse injected workflow data:', err);
      }
    }
  }, []);

  if (!data) {
    return (
      <div style={{
        width: '100vw',
        height: '100vh',
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        backgroundColor: '#0f172a',
        color: '#f8fafc',
        fontSize: '18px',
        fontWeight: 'bold',
      }}>
        Loading Workflow View...
      </div>
    );
  }

  const { graph, knowledge } = data;
  const workflowName = knowledge?.workflow_name || 'Workflow Diagram';
  const generatedAt = knowledge?.generated_at 
    ? new Date(knowledge.generated_at).toLocaleString() 
    : 'Unknown date';

  return (
    <div style={{
      width: '100vw',
      height: '100vh',
      display: 'flex',
      flexDirection: 'column',
      backgroundColor: '#0f172a',
      color: '#f1f5f9',
    }}>
      {/* Top Navigation / Dashboard Bar */}
      <header style={{
        height: '70px',
        backgroundColor: '#1e293b',
        borderBottom: '1px solid #334155',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        padding: '0 24px',
        position: 'relative',
        flexShrink: 0,
      }}>
        {/* Left Side Title & Meta */}
        <div>
          <h1 style={{ margin: 0, fontSize: '18px', fontWeight: 'bold', color: '#f8fafc' }}>
            {workflowName}
          </h1>
          <span style={{ fontSize: '11px', color: '#64748b' }}>
            Generated at: {generatedAt}
          </span>
        </div>

        {/* Center Search Bar */}
        <SearchBar searchQuery={searchQuery} setSearchQuery={setSearchQuery} />

        {/* Right Side Info */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <span style={{
            fontSize: '12px',
            backgroundColor: '#0f172a',
            padding: '6px 12px',
            borderRadius: '6px',
            border: '1px solid #334155',
            color: '#94a3b8'
          }}>
            Steps: <strong style={{ color: '#3b82f6' }}>{graph?.nodes?.length || 0}</strong>
          </span>
        </div>
      </header>

      {/* Main Content Workspace */}
      <div style={{
        flex: 1,
        display: 'flex',
        position: 'relative',
        overflow: 'hidden',
      }}>
        {/* Left side Graph Area */}
        <div style={{ flex: 1, height: '100%' }}>
          <WorkflowGraph
            graph={graph}
            knowledge={knowledge}
            searchQuery={searchQuery}
            selectedNode={selectedNode}
            onNodeClick={(node) => setSelectedNode(node)}
          />
        </div>

        {/* Right side Detail Drawer Panel */}
        <NodePanel
          selectedNode={selectedNode}
          knowledge={knowledge}
          onClose={() => setSelectedNode(null)}
        />
      </div>
    </div>
  );
}
