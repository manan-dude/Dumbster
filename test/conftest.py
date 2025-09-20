import pytest
import asyncio
from unittest.mock import Mock
import tempfile
import os

@pytest.fixture
def temp_file():
    """Create a temporary file for testing."""
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        tmp.write(b"Test content")
        temp_path = tmp.name

    yield temp_path

    # Cleanup
    try:
        os.unlink(temp_path)
    except OSError:
        pass

@pytest.fixture
def mock_document_input():
    """Mock document input for testing."""
    return {
        "filename": "test_pitch.pdf",
        "file_path": "/tmp/test.pdf",
        "size": 1024,
        "mime_type": "application/pdf"
    }

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()
