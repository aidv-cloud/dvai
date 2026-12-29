import sys
import json
import hashlib
from pathlib import Path
from graphify.build import build_from_json
from graphify.cluster import cluster, score_all
from graphify.analyze import god_nodes, surprising_connections, suggest_questions
from graphify.report import generate
from graphify.export import to_json, to_html
from graphify.diagnostics import diagnose_extraction, format_diagnostic_report
from graphify.detect import save_manifest
from graphify.extract import extract
from datetime import datetime, timezone

out_dir = Path("graphify-out")
extract_path = out_dir / ".graphify_extract.json"
detect_path = out_dir / ".graphify_detect.json"
manifest_path = out_dir / "manifest.json"
root_path = out_dir / ".graphify_root"

INPUT_PATH = root_path.read_text(encoding="utf-8-sig").strip() if root_path.exists() else str(Path(".").absolute())
root_abs = Path(INPUT_PATH).absolute()

extraction = json.loads(extract_path.read_text(encoding="utf-8")) if extract_path.exists() else {"nodes": [], "edges": []}
detection = json.loads(detect_path.read_text(encoding="utf-8")) if detect_path.exists() else {"total_files": 26, "files": {}}
manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}

# Kiểm tra các file data/*.md thay đổi dựa trên mtime so với manifest.json
changed_data_files = []
data_dir = Path("data")
if data_dir.exists():
    for md_path in data_dir.glob("*.md"):
        rel_path = md_path.as_posix()
        abs_path_str = str(md_path.absolute())
        current_mtime = md_path.stat().st_mtime
        stored_entry = manifest.get(rel_path) or manifest.get(md_path.name) or manifest.get(abs_path_str)
        stored_mtime = stored_entry.get("mtime", 0) if stored_entry else 0
        if current_mtime > stored_mtime or not stored_entry:
            changed_data_files.append(md_path)

if changed_data_files:
    print(f"Phát hiện {len(changed_data_files)} file trong data/*.md thay đổi (cần cập nhật graph): {[f.as_posix() for f in changed_data_files]}")
    
    # Re-extract changed data files
    new_res = extract(changed_data_files, root=root_abs, refresh_astro_cache=True)
    new_nodes = new_res.get("nodes", [])
    new_edges = new_res.get("edges", [])
    
    # Remove old nodes & edges associated with these changed files
    changed_abs_paths = {str(f.absolute()) for f in changed_data_files}
    changed_rel_paths = {f.as_posix() for f in changed_data_files}
    
    filtered_nodes = []
    removed_node_ids = set()
    for node in extraction.get("nodes", []):
        src = node.get("source_file")
        if src and (src in changed_abs_paths or Path(src).as_posix() in changed_rel_paths or any(rp in src for rp in changed_rel_paths)):
            removed_node_ids.add(node.get("id"))
        else:
            filtered_nodes.append(node)
            
    filtered_edges = []
    for edge in extraction.get("edges", []):
        src = edge.get("source")
        tgt = edge.get("target")
        if src in removed_node_ids or tgt in removed_node_ids:
            continue
        filtered_edges.append(edge)
        
    # Add new nodes and edges
    filtered_nodes.extend(new_nodes)
    filtered_edges.extend(new_edges)
    
    extraction["nodes"] = filtered_nodes
    extraction["edges"] = filtered_edges
    
    # Save updated extraction
    extract_path.write_text(json.dumps(extraction, indent=2, ensure_ascii=False), encoding="utf-8")
    
    # Update manifest entries
    now_ts = datetime.now(timezone.utc).timestamp()
    for md_path in changed_data_files:
        rel_path = md_path.as_posix()
        content_bytes = md_path.read_bytes()
        file_hash = hashlib.md5(content_bytes).hexdigest()
        manifest[rel_path] = {
            "mtime": md_path.stat().st_mtime,
            "seen": now_ts,
            "ast_hash": file_hash,
            "semantic_hash": file_hash
        }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Đã cập nhật .graphify_extract.json và manifest.json thành công cho các file data/*.md thay đổi.")
else:
    print("Không có file nào trong data/*.md thay đổi so với manifest hiện tại.")

print("Building graph...")
G = build_from_json(extraction, root=INPUT_PATH, directed=False)
if G.number_of_nodes() == 0:
    print("ERROR: Graph is empty.")
    sys.exit(1)

communities = cluster(G)
cohesion = score_all(G, communities)
tokens = {"input": 0, "output": 0}
gods = god_nodes(G)
surprises = surprising_connections(G, communities)

# Generate default labels
labels = {cid: f"Community {cid}" for cid in communities}
# Customize labels based on nodes
for cid, n_list in communities.items():
    if n_list:
        # pick first node label or most common word
        first_node = G.nodes[n_list[0]].get("label", str(n_list[0]))
        labels[cid] = first_node[:30]

questions = suggest_questions(G, communities, labels)

# Export graph.json
wrote = to_json(G, communities, str(out_dir / "graph.json"), force=True, community_labels=labels)
if not wrote:
    print("WARNING: to_json did not write graph.json")

report = generate(G, communities, cohesion, labels, gods, surprises, detection, tokens, INPUT_PATH, suggested_questions=questions)
(out_dir / "GRAPH_REPORT.md").write_text(report, encoding="utf-8")

analysis = {
    "communities": {str(k): v for k, v in communities.items()},
    "cohesion": {str(k): v for k, v in cohesion.items()},
    "gods": gods,
    "surprises": surprises,
    "questions": questions,
}
(out_dir / ".graphify_analysis.json").write_text(json.dumps(analysis, indent=2, ensure_ascii=False), encoding="utf-8")
(out_dir / ".graphify_labels.json").write_text(json.dumps({str(k): v for k, v in labels.items()}, ensure_ascii=False), encoding="utf-8")

# Run export html
try:
    to_html(G, communities, str(out_dir / "graph.html"), community_labels=labels)
    print("HTML export generated successfully.")
except Exception as e:
    print(f"HTML export note: {e}")

print(f"Graph complete: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges, {len(communities)} communities.")
