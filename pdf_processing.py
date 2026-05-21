import os
import pypdfium2 as pdfium
import logging

logger = logging.getLogger(__name__)

def process_pdfs(data_dir="data", output_image_dir="static/images"):
    """
    Scans the data directory, extracts text using PyPDFium2, and physically saves
    any extracted diagrams/images to the static folder for the frontend.
    Returns: List of chunks { "text": "...", "images": ["static/images/..."] }
    """
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
        logger.warning(f"Created '{data_dir}' folder. Please add Academic PDFs.")
        return []

    if not os.path.exists(output_image_dir):
        os.makedirs(output_image_dir)

    all_chunks = []
    chunk_size = 250
    overlap = 50

    for root, dirs, files in os.walk(data_dir):
        for filename in files:
            if filename.lower().endswith(".pdf"):
                filepath = os.path.join(root, filename)
                try:
                    logger.info(f"Extracting Multimodal Data (Text + Images) from {filepath}...")
                    
                    # Open PDF securely with PyPDFium2
                    pdf_document = pdfium.PdfDocument(filepath)
                    
                    for page_num in range(len(pdf_document)):
                        page = pdf_document[page_num]
                        
                        # 1. Rip Text from Page
                        textpage = page.get_textpage()
                        page_text = textpage.get_text_bounded()
                        if not page_text or not page_text.strip():
                            continue
                            
                        # 2. Rasterize the entire Physical Page
                        # Scale 2.083 is approximately 150 DPI (since default is 72)
                        bitmap = page.render(scale=150/72)
                        pix = bitmap.to_pil()
                        
                        image_filename = f"{os.path.splitext(filename)[0]}_page{page_num+1}.png"
                        image_filepath = os.path.join(output_image_dir, image_filename)
                        
                        # Save high-res PNG to disk
                        pix.save(image_filepath)
                        
                        # Append relative path for FastAPI static rendering
                        page_image_paths = [f"static/images/{image_filename}"]
                        
                        # 3. Create precise overlapping text chunks strictly mapped to these images!
                        words = page_text.split()
                        for i in range(0, len(words), chunk_size - overlap):
                            chunk_text = " ".join(words[i:i + chunk_size])
                            if chunk_text.strip():
                                all_chunks.append({
                                    "text": chunk_text,
                                    "images": page_image_paths,
                                    "source": f"{filename}, Page {page_num+1}"
                                })
                except Exception as e:
                    logger.error(f"Failed to process Multimodal PDF Data for {filename}: {e}")

    return all_chunks
