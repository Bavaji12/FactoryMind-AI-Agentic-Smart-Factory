import asyncio

import pytest

from app.ai.nim_client import NVIDIAInferenceError, NIMClient
from app.ai.nemo_adapter import NeMoAgentToolkitAdapter
from app.ai.embedding_service import EmbeddingService
from app.digital_twin.usd_generator import generate_factory_usd
from app.services.knowledge_base import MaintenanceKnowledgeBase
from pathlib import Path


def test_unconfigured_nim_fails_explicitly():
    with pytest.raises(NVIDIAInferenceError, match="not configured"):
        asyncio.run(NIMClient(base_url="", api_key="").chat([]))


def test_nemo_adapter_does_not_claim_to_be_active():
    status = NeMoAgentToolkitAdapter().status()
    assert status["available"] is False
    assert status["provider"] == "adapter_not_configured"


def test_local_embedding_and_knowledge_retrieval_work_without_credentials():
    embedded = asyncio.run(EmbeddingService(NIMClient(base_url="", api_key="")).embed("bearing vibration"))
    assert embedded["provider"] == "local_fallback"
    assert len(embedded["vector"]) == 128
    knowledge = MaintenanceKnowledgeBase(Path(__file__).parents[1] / "app" / "data" / "knowledge")
    results = knowledge.retrieve("bearing vibration inspection")
    assert results
    assert results[0]["source"] == "bearing_maintenance.md"
    assert results[0]["retrieval"] == "local_hash_vector"


def test_usd_export_reports_missing_openusd_cleanly(tmp_path):
    try:
        import pxr  # noqa: F401
    except ImportError:
        with pytest.raises(RuntimeError, match="OpenUSD Python bindings"):
            generate_factory_usd(tmp_path / "factory.usd")
    else:
        output = generate_factory_usd(tmp_path / "factory.usda")
        assert output.is_file()
        from pxr import Usd
        assert Usd.Stage.Open(str(output)).GetPrimAtPath("/FactoryMind/ProductionLine/CNC-001")
