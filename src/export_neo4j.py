import csv
from pathlib import Path
from knowledge_graph import build_graph

def export_to_neo4j():
    print("Building Knowledge Graph for export...")
    G = build_graph()
    
    neo4j_dir = Path("../data/neo4j")
    neo4j_dir.mkdir(parents=True, exist_ok=True)
    
    nodes_path = neo4j_dir / "nodes.csv"
    edges_path = neo4j_dir / "edges.csv"
    
    # Export Nodes
    # Headers: id:ID, name, :LABEL
    with open(nodes_path, "w", newline='', encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id:ID", "name", ":LABEL"])
        for node, data in G.nodes(data=True):
            node_type = data.get("type", "Unknown")
            writer.writerow([node, node, node_type])
            
    # Export Edges
    # Headers: :START_ID, :END_ID, :TYPE, percentage:float
    with open(edges_path, "w", newline='', encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([":START_ID", ":END_ID", ":TYPE", "percentage:float"])
        for u, v, data in G.edges(data=True):
            rel_type = data.get("relation", "related_to")
            pct = data.get("percentage", "")
            writer.writerow([u, v, rel_type, pct])
            
    print(f"\nSuccessfully exported to Neo4j CSV formats!")
    print(f"Nodes exported: {G.number_of_nodes()} -> {nodes_path}")
    print(f"Edges exported: {G.number_of_edges()} -> {edges_path}")

if __name__ == "__main__":
    export_to_neo4j()
