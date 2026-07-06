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

  let bg = '#1e293b';
  let border = '#475569';
  let textColor = '#f8fafc';
  let badgeBg = '#334155';

  if (isStart) {
    bg = '#064e3b';
    border = '#059669';
    badgeBg = '#047857';
  } else if (isEnd) {
    bg = '#7f1d1d';
    border = '#dc2626';
    badgeBg = '#b91c1c';
  } else if (hasActor) {
    bg = '#1e1b4b';
    border = '#4f46e5';
    badgeBg = '#4338ca';
  }

  if (isMatched) {
    border = '#3b82f6';
  }

  const opacity = isDimmed ? 0.35 : 1.0;

  return (
    <div
      title={data.summary || ""}
      style={{
        padding: '12px 14px',
        borderRadius: '8px',
        backgroundColor: bg,
        border: `2px solid ${border}`,
        color: textColor,
        width: '180px',
        minHeight: '80px',
        boxSizing: 'border-box',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        alignItems: 'center',
        position: 'relative',
        opacity: opacity,
        boxShadow: isMatched ? '0 0 14px #3b82f6' : '0 4px 6px -1px rgba(0, 0, 0, 0.4)',
        transition: 'opacity 0.2s, border-color 0.2s, box-shadow 0.2s',
      }}
    >
      <Handle type="target" position={Position.Top} style={{ background: '#64748b', width: '8px', height: '8px' }} />

      <div style={{
        position: 'absolute',
        top: '-10px',
        left: '10px',
        backgroundColor: badgeBg,
        color: '#ffffff',
        fontSize: '10px',
        fontWeight: 'bold',
        padding: '1px 5px',
        borderRadius: '4px',
        border: `1px solid ${border}`,
      }}>
        {data.id}
      </div>

      <div style={{
        fontWeight: 'bold',
        fontSize: '12px',
        textAlign: 'center',
        marginTop: '4px',
        lineHeight: '1.4',
        wordBreak: 'break-word',
      }}>
        {data.label}
      </div>

      {data.actor && (
        <div style={{
          fontSize: '9.5px',
          color: '#94a3b8',
          textAlign: 'center',
          marginTop: '4px',
          fontStyle: 'italic',
        }}>
          {data.actor}
        </div>
      )}

      <Handle type="source" position={Position.Bottom} style={{ background: '#64748b', width: '8px', height: '8px' }} />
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
        const notesMatch = stepKnowledge.important_notes?.some(n => n.toLowerCase().includes(query));
        
        isMatched = titleMatch || summaryMatch || descMatch || purposeMatch || activitiesMatch || notesMatch;
      }

      // Check if node is start/end
      const isStart = degrees.inDeg[n.id] === 0;
      const isEnd = degrees.outDeg[n.id] === 0;

      // Extract details from knowledge schema or fall back
      const actor = stepKnowledge?.actor || null;
      const summary = stepKnowledge?.summary || "";

      // Position from Python layout coordinates if present
      // Fallback to layout coords if layout.py has populated them
      // graph.json will contain node position info if passed in by html_generator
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
        },
      };
    });
  }, [graph, knowledge, searchQuery, degrees]);

  // Construct React Flow edges
  const initialEdges = useMemo(() => {
    return graph.edges.map((e, idx) => {
      const isSearchActive = searchQuery.trim().length > 0;
      
      // Determine if edge points from a matched node or to a matched node
      const fromMatched = initialNodes.find(n => n.id === e.from)?.data.isMatched;
      const toMatched = initialNodes.find(n => n.id === e.to)?.data.isMatched;
      const isEdgeDimmed = isSearchActive && !(fromMatched && toMatched);

      return {
        id: `e-${e.from}-${e.to}-${idx}`,
        source: e.from,
        target: e.to,
        label: e.label || undefined,
        type: 'default',
        style: {
          stroke: isEdgeDimmed ? '#334155' : '#64748b',
          strokeWidth: 2,
          opacity: isEdgeDimmed ? 0.3 : 1.0,
        },
        labelStyle: {
          fill: '#cbd5e1',
          fontSize: 10,
          fontWeight: 600,
        },
        labelBgPadding: [4, 2],
        labelBgBorderRadius: 4,
        labelBgStyle: {
          fill: '#1e293b',
          fillOpacity: 0.85,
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
        minZoom={0.1}
        maxZoom={1.5}
      >
        <MiniMap
          nodeColor={(node) => {
            if (node.data?.isStart) return '#059669';
            if (node.data?.isEnd) return '#dc2626';
            if (node.data?.actor) return '#4f46e5';
            return '#475569';
          }}
          maskColor="rgba(15, 23, 42, 0.6)"
          style={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }}
        />
        <Controls
          style={{
            backgroundColor: '#1e293b',
            border: '1px solid #334155',
            borderRadius: '4px',
            color: '#f8fafc',
            fill: '#f8fafc',
          }}
        />
        <Background color="#334155" gap={16} size={1} />
      </ReactFlow>

      {/* Reset view control button */}
      <button
        onClick={() => fitView({ duration: 800, padding: 0.15 })}
        style={{
          position: 'absolute',
          top: '20px',
          left: '20px',
          zIndex: 10,
          backgroundColor: '#1e293b',
          color: '#f8fafc',
          border: '1px solid #334155',
          padding: '8px 12px',
          borderRadius: '6px',
          cursor: 'pointer',
          fontSize: '12px',
          fontWeight: 600,
          boxShadow: '0 4px 6px -1px rgba(0,0,0,0.3)',
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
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
