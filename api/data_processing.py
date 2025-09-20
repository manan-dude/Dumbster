"""
Data Processing Layer - implements the green box in the diagram.
Handles Cloud Vision API, Document AI, Gemini API, and Text Processing.
"""
import asyncio
from typing import Dict, List, Optional, Any
from pathlib import Path
import json

from google.cloud import documentai
from google.cloud import vision
import google.generativeai as genai
import PyPDF2
import docx

from ..core.config import settings
from ..core.logging_config import get_logger
from ..models.startup import DocumentInput, ProcessedDocument, DocumentType

logger = get_logger(__name__)

class DataProcessingLayer:
    """
    Data Processing Layer implementing the green layer from the architecture diagram.
    Handles all document ingestion and processing using Google AI services.
    """

    def __init__(self):
        """Initialize all Google AI service clients."""
        # Document AI client
        self.doc_ai_client = documentai.DocumentProcessorServiceClient()

        # Cloud Vision client  
        self.vision_client = vision.ImageAnnotatorClient()

        # Configure Gemini
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.gemini_model = genai.GenerativeModel('gemini-2.5-pro')

        logger.info("Data Processing Layer initialized with all Google AI services")

    async def process_documents(self, documents: List[DocumentInput]) -> List[ProcessedDocument]:
        """
        Process multiple documents through the data processing pipeline.

        Args:
            documents: List of document inputs from the top layer

        Returns:
            List of processed documents with extracted data
        """
        processed_docs = []

        # Process documents concurrently
        tasks = [self._process_single_document(doc) for doc in documents]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for doc_input, result in zip(documents, results):
            if isinstance(result, Exception):
                logger.error("Document processing failed", 
                           document=doc_input.file_name, 
                           error=str(result))
                continue
            processed_docs.append(result)

        logger.info("Processed documents", count=len(processed_docs))
        return processed_docs

    async def _process_single_document(self, document: DocumentInput) -> ProcessedDocument:
        """Process a single document through all processing steps."""
        logger.info("Processing document", 
                   file_name=document.file_name, 
                   type=document.document_type)

        # Step 1: Extract raw text based on document type
        raw_text = await self._extract_raw_text(document)

        # Step 2: Process with Document AI for structured extraction
        structured_data = await self._process_with_document_ai(document, raw_text)

        # Step 3: Extract entities with Cloud Vision if needed
        if document.document_type == DocumentType.PITCH_DECK:
            vision_data = await self._process_with_vision_api(document.file_path)
            structured_data.update(vision_data)

        # Step 4: Process with Gemini API for intelligent analysis
        gemini_analysis = await self._process_with_gemini(raw_text, document.document_type)

        return ProcessedDocument(
            document_id=f"{document.document_type}_{document.file_name}",
            document_type=document.document_type,
            extracted_text=raw_text,
            structured_data=structured_data,
            entities_extracted=gemini_analysis,
            confidence_score=0.85,
            processing_metadata={
                "services_used": ["document_ai", "vision_api", "gemini"],
                "processing_steps": 4
            }
        )

    async def _extract_raw_text(self, document: DocumentInput) -> str:
        """Extract raw text from different document types."""
        file_path = Path(document.file_path)

        if document.mime_type == "application/pdf":
            return self._extract_pdf_text(file_path)
        elif document.mime_type.startswith("application/vnd.openxmlformats"):
            return self._extract_docx_text(file_path)
        elif document.mime_type.startswith("text/"):
            return file_path.read_text(encoding='utf-8')
        else:
            logger.warning("Unsupported document type", mime_type=document.mime_type)
            return ""

    def _extract_pdf_text(self, file_path: Path) -> str:
        """Extract text from PDF files."""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
                return text
        except Exception as e:
            logger.error("PDF text extraction failed", error=str(e))
            return ""

    def _extract_docx_text(self, file_path: Path) -> str:
        """Extract text from DOCX files."""
        try:
            doc = docx.Document(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text
        except Exception as e:
            logger.error("DOCX text extraction failed", error=str(e))
            return ""

    async def _process_with_document_ai(self, document: DocumentInput, raw_text: str) -> Dict[str, Any]:
        """Process document with Google Document AI."""
        try:
            processor_name = f"projects/{settings.GOOGLE_CLOUD_PROJECT}/locations/{settings.LOCATION}/processors/{settings.FORM_PROCESSOR_ID}"

            with open(document.file_path, "rb") as file:
                document_content = file.read()

            request = documentai.ProcessRequest(
                name=processor_name,
                raw_document=documentai.RawDocument(
                    content=document_content,
                    mime_type=document.mime_type
                )
            )

            result = self.doc_ai_client.process_document(request=request)

            # Extract structured data
            structured_data = {
                "entities": {},
                "tables": [],
                "form_fields": {}
            }

            # Process entities
            for entity in result.document.entities:
                structured_data["entities"][entity.type_] = entity.mention_text

            # Process form fields
            for page in result.document.pages:
                for field in page.form_fields:
                    if field.field_name and field.field_value:
                        field_name = field.field_name.text_anchor.content
                        field_value = field.field_value.text_anchor.content
                        structured_data["form_fields"][field_name] = field_value

            return structured_data

        except Exception as e:
            logger.error("Document AI processing failed", error=str(e))
            return {"entities": {}, "tables": [], "form_fields": {}}

    async def _process_with_vision_api(self, file_path: str) -> Dict[str, Any]:
        """Process images/PDFs with Cloud Vision API."""
        try:
            with open(file_path, "rb") as file:
                content = file.read()

            image = vision.Image(content=content)
            response = self.vision_client.text_detection(image=image)

            if response.error.message:
                raise Exception(f"Vision API error: {response.error.message}")

            vision_data = {
                "ocr_text": "",
                "text_annotations": []
            }

            if response.text_annotations:
                vision_data["ocr_text"] = response.text_annotations[0].description
                vision_data["text_annotations"] = [
                    annotation.description for annotation in response.text_annotations[1:]
                ]

            return vision_data

        except Exception as e:
            logger.error("Vision API processing failed", error=str(e))
            return {"ocr_text": "", "text_annotations": []}

    async def _process_with_gemini(self, text: str, doc_type: DocumentType) -> Dict[str, Any]:
        """Process text with Gemini API for intelligent analysis."""
        try:
            prompt = self._create_gemini_prompt(text, doc_type)
            response = self.gemini_model.generate_content(prompt)

            try:
                analysis = json.loads(response.text)
                return analysis
            except json.JSONDecodeError:
                logger.warning("Gemini response not valid JSON")
                return self._create_fallback_analysis(text, doc_type)

        except Exception as e:
            logger.error("Gemini processing failed", error=str(e))
            return self._create_fallback_analysis(text, doc_type)

    def _create_gemini_prompt(self, text: str, doc_type: DocumentType) -> str:
        """Create appropriate Gemini prompt based on document type."""
        base_text = text[:8000]  # Limit for token efficiency

        if doc_type == DocumentType.PITCH_DECK:
            return f"""
            Analyze this startup pitch deck and extract key business information in JSON format:

            Text: {base_text}

            Provide analysis with these fields:
            {{
                "company_name": "string",
                "industry": "string",
                "business_model": "string",
                "market_size": "string or number",
                "revenue": "string or number", 
                "team_size": "number",
                "funding_stage": "string",
                "key_metrics": {{}},
                "competitive_advantages": [],
                "market_opportunity": "string"
            }}

            Return only valid JSON.
            """
        elif doc_type == DocumentType.CALL_TRANSCRIPT:
            return f"""
            Analyze this investor call transcript and extract key insights:

            Text: {base_text}

            Extract: company updates, financial performance, market traction, concerns raised, action items.
            Return as JSON.
            """
        elif doc_type == DocumentType.FOUNDER_UPDATE:
            return f"""
            Analyze this founder update and extract progress indicators:

            Text: {base_text}

            Extract: milestones achieved, metrics updates, challenges, team changes, fundraising status.
            Return as JSON.
            """
        else:
            return f"""
            Analyze this business document and extract relevant information:

            Text: {base_text}

            Return structured analysis as JSON.
            """

    def _create_fallback_analysis(self, text: str, doc_type: DocumentType) -> Dict[str, Any]:
        """Create fallback analysis when Gemini fails."""
        return {
            "extraction_method": "fallback",
            "document_type": doc_type.value,
            "text_length": len(text),
            "analysis_available": False
        }
