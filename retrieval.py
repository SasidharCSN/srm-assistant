import faiss
import numpy as np
import logging
import os
import pickle
from groq import Groq
from pdf_processing import process_pdfs
from embedding import get_embeddings, get_single_embedding

logger = logging.getLogger(__name__)

class RetrievalEngine:
    def __init__(self):
        self.index = None
        self.chunk_metadata = [] # Strictly Maps FAISS Indexes: {"text": "...", "images": ["static/.."]}
        self.groq_client = Groq(api_key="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")
        
    def build_index(self):
        logger.info("Commencing Multimodal Architecture Indexing Sequence...")
        
        # Immediate Fix: Persistent Disk Caching for instant boot times
        if os.path.exists("vector_store.faiss") and os.path.exists("chunk_metadata.pkl"):
            logger.info("Ultimate Optimization: Loading pre-computed Vector DB from disk instantly in 0.1s!")
            self.index = faiss.read_index("vector_store.faiss")
            with open("chunk_metadata.pkl", "rb") as f:
                self.chunk_metadata = pickle.load(f)
            logger.info("Loaded successfully from disk. Skipping exhaustive CPU math.")
            return

        self.chunk_metadata = process_pdfs()
        
        if not self.chunk_metadata:
            logger.warning("No context found. FAISS Vector Database empty.")
            return
            
        texts = [chunk["text"] for chunk in self.chunk_metadata]
        logger.info(f"Encoding {len(texts)} interconnected vision-text chunks... this will take a few minutes ONE TIME, then save forever!")
        embeddings = get_embeddings(texts)
        
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(np.array(embeddings).astype("float32"))
        
        logger.info("Vector DB generated perfectly. Saving permanent Cache to physical disk!")
        faiss.write_index(self.index, "vector_store.faiss")
        with open("chunk_metadata.pkl", "wb") as f:
            pickle.dump(self.chunk_metadata, f)
            
        logger.info("FAISS Vector DB injected with high-density image metadata successfully!")

    def query(self, question, top_k=3):
        """Processes query conceptually, fetching optimal text and related physical attachments."""
        if not self.index or self.index.ntotal == 0:
            return {"answer": "No relevant academic material found.", "images": []}
            
        query_embedding = get_single_embedding(question)
        distances, indices = self.index.search(query_embedding, top_k)
        
        retrieved_texts = []
        retrieved_images = []
        
        # Link absolute nearest-neighbor indexes back to their human readable visual components
        for idx in indices[0]:
            if idx != -1 and idx < len(self.chunk_metadata):
                chunk = self.chunk_metadata[idx]
                retrieved_texts.append(chunk["text"])
                
                # Snag every relevant image tied directly to this exact textual context
                for img in chunk["images"]:
                    if img not in retrieved_images:
                        retrieved_images.append(img)
                        
        if not retrieved_texts:
            return {"answer": "No relevant background framework retrieved.", "images": []}
            
        context = " ".join(retrieved_texts)
        
        prompt = (
            "You are an expert academic assistant. Using ONLY the provided context, "
            "provide a highly detailed and comprehensive explanation to answer the user's question. "
            "IMPORTANT: DO NOT use markdown formatting such as **bold** or *italics*. Return plain text only.\n\n"
            f"Context: {context[:3000]}\n\n"
            f"Question: {question}\n\n"
            "Detailed Answer:"
        )
        
        try:
            completion = self.groq_client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": "You are a brilliant academic assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2000,
            )
            answer = completion.choices[0].message.content
        except Exception as e:
            answer = f"Groq API Fault System: {e}"
            
        # Push both the LLM's raw text generation and the actual physical images to the user!
        return {
            "answer": answer,
            "images": retrieved_images
        }

    def query_stream(self, question, top_k=3):
        import json
        if not self.index or self.index.ntotal == 0:
            yield json.dumps({"type": "metadata", "images": [], "sources": []}) + "\n"
            yield json.dumps({"type": "text", "content": "No relevant academic material found."}) + "\n"
            return
            
        query_embedding = get_single_embedding(question)
        distances, indices = self.index.search(query_embedding, top_k)
        
        retrieved_texts = []
        retrieved_images = []
        retrieved_sources = []
        
        for idx in indices[0]:
            if idx != -1 and idx < len(self.chunk_metadata):
                chunk = self.chunk_metadata[idx]
                retrieved_texts.append(chunk["text"])
                for img in chunk["images"]:
                    if img not in retrieved_images:
                        retrieved_images.append(img)
                if "source" in chunk and chunk["source"] not in retrieved_sources:
                    retrieved_sources.append(chunk["source"])
                        
        if not retrieved_texts:
            yield json.dumps({"type": "metadata", "images": [], "sources": []}) + "\n"
            yield json.dumps({"type": "text", "content": "No relevant background framework retrieved."}) + "\n"
            return
            
        context = " ".join(retrieved_texts)
        prompt = (
            "You are an expert academic assistant. Using ONLY the provided context, "
            "provide a highly detailed and comprehensive explanation to answer the user's question. "
            "IMPORTANT: DO NOT use markdown formatting such as **bold** or *italics*. Return plain text only.\n\n"
            f"Context: {context[:3000]}\n\n"
            f"Question: {question}\n\n"
            "Detailed Answer:"
        )
        
        yield json.dumps({"type": "metadata", "images": retrieved_images, "sources": retrieved_sources}) + "\n"
        
        try:
            completion = self.groq_client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": "You are a brilliant academic assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2000,
                stream=True
            )
            for chunk in completion:
                content = chunk.choices[0].delta.content
                if content:
                    yield json.dumps({"type": "text", "content": content}) + "\n"
        except Exception as e:
            yield json.dumps({"type": "text", "content": f"Groq API Fault System: {e}"}) + "\n"

engine_instance = RetrievalEngine()
