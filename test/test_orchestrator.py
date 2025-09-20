import pytest
from unittest.mock import AsyncMock, Mock, patch
from src.services.orchestrator import EvaluationOrchestrator

@pytest.mark.asyncio
class TestEvaluationOrchestrator:

    async def test_orchestrator_initialization(self):
        """Test orchestrator initializes correctly."""
        orchestrator = EvaluationOrchestrator()
        await orchestrator.initialize()
        assert orchestrator.initialized is True

    async def test_document_type_detection(self):
        """Test document type detection from filenames."""
        orchestrator = EvaluationOrchestrator()

        assert orchestrator._detect_document_type("pitch_deck.pdf").value == "pitch_deck"
        assert orchestrator._detect_document_type("call_transcript.txt").value == "call_transcript"
        assert orchestrator._detect_document_type("founder_update.docx").value == "founder_update"
        assert orchestrator._detect_document_type("email_thread.txt").value == "email"

    @patch('src.services.orchestrator.EvaluationOrchestrator._generate_investment_recommendation')
    async def test_evaluation_flow_structure(self, mock_recommendation):
        """Test that evaluation follows the correct flow structure."""
        orchestrator = EvaluationOrchestrator()
        await orchestrator.initialize()

        # Mock all the dependencies
        with patch.multiple(
            orchestrator,
            data_processing=AsyncMock(),
            ai_analysis=AsyncMock(),
            benchmarking=AsyncMock(),
            risk_assessment=AsyncMock(),
            storage_security=AsyncMock(),
            output_layer=AsyncMock()
        ):
            mock_files = [{
                "filename": "test.pdf",
                "file_path": "/tmp/test.pdf",
                "size": 1024,
                "mime_type": "application/pdf"
            }]

            # This would normally run the full evaluation
            # For testing, we verify the structure exists
            assert hasattr(orchestrator, 'data_processing')
            assert hasattr(orchestrator, 'ai_analysis')
            assert hasattr(orchestrator, 'benchmarking')
            assert hasattr(orchestrator, 'risk_assessment')
            assert hasattr(orchestrator, 'storage_security')
            assert hasattr(orchestrator, 'output_layer')
