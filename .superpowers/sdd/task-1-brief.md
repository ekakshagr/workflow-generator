### Task 1: Backend CORS, Static Serving, and API Enrichment

**Files:**
- Modify: `main.py`
- Modify: `tests/test_api.py`

**Interfaces:**
- Consumes: `pipeline/stage7_presentation.py` and output directories.
- Produces: `GET /` route serving `frontend/dist/index.html` (or fallback HTML).
- Produces: Enhanced `POST /process` returning `"knowledge"` key.

- [ ] **Step 1: Write the failing test in `tests/test_api.py`**
  Modify [tests/test_api.py](file:///C:/Users/hello/Desktop/DELL/tests/test_api.py) to check:
  - `GET /` returns 200 and custom setup page when no built index.html exists.
  - `POST /process` response includes the `knowledge` field in the JSON output.
  
  Add the following tests to `tests/test_api.py`:
  ```python
  def test_root_route_fallback():
      response = client.get("/")
      assert response.status_code == 200
      assert "Frontend Not Built" in response.text

  @patch("main.run_stage7")
  @patch("main.run_stage5")
  @patch("main.run_stage4")
  @patch("main.run_stage4_knowledge")
  @patch("main.run_stage3")
  @patch("main.run_stage2")
  @patch("main.run_stage1")
  def test_process_includes_knowledge(
      mock_run_stage1, mock_run_stage2, mock_run_stage3,
      mock_run_stage4_k, mock_run_stage4_g, mock_run_stage5, mock_run_stage7,
      tmp_path
  ):
      f1 = tmp_path / "raw_text.txt"
      f2 = tmp_path / "document.md"
      f3 = tmp_path / "workflow.json"
      f4 = tmp_path / "workflow_knowledge.json"
      f5 = tmp_path / "graph.json"
      f6 = tmp_path / "workflow.mmd"

      workflow_data = {"workflow_name": "Test Workflow", "steps": []}
      knowledge_data = {"workflow_name": "Test Workflow", "steps": [{"step_id": "S1", "title": "Start"}]}
      graph_data = {"nodes": [{"id": "S1", "label": "Start"}], "edges": []}

      with open(f3, "w") as f: json.dump(workflow_data, f)
      with open(f4, "w") as f: json.dump(knowledge_data, f)
      with open(f5, "w") as f: json.dump(graph_data, f)
      with open(f6, "w") as f: f.write("flowchart TD")

      mock_run_stage1.return_value = f1
      mock_run_stage2.return_value = f2
      mock_run_stage3.return_value = f3
      mock_run_stage4_k.return_value = f4
      mock_run_stage4_g.return_value = f5
      mock_run_stage5.return_value = f6
      mock_run_stage7.return_value = {"html": tmp_path / "w.html", "pdf": tmp_path / "w.pdf", "pptx": tmp_path / "w.pptx"}

      files = {"file": ("test.pdf", b"pdf data", "application/pdf")}
      response = client.post("/process", files=files)
      assert response.status_code == 200
      res = response.json()
      assert "knowledge" in res
      assert res["knowledge"]["steps"][0]["title"] == "Start"
  ```

- [ ] **Step 2: Run test to verify it fails**
  Run: `pytest tests/test_api.py -v`
  Expected: FAIL (routes `/` not found, `/process` doesn't return `knowledge`).

- [ ] **Step 3: Implement CORS, root route, and enrichment in `main.py`**
  Modify [main.py](file:///C:/Users/hello/Desktop/DELL/main.py):
  1. Add imports:
     ```python
     from fastapi.middleware.cors import CORSMiddleware
     from fastapi.responses import HTMLResponse, FileResponse
     ```
  2. Add middleware after creating `app`:
     ```python
     app.add_middleware(
         CORSMiddleware,
         allow_origins=["*"],
         allow_credentials=True,
         allow_methods=["*"],
         allow_headers=["*"],
     )
     ```
  3. Implement GET route at `/`:
     ```python
     @app.get("/", tags=["System"])
     async def read_root_index():
         dist_path = Path("frontend/dist/index.html")
         if dist_path.exists():
             return FileResponse(dist_path)
         return HTMLResponse(
             content="""
             <html>
                 <head><title>Setup Required</title></head>
                 <body style="background:#0f172a; color:#f1f5f9; font-family:sans-serif; text-align:center; padding-top:20vh;">
                     <h1>Frontend Not Built</h1>
                     <p>Please run <code>npm run build</code> inside the <code>frontend/</code> directory, then refresh this page.</p>
                 </body>
             </html>
             """,
             status_code=200
         )
     ```
  4. Enrich `POST /process` endpoint to load knowledge and return it:
     Find:
     ```python
         # Load final outputs
         try:
             with open(graph_json_path, "r", encoding="utf-8") as f:
                 graph_data = json.load(f)
         except Exception:
             graph_data = {}
     ```
     Add right below it:
     ```python
         try:
             with open(knowledge_json_path, "r", encoding="utf-8") as f:
                 knowledge_data = json.load(f)
         except Exception:
             knowledge_data = {}
     ```
     And return it in the response dictionary:
     ```python
         return {
             "workflow_name": workflow_data.get("workflow_name", "Extracted Workflow"),
             "workflow": workflow_data,
             "graph": graph_data,
             "knowledge": knowledge_data,
             "mermaid": mermaid_diagram,
             "status": "success",
             "outputs": output_urls
         }
     ```

- [ ] **Step 4: Run test to verify it passes**
  Run: `pytest tests/test_api.py -v`
  Expected: PASS
