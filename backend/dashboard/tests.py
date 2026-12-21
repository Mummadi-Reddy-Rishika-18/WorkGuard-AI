import json
import os
from unittest.mock import MagicMock
from django.test import SimpleTestCase as TestCase
from unittest.mock import patch

from dashboard.ai_provider import generate_answer
from automation.services import ordered_nodes


class GenerativeAssistantProviderTests(TestCase):
    def test_provider_is_disabled_without_server_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(generate_answer("hello", "No data", "Owner", "Test Co"))

    @patch("dashboard.ai_provider.urlopen")
    def test_provider_returns_model_response_and_uses_server_key(self, mock_open):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "Here is a useful answer."}}]
        }).encode("utf-8")
        mock_open.return_value = response
        with patch.dict(os.environ, {
            "WORKGUARD_AI_API_KEY": "test-secret",
            "WORKGUARD_AI_BASE_URL": "https://provider.example/v1",
            "WORKGUARD_AI_MODEL": "test-model",
            "WORKGUARD_AI_SHARE_COMPANY_CONTEXT": "true",
        }, clear=True):
            answer = generate_answer("How can I improve attendance?", "Present: 8", "Owner", "Test Co")
        self.assertEqual(answer, "Here is a useful answer.")
        request = mock_open.call_args.args[0]
        self.assertEqual(request.get_header("Authorization"), "Bearer test-secret")
        payload = json.loads(request.data.decode("utf-8"))
        self.assertIn("Present: 8", payload["messages"][1]["content"])


    @patch("dashboard.ai_provider.urlopen")
    def test_company_context_is_not_shared_without_explicit_opt_in(self, mock_open):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "I can help with general guidance."}}]
        }).encode("utf-8")
        mock_open.return_value = response
        with patch.dict(os.environ, {
            "WORKGUARD_AI_API_KEY": "test-secret",
        }, clear=True):
            generate_answer("How can I improve attendance?", "Private employee facts", "Owner", "Private Company")
        request = mock_open.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        prompt = payload["messages"][0]["content"] + payload["messages"][1]["content"]
        self.assertNotIn("Private employee facts", prompt)
        self.assertNotIn("Private Company", prompt)


    @patch("dashboard.ai_provider.urlopen")
    def test_default_provider_configuration_targets_groq(self, mock_open):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "Groq response."}}]
        }).encode("utf-8")
        mock_open.return_value = response
        with patch.dict(os.environ, {"WORKGUARD_AI_API_KEY": "test-secret"}, clear=True):
            self.assertEqual(
                generate_answer("hello", "No data", "Owner", "Test Co"),
                "Groq response.",
            )
        request = mock_open.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.groq.com/openai/v1/chat/completions")
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["model"], "openai/gpt-oss-120b")

    @patch("dashboard.ai_provider.urlopen")
    def test_provider_uses_requested_language(self, mock_open):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps({
            "choices": [{"message": {"content": "ನಮಸ್ಕಾರ"}}]
        }).encode("utf-8")
        mock_open.return_value = response
        with patch.dict(os.environ, {"WORKGUARD_AI_API_KEY": "test-secret"}, clear=True):
            answer = generate_answer(
                "ಹಾಜರಾತಿ ಹೇಗೆ ನೋಡಬಹುದು?", "No company records were shared.",
                "Owner", "WorkGuard workspace", language="kn",
            )
        self.assertEqual(answer, "ನಮಸ್ಕಾರ")
        payload = json.loads(mock_open.call_args.args[0].data.decode("utf-8"))
        self.assertIn("Respond in Kannada", payload["messages"][0]["content"])

    @patch("dashboard.ai_provider.urlopen", side_effect=TimeoutError("provider timeout"))
    def test_provider_timeout_falls_back_without_crashing(self, _mock_open):
        with patch.dict(os.environ, {"WORKGUARD_AI_API_KEY": "test-secret"}, clear=True):
            self.assertIsNone(generate_answer("hello", "No data", "Owner", "Test Co"))


class WorkflowValidationTests(TestCase):
    def test_workflow_steps_are_ordered_by_connections(self):
        definition = {
            "nodes": [
                {"id": "second", "data": {"kind": "attendance"}},
                {"id": "first", "data": {"kind": "employees"}},
            ],
            "edges": [{"source": "first", "target": "second"}],
        }
        self.assertEqual(
            [node["id"] for node in ordered_nodes(definition)],
            ["first", "second"],
        )

    def test_workflow_cycle_is_rejected(self):
        definition = {
            "nodes": [
                {"id": "a", "data": {"kind": "employees"}},
                {"id": "b", "data": {"kind": "attendance"}},
            ],
            "edges": [
                {"source": "a", "target": "b"},
                {"source": "b", "target": "a"},
            ],
        }
        with self.assertRaisesMessage(ValueError, "connection loop"):
            ordered_nodes(definition)

    def test_unknown_step_is_rejected(self):
        with self.assertRaisesMessage(ValueError, "unsupported step"):
            ordered_nodes({"nodes": [{"id": "x", "data": {"kind": "run-shell"}}], "edges": []})
