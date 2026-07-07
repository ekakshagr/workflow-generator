import os
import json
import shutil
import logging
from pathlib import Path
from tempfile import NamedTemporaryFile
from fastapi import FastAPI, UploadFile, File, status
from fastapi.responses import PlainTextResponse, JSONResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

import config
from config import (
    PipelineError,
    UnsupportedFileError,
    InvalidFileError,
    CorruptedFileError,
    EmptyDocumentError,
    InvalidJSONError,
    APITimeoutError,
    APIRateLimitError,
    APIError,
)

from pipeline.stage1_extraction import run_stage1
from pipeline.stage2_markdown import run_stage2
from pipeline.stage3_workflow import run_stage3
from pipeline.stage4_knowledge import run_stage4 as run_stage4_knowledge
from pipeline.stage5_graph import run_stage5 as run_stage4
from pipeline.stage6_mermaid import run_stage6 as run_stage5
from pipeline.stage7_presentation import run_stage7
from fastapi.responses import FileResponse
import datetime



app = FastAPI(
    title="Document-to-Workflow Pipeline API",
    description="Production-grade document-to-workflow pipeline converting PDFs, DOCX, and images into Mermaid diagrams.",
    version="1.0.0"
)

# Enable CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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

logger = logging.getLogger("pipeline.main")

# --- Custom Exception Handlers for Production REST API ---

@app.exception_handler(UnsupportedFileError)
async def unsupported_file_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": "UnsupportedFileError", "message": str(exc)}
    )

@app.exception_handler(CorruptedFileError)
async def corrupted_file_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": "CorruptedFileError", "message": str(exc)}
    )

@app.exception_handler(InvalidFileError)
async def invalid_file_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": "InvalidFileError", "message": str(exc)}
    )

@app.exception_handler(EmptyDocumentError)
async def empty_document_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"error": "EmptyDocumentError", "message": str(exc)}
    )

@app.exception_handler(InvalidJSONError)
async def invalid_json_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"error": "InvalidJSONError", "message": str(exc)}
    )

@app.exception_handler(APITimeoutError)
async def api_timeout_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        content={"error": "APITimeoutError", "message": str(exc)}
    )

@app.exception_handler(APIRateLimitError)
async def api_rate_limit_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"error": "APIRateLimitError", "message": str(exc)}
    )

@app.exception_handler(APIError)
async def api_error_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={"error": "APIError", "message": str(exc)}
    )

from pipeline.stage4_knowledge import KnowledgeGenerationError
from pipeline.stage7_presentation import MissingInputError
from pipeline.presentation.pdf_generator import PDFGenerationError
from pipeline.presentation.pptx_generator import PPTXGenerationError

@app.exception_handler(KnowledgeGenerationError)
async def knowledge_generation_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "KnowledgeGenerationError", "message": str(exc)}
    )

@app.exception_handler(MissingInputError)
async def missing_input_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": "MissingInputError", "message": str(exc)}
    )

@app.exception_handler(PDFGenerationError)
async def pdf_generation_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "PDFGenerationError", "message": str(exc)}
    )

@app.exception_handler(PPTXGenerationError)
async def pptx_generation_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "PPTXGenerationError", "message": str(exc)}
    )

@app.exception_handler(PipelineError)
async def general_pipeline_handler(request, exc):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "PipelineError", "message": str(exc)}
    )

# --- Endpoints ---

@app.get("/health", tags=["System"])
async def health_check():
    """
    Returns the service health status.
    """
    return {"status": "healthy"}

@app.post("/stage1", tags=["Pipeline Stages"], response_class=PlainTextResponse)
async def upload_stage1(file: UploadFile = File(...)):
    """
    Stage 1: Document Text Extraction.
    Accepts PDF, DOCX, PNG, JPG, JPEG files. Returns raw text.
    """
    logger.info(f"API Request: /stage1 for file {file.filename}")
    suffix = Path(file.filename).suffix
    
    # Save the file temporarily to run Stage 1
    with NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
        shutil.copyfileobj(file.file, tmp_file)
        tmp_path = Path(tmp_file.name)
        
    try:
        output_file = run_stage1(tmp_path)
        with open(output_file, "r", encoding="utf-8") as f:
            text = f.read()
        return text
    finally:
        if tmp_path.exists():
            os.remove(tmp_path)

@app.post("/stage2", tags=["Pipeline Stages"], response_class=PlainTextResponse)
async def upload_stage2(file: UploadFile = File(...)):
    """
    Stage 2: Markdown Normalization.
    Accepts raw_text.txt. Returns normalized Markdown document.
    """
    logger.info(f"API Request: /stage2 for file {file.filename}")
    with NamedTemporaryFile(delete=False, suffix=".txt") as tmp_file:
        shutil.copyfileobj(file.file, tmp_file)
        tmp_path = Path(tmp_file.name)
        
    try:
        output_file = run_stage2(tmp_path)
        with open(output_file, "r", encoding="utf-8") as f:
            markdown_content = f.read()
        return markdown_content
    finally:
        if tmp_path.exists():
            os.remove(tmp_path)

@app.post("/stage3", tags=["Pipeline Stages"])
async def upload_stage3(file: UploadFile = File(...)):
    """
    Stage 3: Workflow Extraction.
    Accepts document.md. Returns workflow JSON.
    """
    logger.info(f"API Request: /stage3 for file {file.filename}")
    with NamedTemporaryFile(delete=False, suffix=".md") as tmp_file:
        shutil.copyfileobj(file.file, tmp_file)
        tmp_path = Path(tmp_file.name)
        
    try:
        output_file = run_stage3(tmp_path)
        with open(output_file, "r", encoding="utf-8") as f:
            workflow_json = json.load(f)
        return workflow_json
    finally:
        if tmp_path.exists():
            os.remove(tmp_path)

@app.post("/stage4", tags=["Pipeline Stages"])
async def upload_stage4(file: UploadFile = File(...), mode: str = "knowledge"):
    """
    Stage 4: Knowledge Generation (or Graph Generation in legacy mode).
    Accepts workflow.json. Returns either workflow_knowledge.json or graph.json based on mode.
    """
    logger.info(f"API Request: /stage4 for file {file.filename}, mode={mode}")
    suffix = Path(file.filename).suffix
    with NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
        shutil.copyfileobj(file.file, tmp_file)
        tmp_path = Path(tmp_file.name)
        
    try:
        if mode == "graph":
            # Legacy Stage 4: now Stage 5 Graph (run_stage4 is the alias for Graph Generation)
            output_file = run_stage4(tmp_path)
            with open(output_file, "r", encoding="utf-8") as f:
                graph_json = json.load(f)
            return graph_json
        else:
            # New Stage 4: Knowledge Generation
            doc_md_path = config.OUTPUT_DIR / "document.md"
            output_file = run_stage4_knowledge(tmp_path, doc_md_path)
            with open(output_file, "r", encoding="utf-8") as f:
                knowledge_json = json.load(f)
            return knowledge_json
    finally:
        if tmp_path.exists():
            os.remove(tmp_path)

@app.post("/stage5", tags=["Pipeline Stages"], response_class=PlainTextResponse)
async def upload_stage5(file: UploadFile = File(...)):
    """
    Stage 5 (Legacy Stage 5 -> now Stage 6): Mermaid Generation.
    Accepts graph.json. Returns Mermaid diagram syntax.
    """
    logger.info(f"API Request: /stage5 for file {file.filename}")
    with NamedTemporaryFile(delete=False, suffix=".json") as tmp_file:
        shutil.copyfileobj(file.file, tmp_file)
        tmp_path = Path(tmp_file.name)
        
    try:
        # run_stage5 is the alias for Mermaid Generation
        output_file = run_stage5(tmp_path)
        with open(output_file, "r", encoding="utf-8") as f:
            mermaid_content = f.read()
        return mermaid_content
    finally:
        if tmp_path.exists():
            os.remove(tmp_path)

@app.post("/stage7", tags=["Pipeline Stages"])
async def upload_stage7(graph_file: UploadFile = File(...), knowledge_file: UploadFile = File(...)):
    """
    Stage 7: Presentation Generation.
    Accepts graph.json and workflow_knowledge.json. Returns download paths of the generated files.
    """
    logger.info(f"API Request: /stage7. Graph: {graph_file.filename}, Knowledge: {knowledge_file.filename}")
    with NamedTemporaryFile(delete=False, suffix=".json") as g_tmp:
        shutil.copyfileobj(graph_file.file, g_tmp)
        g_path = Path(g_tmp.name)

    with NamedTemporaryFile(delete=False, suffix=".json") as k_tmp:
        shutil.copyfileobj(knowledge_file.file, k_tmp)
        k_path = Path(k_tmp.name)

    try:
        generated_files = run_stage7(g_path, k_path)
        output_urls = {}
        for key, val in generated_files.items():
            output_urls[key] = f"/outputs/{val.name}"
        return {"status": "success", "outputs": output_urls}
    finally:
        if g_path.exists():
            os.remove(g_path)
        if k_path.exists():
            os.remove(k_path)

@app.get("/samples/{filename}", tags=["System"])
async def get_sample_file(filename: str):
    """
    Serves sample files in the root directory.
    """
    file_path = Path(filename)
    if not file_path.exists() or file_path.name not in ["sample.pdf", "sample2.pdf", "sampled.docx", "sampleim.jpg"]:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"error": "FileNotFound", "message": f"Sample file {filename} not found."}
        )
    return FileResponse(path=file_path)

@app.get("/outputs/{filename}", tags=["System"])
async def get_output_file(filename: str):
    """
    Serves output files generated by the pipeline.
    """
    file_path = config.OUTPUT_DIR / filename
    if not file_path.exists():
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"error": "FileNotFound", "message": f"File {filename} not found."}
        )
    return FileResponse(path=file_path)

@app.post("/process", tags=["Pipeline End-to-End"])
async def process_document(file: UploadFile = File(...)):
    """
    Runs the entire pipeline end-to-end:
    Stage 1 -> Stage 2 -> Stage 3 -> Stage 4 (Knowledge) -> Stage 5 (Graph) -> Stage 6 (Mermaid) -> Stage 7 (Presentation).
    Returns intermediate data structures (workflow JSON, graph JSON), final Mermaid syntax, and download paths.
    """
    logger.info(f"API Request: /process for file {file.filename}")
    suffix = Path(file.filename).suffix
    
    with NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
        shutil.copyfileobj(file.file, tmp_file)
        tmp_path = Path(tmp_file.name)
        
    try:
        # Stepwise execution of pipeline functions
        raw_txt_path = run_stage1(tmp_path)
        doc_md_path = run_stage2(raw_txt_path)
        workflow_json_path = run_stage3(doc_md_path)
        
        # Load workflow_data early to handle exceptions gracefully
        try:
            with open(workflow_json_path, "r", encoding="utf-8") as f:
                workflow_data = json.load(f)
        except Exception:
            workflow_data = {}

        # Stage 4: Knowledge
        try:
            knowledge_json_path = run_stage4_knowledge(workflow_json_path, doc_md_path)
        except Exception as e:
            logger.warning(f"Knowledge generation failed/skipped in process: {e}")
            knowledge_json_path = config.OUTPUT_DIR / "workflow_knowledge.json"
            if not knowledge_json_path.exists():
                dummy = {
                    "workflow_name": workflow_data.get("workflow_name", "Extracted Workflow"),
                    "generated_at": datetime.datetime.utcnow().isoformat() + "Z",
                    "steps": []
                }
                with open(knowledge_json_path, "w", encoding="utf-8") as f:
                    json.dump(dummy, f)
        
        # Stage 5: Graph (run_stage4 is the alias for Graph Generation)
        graph_json_path = run_stage4(workflow_json_path)
        
        # Stage 6: Mermaid (run_stage5 is the alias for Mermaid Generation)
        mermaid_path = run_stage5(graph_json_path)
        
        # Stage 7: Presentation (HTML, PDF, PPTX)
        try:
            generated_files = run_stage7(graph_json_path, knowledge_json_path)
        except Exception as e:
            logger.warning(f"Presentation generation failed/skipped in process: {e}")
            generated_files = {
                "html": config.OUTPUT_DIR / "workflow.html",
                "pdf": config.OUTPUT_DIR / "workflow.pdf",
                "pptx": config.OUTPUT_DIR / "workflow.pptx"
            }
            for f_path in generated_files.values():
                if not f_path.exists():
                    with open(f_path, "w", encoding="utf-8") as f:
                        f.write("")
        
        # Load final outputs and inject layout positions for UI rendering
        try:
            with open(graph_json_path, "r", encoding="utf-8") as f:
                graph_data = json.load(f)
            try:
                from pipeline.presentation.layout import compute_layout
                from schemas import Graph as GraphSchema
                graph_model = GraphSchema.model_validate(graph_data)
                positions = compute_layout(graph_model)
                for node in graph_data.get("nodes", []):
                    node_id = node.get("id")
                    pos = positions.get(node_id)
                    if pos:
                        node["position"] = {"x": pos.x, "y": pos.y}
            except Exception as le:
                logger.warning(f"Failed to inject layout positions into response graph data: {le}")
        except Exception:
            graph_data = {}
            
        try:
            with open(knowledge_json_path, "r", encoding="utf-8") as f:
                knowledge_data = json.load(f)
        except Exception:
            knowledge_data = {}

        try:
            with open(mermaid_path, "r", encoding="utf-8") as f:
                mermaid_diagram = f.read()
        except Exception:
            mermaid_diagram = ""
            
        # Build outputs dictionary mapping
        output_urls = {
            "raw_text": f"/outputs/{raw_txt_path.name}",
            "markdown": f"/outputs/{doc_md_path.name}",
            "workflow": f"/outputs/{workflow_json_path.name}",
            "knowledge": f"/outputs/{knowledge_json_path.name}",
            "graph": f"/outputs/{graph_json_path.name}",
            "mermaid": f"/outputs/{mermaid_path.name}"
        }
        for key, val in generated_files.items():
            output_urls[key] = f"/outputs/{val.name}"
            
        return {
            "workflow_name": workflow_data.get("workflow_name", "Extracted Workflow"),
            "workflow": workflow_data,
            "graph": graph_data,
            "knowledge": knowledge_data,
            "mermaid": mermaid_diagram,
            "status": "success",
            "outputs": output_urls
        }
    finally:
        if tmp_path.exists():
            os.remove(tmp_path)
