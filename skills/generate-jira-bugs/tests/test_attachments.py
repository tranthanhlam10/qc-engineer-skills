"""Tests for attachment upload feature."""
from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_ROOT / "scripts"

import sys
sys.path.insert(0, str(SCRIPTS_DIR))

from jira_bug_skill.cli import validate_attach_files
from jira_bug_skill.common import InputError
from jira_bug_skill.config import (
    ATTACHMENT_ALLOWED_EXTENSIONS,
    ATTACHMENT_MAX_FILE_SIZE_MB,
    ATTACHMENT_MAX_FILES_PER_ISSUE,
    ATTACHMENT_MAX_PARALLEL_UPLOADS,
)
from jira_bug_skill.jira_adapter import JIRA_ADAPTER
from jira_bug_skill.jira_client import upload_attachment, upload_attachments
from jira_bug_skill.manifest import RunManifest
from jira_bug_skill.presentation import compact_preview


class AttachmentConfigTests(unittest.TestCase):
    """C1: Attachment policy is loaded and validated."""

    def test_attachment_policy_constants_are_loaded(self):
        self.assertGreater(ATTACHMENT_MAX_FILE_SIZE_MB, 0)
        self.assertGreater(ATTACHMENT_MAX_FILES_PER_ISSUE, 0)
        self.assertGreater(ATTACHMENT_MAX_PARALLEL_UPLOADS, 0)
        self.assertTrue(len(ATTACHMENT_ALLOWED_EXTENSIONS) > 0)
        self.assertIn(".png", ATTACHMENT_ALLOWED_EXTENSIONS)
        self.assertIn(".txt", ATTACHMENT_ALLOWED_EXTENSIONS)
        self.assertIn(".log", ATTACHMENT_ALLOWED_EXTENSIONS)

    def test_attachment_max_files_is_10(self):
        self.assertEqual(ATTACHMENT_MAX_FILES_PER_ISSUE, 10)

    def test_adapter_has_attachment_path(self):
        path = JIRA_ADAPTER.attachment_path("TEST-123")
        self.assertIn("/rest/api/2/issue/TEST-123/attachments", path)


class AttachmentCLIValidationTests(unittest.TestCase):
    """C2: CLI --attach validation."""

    def test_empty_attach_returns_empty(self):
        self.assertEqual(validate_attach_files([]), [])

    def test_nonexistent_file_raises(self):
        with self.assertRaises(InputError) as ctx:
            validate_attach_files(["/nonexistent/file.png"])
        error_msg = str(ctx.exception).casefold()
        self.assertTrue("file" in error_msg and "nonexistent" in error_msg)

    def test_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(InputError) as ctx:
                validate_attach_files([tmpdir])
            self.assertIn("file", str(ctx.exception).casefold())

    def test_disallowed_extension_raises(self):
        with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as f:
            f.write(b"test")
        try:
            with self.assertRaises(InputError) as ctx:
                validate_attach_files([f.name])
            self.assertIn("extension", str(ctx.exception).casefold())
        finally:
            os.unlink(f.name)

    def test_valid_file_is_accepted(self):
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(b"\x89PNG\r\n\x1a\n")
        try:
            result = validate_attach_files([f.name])
            self.assertEqual(len(result), 1)
            self.assertTrue(os.path.isabs(result[0]))
        finally:
            os.unlink(f.name)

    def test_multiple_valid_files(self):
        files = []
        try:
            for ext in (".png", ".txt", ".log"):
                f = tempfile.NamedTemporaryFile(suffix=ext, delete=False)
                f.write(b"test content")
                f.close()
                files.append(f.name)
            result = validate_attach_files(files)
            self.assertEqual(len(result), 3)
        finally:
            for f in files:
                os.unlink(f)

    def test_too_many_files_raises(self):
        files = []
        try:
            for i in range(ATTACHMENT_MAX_FILES_PER_ISSUE + 1):
                f = tempfile.NamedTemporaryFile(suffix=".txt", delete=False)
                f.write(b"test")
                f.close()
                files.append(f.name)
            with self.assertRaises(InputError):
                validate_attach_files(files)
        finally:
            for f in files:
                os.unlink(f)


class AttachmentUploadTests(unittest.TestCase):
    """C3: Upload functions with mocked HTTP."""

    @patch("jira_bug_skill.jira_client.urllib.request.urlopen")
    @patch("jira_bug_skill.jira_client.jira_credentials", return_value=("https://jira.test.com", "", "fake-token"))
    def test_upload_success(self, mock_creds, mock_urlopen):
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.read.return_value = json.dumps([{"id": "12345", "filename": "bug.png"}]).encode()
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(b"\x89PNG test image data")
        try:
            result = upload_attachment("TEST-123", f.name)
            self.assertTrue(result["ok"])
            self.assertEqual(result["filename"], os.path.basename(f.name))

            call_args = mock_urlopen.call_args
            request = call_args[0][0]
            self.assertIn("multipart/form-data", request.get_header("Content-type"))
            self.assertEqual(request.get_header("X-atlassian-token"), "no-check")
            self.assertIn("/attachments", request.full_url)
        finally:
            os.unlink(f.name)

    @patch("jira_bug_skill.jira_client.urllib.request.urlopen")
    @patch("jira_bug_skill.jira_client.jira_credentials", return_value=("https://jira.test.com", "", "fake-token"))
    def test_upload_http_error(self, mock_creds, mock_urlopen):
        import urllib.error
        error = urllib.error.HTTPError(
            "https://jira.test.com/rest/api/2/issue/TEST-123/attachments",
            413, "Request Entity Too Large", {}, None
        )
        error.read = MagicMock(return_value=b"File too large")
        mock_urlopen.side_effect = error

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(b"test")
        try:
            result = upload_attachment("TEST-123", f.name)
            self.assertFalse(result["ok"])
            self.assertIn("413", result["error"])
        finally:
            os.unlink(f.name)

    def test_upload_nonexistent_file_returns_error(self):
        # upload_attachment reads credentials first, so mock them
        with patch("jira_bug_skill.jira_client.jira_credentials", return_value=("https://jira.test.com", "", "fake-token")):
            result = upload_attachment("TEST-123", "/nonexistent/file.png")
            self.assertFalse(result["ok"])
            self.assertIn("file", result["error"].casefold())

    @patch("jira_bug_skill.jira_client.upload_attachment")
    def test_upload_attachments_parallel(self, mock_upload):
        mock_upload.return_value = {"ok": True, "filename": "test.png"}
        results = upload_attachments("TEST-123", ["/a.png", "/b.png", "/c.png"])
        self.assertEqual(len(results), 3)
        self.assertEqual(mock_upload.call_count, 3)

    def test_upload_attachments_empty(self):
        results = upload_attachments("TEST-123", [])
        self.assertEqual(results, [])


class AttachmentManifestTests(unittest.TestCase):
    """C4: Manifest tracks attachment state."""

    def test_new_candidate_has_attachment_fields(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test-manifest.json"
            manifest = RunManifest(path, "TEST-123", "TEST")
            entry = manifest.ensure_candidate("cand-1", "hash-1", {"summary": "test"})
            self.assertFalse(entry["attachments_uploaded"])
            self.assertEqual(entry["attachment_results"], [])

    def test_manifest_update_attachment_state(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test-manifest.json"
            manifest = RunManifest(path, "TEST-123", "TEST")
            manifest.ensure_candidate("cand-1", "hash-1", {"summary": "test"})
            manifest.update(
                "cand-1",
                attachments_uploaded=True,
                attachment_results=[{"filename": "bug.png", "ok": True, "error": ""}],
            )
            entry = manifest.data["candidates"]["cand-1"]
            self.assertTrue(entry["attachments_uploaded"])
            self.assertEqual(len(entry["attachment_results"]), 1)

    def test_manifest_resume_preserves_uploaded_state(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "test-manifest.json"
            manifest = RunManifest(path, "TEST-123", "TEST")
            manifest.ensure_candidate("cand-1", "hash-1", {"summary": "test"})
            manifest.update("cand-1", attachments_uploaded=True, attachment_results=[])

            manifest2 = RunManifest(path, "TEST-123", "TEST")
            entry = manifest2.data["candidates"]["cand-1"]
            self.assertTrue(entry["attachments_uploaded"])


class AttachmentPreviewTests(unittest.TestCase):
    """C6: Compact preview shows attachment info."""

    def _minimal_preview(self, **extra):
        preview = {
            "schema": "ynm-qc-bug-candidate/v2",
            "project": "TEST",
            "issue_type": "Bug",
            "selection_mode": "all",
            "source_kind": "chat",
            "header_mapping": {},
            "drafts": [],
            "errors": [],
            "skipped": [],
            "quality_warnings": [],
            "source_url": None,
            "found_in_environment_field": None,
            "jira": {"deployment": "server", "api_version": "2", "description_format": "wiki"},
            "related_task": {"key": "TEST-1", "input": "TEST-1", "project": "TEST", "link_type": "Relation", "verified": False},
            "duplicate_search": {"checked": False, "candidates_with_matches": 0},
            "stats": {"input_rows": 0, "drafts": 0, "validation_errors": 0, "skipped_by_selection": 0, "quality_warnings": 0, "ready_for_review": 0, "create_ready": 0, "ready": 0, "needs_clarification": 0, "invalid": 0, "skip_existing": 0},
        }
        preview.update(extra)
        return preview

    def test_pending_attachments_in_compact(self):
        preview = self._minimal_preview(pending_attachments=["bug.png", "log.txt"])
        result = compact_preview(preview, 5)
        self.assertEqual(result["pending_attachments"], ["bug.png", "log.txt"])

    def test_attachment_results_in_compact(self):
        preview = self._minimal_preview(
            attachment_results=[{"issue_key": "TEST-2", "uploads": [{"ok": True, "filename": "bug.png"}]}],
            stats={
                "input_rows": 1, "drafts": 1, "ready_for_review": 1, "create_ready": 1,
                "needs_clarification": 0, "invalid": 0, "skip_existing": 0,
                "skipped_by_selection": 0, "created": 1, "linked": 1,
                "create_failed": 0, "link_failed": 0,
                "attachments_attempted": 1, "attachments_uploaded": 1, "attachments_failed": 0,
            },
        )
        result = compact_preview(preview, 5)
        self.assertIn("attachment_results", result)
        self.assertEqual(result["stats"]["attachments_uploaded"], 1)
        self.assertEqual(result["stats"]["attachments_failed"], 0)

    def test_no_attachment_fields_when_absent(self):
        preview = self._minimal_preview()
        result = compact_preview(preview, 5)
        self.assertNotIn("pending_attachments", result)
        self.assertNotIn("attachment_results", result)


if __name__ == "__main__":
    unittest.main()
