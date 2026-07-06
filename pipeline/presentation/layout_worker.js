const dagre = require('dagre');

let inputData = '';
process.stdin.on('data', chunk => {
    inputData += chunk;
});

process.stdin.on('end', () => {
    try {
        const graphData = JSON.parse(inputData);
        const g = new dagre.graphlib.Graph();
        g.setGraph({ rankdir: 'TB', nodesep: 70, ranksep: 100 });
        g.setDefaultEdgeLabel(() => ({}));

        // Add nodes
        graphData.nodes.forEach(node => {
            g.setNode(node.id, { label: node.label, width: 180, height: 80 });
        });

        // Add edges
        graphData.edges.forEach(edge => {
            g.setEdge(edge.from, edge.to);
        });

        dagre.layout(g);

        const positions = {};
        g.nodes().forEach(v => {
            const node = g.node(v);
            positions[v] = {
                id: v,
                x: node.x,
                y: node.y,
                width: node.width || 180,
                height: node.height || 80
            };
        });

        console.log(JSON.stringify(positions));
    } catch (e) {
        console.error("Dagre worker error:", e);
        process.exit(1);
    }
});
