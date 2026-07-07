import React, { useMemo, useEffect } from 'react';
import {
  ReactFlow,
  MiniMap,
  Controls,
  Background,
  useNodesState,
  useEdgesState,
  Handle,
  Position,
  useReactFlow,
  ReactFlowProvider,
} from '@xyflow/react';

// Custom Node component
function WorkflowNode({ data }) {
  const isStart = data.isStart;
  const isEnd = data.isEnd;
  const hasActor = !!data.actor;
  const isMatched = data.isMatched;
  const isDimmed = data.isDimmed;
  const isSelected = data.isSelected;

  let bg = 'linear-gradient(135deg, #0b1329, #1e293b)';
  let border = '#334155';
  let textColor = '#f8fafc';
  let badgeBg = 'linear-gradient(135deg, #1e293b, #2d3748)';
  let badgeBorder = '#475569';
  let shadow = '0 10px 15px -3px rgba(0, 0, 0, 0.4), 0 4px 6px -4px rgba(0, 0, 0, 0.4)';

  if (isStart) {
    bg = 'linear-gradient(135deg, #022c22, #065f46)';
    border = '#10b981';
    badgeBg = 'linear-gradient(135deg, #065f46, #047857)';
    badgeBorder = '#10b981';
  } else if (isEnd) {
    bg = 'linear-gradient(135deg, #450a0a, #991b1b)';
    border = '#ef4444';
    badgeBg = 'linear-gradient(135deg, #991b1b, #b91c1c)';
    badgeBorder = '#ef4444';
  } else if (hasActor) {
    bg = 'linear-gradient(135deg, #1e1b4b, #3730a3)';
    border = '#6366f1';
    badgeBg = 'linear-gradient(135deg, #3730a3, #4338ca)';
    badgeBorder = '#6366f1';
  }

  if (isMatched) {
    border = '#3b82f6';
    shadow = '0 0 16px rgba(59, 130, 246, 0.7)';
  }

  if (isSelected) {
    border = '#f59e0b';
    shadow = '0 0 20px rgba(245, 158, 11, 0.9)';
  }

  const opacity = isDimmed ? 0.35 : 1.0;

  return (
    <div
      title={data.summary || ""}
      style={{
        padding: '16px 14px 12px 14px',
        borderRadius: '12px',
        background: bg,
        border: `2px solid ${border}`,
        color: textColor,
        width: '190px',
        minHeight: '86px',
        boxSizing: 'border-box',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        position: 'relative',
        opacity: opacity,
        boxShadow: shadow,
        transition: 'opacity 0.2s, border-color 0.2s, box-shadow 0.2s, transform 0.2s',
        cursor: 'pointer',
        transform: isSelected ? 'scale(1.02)' : 'scale(1)',
      }}
    >
      <Handle
        type="target"
        position={Position.Top}
        style={{ background: border, width: '8px', height: '8px', border: '1px solid #0b0f19' }}
      />

      <div style={{
        position: 'absolute',
        top: '-10px',
        left: '12px',
        background: badgeBg,
        color: '#ffffff',
        fontSize: '9px',
        fontWeight: '800',
        padding: '1px 6px',
        borderRadius: '4px',
        border: `1px solid ${badgeBorder}`,
        boxShadow: '0 2px 4px rgba(0,0,0,0.2)',
        fontFamily: "'Outfit', sans-serif"
      }}>
        {data.id}
      </div>

      <div style={{
        fontWeight: '700',
        fontSize: '12px',
        textAlign: 'center',
        marginTop: '2px',
        lineHeight: '1.4',
        wordBreak: 'break-word',
        fontFamily: "'Plus Jakarta Sans', sans-serif"
      }}>
        {data.label}
      </div>

      {data.actor && (
        <div style={{
          fontSize: '9px',
          fontWeight: '600',
          color: '#94a3b8',
          backgroundColor: 'rgba(15, 23, 42, 0.4)',
          padding: '2px 8px',
          borderRadius: '4px',
          textAlign: 'center',
          marginTop: '6px',
          fontStyle: 'italic',
          border: '1px solid rgba(255,255,255,0.05)',
        }}>
          👤 {data.actor}
        </div>
      )}

      <Handle
        type="source"
        position={Position.Bottom}
        style={{ background: border, width: '8px', height: '8px', border: '1px solid #0b0f19' }}
      />
    </div>
  );
}

const nodeTypes = {
  workflowNode: WorkflowNode,
};

function GraphInner({ graph, knowledge, searchQuery, onNodeClick, selectedNode }) {
  const { fitView } = useReactFlow();
  
  // Calculate in-degree / out-degree to find start and end nodes
  const degrees = useMemo(() => {
    const inDeg = {};
    const outDeg = {};
    graph.nodes.forEach(n => {
      inDeg[n.id] = 0;
      outDeg[n.id] = 0;
    });
    graph.edges.forEach(e => {
      if (inDeg[e.to] !== undefined) inDeg[e.to]++;
      if (outDeg[e.from] !== undefined) outDeg[e.from]++;
    });
    return { inDeg, outDeg };
  }, [graph]);

  // Construct React Flow nodes
  const initialNodes = useMemo(() => {
    const isSearchActive = searchQuery.trim().length > 0;
    const query = searchQuery.toLowerCase().trim();

    return graph.nodes.map(n => {
      // Find matching step knowledge for search
      const stepKnowledge = knowledge.steps?.find(s => s.step_id === n.id);
      
      let isMatched = false;
      if (isSearchActive && stepKnowledge) {
        const titleMatch = stepKnowledge.title?.toLowerCase().includes(query);
        const summaryMatch = stepKnowledge.summary?.toLowerCase().includes(query);
        const descMatch = stepKnowledge.description?.toLowerCase().includes(query);
        const purposeMatch = stepKnowledge.purpose?.toLowerCase().includes(query);
        const activitiesMatch = stepKnowledge.activities?.some(a => a.toLowerCase().includes(query));
        const notesMatch = stepKnowledge.important_notes?.some(nt => nt.toLowerCase().includes(query));
        
        isMatched = titleMatch || summaryMatch || descMatch || purposeMatch || activitiesMatch || notesMatch;
      }

      // Check if node is start/end
      const isStart = degrees.inDeg[n.id] === 0;
      const isEnd = degrees.outDeg[n.id] === 0;

      // Extract details from knowledge schema or fall back
      const actor = stepKnowledge?.actor || null;
      const summary = stepKnowledge?.summary || "";

      // Position from Python layout coordinates if present
      const x = n.position?.x ?? 0;
      const y = n.position?.y ?? 0;

      return {
        id: n.id,
        type: 'workflowNode',
        position: { x, y },
        data: {
          id: n.id,
          label: n.label,
          actor: actor,
          summary: summary,
          isStart,
          isEnd,
          isMatched,
          isDimmed: isSearchActive && !isMatched,
          isSelected: selectedNode?.id === n.id,
        },
      };
    });
  }, [graph, knowledge, searchQuery, degrees, selectedNode]);

  // Construct React Flow edges
  const initialEdges = useMemo(() => {
    return graph.edges.map((e, idx) => {
      const isSearchActive = searchQuery.trim().length > 0;
      
      // Determine if edge points from a matched node or to a matched node
      const fromMatched = initialNodes.find(n => n.id === e.from)?.data.isMatched;
      const toMatched = initialNodes.find(n => n.id === e.to)?.data.isMatched;
      const isEdgeDimmed = isSearchActive && !(fromMatched && toMatched);

      const isActiveEdge = !isSearchActive || (fromMatched && toMatched);

      return {
        id: `e-${e.from}-${e.to}-${idx}`,
        source: e.from,
        target: e.to,
        label: e.label || undefined,
        type: 'default',
        style: {
          stroke: isEdgeDimmed ? '#1e293b' : (isActiveEdge ? '#3b82f6' : '#64748b'),
          strokeWidth: isActiveEdge ? 2.5 : 1.5,
          opacity: isEdgeDimmed ? 0.25 : 1.0,
        },
        labelStyle: {
          fill: isActiveEdge ? '#60a5fa' : '#94a3b8',
          fontSize: 10,
          fontWeight: 700,
          fontFamily: "'Plus Jakarta Sans', sans-serif"
        },
        labelBgPadding: [6, 4],
        labelBgBorderRadius: 6,
        labelBgStyle: {
          fill: '#0b0f19',
          fillOpacity: 0.95,
        },
      };
    });
  }, [graph.edges, initialNodes, searchQuery]);

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  // Update nodes and edges when search query or node state changes
  useEffect(() => {
    setNodes(initialNodes);
    setEdges(initialEdges);
  }, [initialNodes, initialEdges, setNodes, setEdges]);

  // Fit view on mount
  useEffect(() => {
    setTimeout(() => fitView({ padding: 0.15 }), 50);
  }, [fitView]);

  return (
    <div style={{ width: '100%', height: '100%', position: 'relative' }}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        nodeTypes={nodeTypes}
        onNodeClick={(_, node) => onNodeClick(node)}
        fitView
        minZoom={0.05}
        maxZoom={1.5}
      >
        <MiniMap
          nodeColor={(node) => {
            if (node.data?.isStart) return '#10b981';
            if (node.data?.isEnd) return '#ef4444';
            if (node.data?.actor) return '#6366f1';
            return '#475569';
          }}
          maskColor="rgba(11, 15, 25, 0.75)"
          style={{
            backgroundColor: '#0f172a',
            border: '1px solid #1e293b',
            borderRadius: '12px',
            boxShadow: '0 8px 16px rgba(0,0,0,0.3)',
          }}
        />
        <Controls
          style={{
            backgroundColor: '#0f172a',
            border: '1px solid #1e293b',
            borderRadius: '8px',
            color: '#f8fafc',
            fill: '#f8fafc',
            boxShadow: '0 8px 16px rgba(0,0,0,0.3)',
            display: 'flex',
            flexDirection: 'column',
            gap: '4px',
            padding: '4px',
          }}
        />
        <Background color="#1e293b" gap={18} size={1} />
      </ReactFlow>

      {/* Reset view control button */}
      <button
        onClick={() => fitView({ duration: 800, padding: 0.15 })}
        style={{
          position: 'absolute',
          top: '20px',
          left: '20px',
          zIndex: 10,
          backgroundColor: '#0f172a',
          color: '#f8fafc',
          border: '1px solid #1e293b',
          padding: '10px 16px',
          borderRadius: '20px',
          cursor: 'pointer',
          fontSize: '12px',
          fontWeight: 700,
          boxShadow: '0 8px 16px rgba(0,0,0,0.3)',
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          transition: 'all 0.2s',
          fontFamily: "'Outfit', sans-serif",
        }}
        onMouseEnter={(e) => {
          e.currentTarget.style.backgroundColor = '#1e293b';
          e.currentTarget.style.transform = 'translateY(-1px)';
        }}
        onMouseLeave={(e) => {
          e.currentTarget.style.backgroundColor = '#0f172a';
          e.currentTarget.style.transform = 'translateY(0)';
        }}
      >
        <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 9V4.5M9 9H4.5M9 9L3 3m12 6V4.5M15 9h4.5M15 9l6-6M9 15v4.5M9 15H4.5M9 15l-6 6m12-6v4.5M15 15h4.5M15 15l6 6" />
        </svg>
        Fit View
      </button>
    </div>
  );
}

export default function WorkflowGraph(props) {
  return (
    <ReactFlowProvider>
      <GraphInner {...props} />
    </ReactFlowProvider>
  );
}
