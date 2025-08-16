
import os
import re
import shutil
from collections import defaultdict
from fastapi import FastAPI, File, UploadFile, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from PyPDF2 import PdfMerger

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/merged", StaticFiles(directory="merged"), name="merged")

# Templates
templates = Jinja2Templates(directory="templates")

# Directories
UPLOADS_DIR = "uploads"
MERGED_DIR = "merged"
os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(MERGED_DIR, exist_ok=True)

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/get_keywords/")
async def get_keywords(files: list[UploadFile] = File(...)):
    keywords = set()
    for file in files:
        # Extract keyword from filename (e.g., '12345_MAYO.pdf' -> 'MAYO')
        match = re.search(r'_([A-Z0-9-]+)\.pdf', file.filename, re.IGNORECASE)
        if match:
            keywords.add(match.group(1).upper())
    return JSONResponse(content={"keywords": sorted(list(keywords))})

@app.post("/upload/")
async def upload_files(files: list[UploadFile] = File(...), order: str = Form(...)):
    # Clear previous uploads and merged files
    for d in [UPLOADS_DIR, MERGED_DIR]:
        for filename in os.listdir(d):
            os.remove(os.path.join(d, filename))

    # Save uploaded files
    file_paths = []
    for file in files:
        file_path = os.path.join(UPLOADS_DIR, file.filename)
        file_paths.append(file_path)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

    # Group files by ID
    grouped_files = defaultdict(list)
    for file_path in file_paths:
        filename = os.path.basename(file_path)
        match = re.match(r'^(\d+)_', filename)
        if match:
            doc_id = match.group(1)
            grouped_files[doc_id].append(file_path)

    # Sort and merge files
    merge_order = [o.strip().upper() for o in order.split(',')]
    
    def sort_key(filename):
        filename = os.path.basename(filename).upper()
        for i, keyword in enumerate(merge_order):
            if keyword in filename:
                return i
        return len(merge_order)

    merged_filenames = []
    for doc_id, file_list in grouped_files.items():
        sorted_list = sorted(file_list, key=sort_key)
        
        merger = PdfMerger()
        for pdf in sorted_list:
            merger.append(pdf)
        
        output_filename = f"{doc_id}.pdf"
        output_path = os.path.join(MERGED_DIR, output_filename)
        merger.write(output_path)
        merger.close()
        merged_filenames.append(output_filename)

    return JSONResponse(content={"merged_files": merged_filenames})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=52791)
