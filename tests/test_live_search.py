"""Run with ComfyUI Python from the repository root using unittest discover -s tests."""
import asyncio
import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import torch

spec = importlib.util.spec_from_file_location("live_search", Path(__file__).resolve().parents[1] / "__init__.py")
package = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = package
spec.loader.exec_module(package)
loader = package.api_loader
agent = package.search_agent


def response(data):
    return Mock(status_code=200, json=lambda: data)


class LiveSearchTests(unittest.TestCase):
    def setUp(self):
        checks = patch.object(agent, "check_ollama_model")
        checks.start()
        self.addCleanup(checks.stop)
        self.config, = loader.LiveSearch_API_Loader().load_api(
            loader.OLLAMA, "text:tag", "vision:tag", base_url="http://127.0.0.1:11434/v1")
        self.node = agent.LiveSearch_Agent()

    @patch.object(agent.requests.Session, "get")
    def test_discovery(self, get):
        get.return_value = response({"models": [{"name": "Z:latest"}, {"model": "a:q4"}, {"name": "a:q4"}]})
        self.assertEqual(loader.installed_models(), ["a:q4", "Z:latest"])
        self.assertTrue(get.call_args.args[0].endswith("/api/tags"))
        self.assertTrue(loader.LiveSearch_API_Loader.VALIDATE_INPUTS("a:q4", "Z:latest"))

    def test_urls(self):
        for suffix in ("", "/v1/", "/api/chat", "/api", "/v1/chat/completions", "/api/show"):
            self.assertEqual(loader.ollama_root("http://localhost:11434" + suffix), "http://localhost:11434")
        for invalid in ("127.0.0.1:11434", "file:///test", "http://secret@localhost", "https://host/api?key=secret"):
            with self.assertRaises(ValueError):
                loader.ollama_root(invalid)

    @patch.object(loader.config_manager, "get_api_key", return_value="stored")
    def test_alternate_host_has_no_stored_secrets(self, key):
        config, = loader.LiveSearch_API_Loader().load_api(loader.OLLAMA, "t", "v", base_url="https://other.test/v1")
        self.assertEqual(config["api_key"], "")
        key.assert_not_called()

    @patch.object(agent.requests.Session, "post")
    @patch.object(agent, "DDGS")
    @patch.object(agent.SearchTool, "fetch_url_content", return_value="")
    def test_image_search(self, fetch, ddgs, post):
        post.side_effect = [response({"message": {"content": "rainbow eucalyptus"}}),
                            response({"message": {"content": "Answer [1]"}})]
        search = ddgs.return_value.__enter__.return_value.text
        search.return_value = [{"href": "https://example.org/tree", "body": "Tree snippet"}] * 2
        settings, = package.LiveSearch_Settings().load_settings("TI2T", True, 3, "English", True)
        result = self.node.process_search("Identify", self.config, settings, torch.zeros(1, 4, 5, 3), "Botanist")
        self.assertEqual(result, ("Answer [1]", "https://example.org/tree", "rainbow eucalyptus"))
        search.assert_called_once_with("rainbow eucalyptus", backend="duckduckgo", max_results=3)
        fetch.assert_called_once()
        for call in post.call_args_list:
            self.assertEqual(call.args[0], "http://127.0.0.1:11434/api/chat")
            payload = call.kwargs["json"]
            self.assertEqual(payload["model"], self.config["ti2t_model"])
            self.assertTrue(payload["messages"][1]["images"][0].startswith("iVBOR"))
        question = payload["messages"][1]["content"]
        self.assertIn("Tree snippet", question)
        self.assertLess(question.index("Tree snippet"), question.index("Question: Identify"))
        self.assertIn("Separate image observations", question)
        self.assertIn("Botanist", payload["messages"][0]["content"])
        self.assertIn("very high confidence", payload["messages"][0]["content"])
        self.assertIn("unverified by this search", payload["messages"][0]["content"])

    @patch.object(agent.requests.Session, "post")
    @patch.object(agent, "DDGS")
    @patch.object(agent, "Nominatim")
    @patch.object(agent.requests, "get")
    def test_offline(self, get, locator, ddgs, post):
        post.return_value = response({"message": {"content": "Direct"}})
        for mode in ("TI2T", "T2T"):
            settings = {"enable_web_search": False, "mode": mode, "proxy": "http://proxy"}
            result = self.node.process_search("weather 42, -83", self.config, settings, torch.ones(2, 2, 2, 3))
            self.assertEqual(result[:2], ("Direct", ""))
            self.assertIsNone(post.call_args.kwargs["proxies"])
            payload = post.call_args.kwargs["json"]
            self.assertEqual(len(payload["messages"][1]["images"]), 2)
            self.assertEqual(payload["model"], self.config[mode.lower() + "_model"])
        for mock in (get, locator, ddgs):
            mock.assert_not_called()

    @patch.object(agent.requests.Session, "post")
    def test_anthropic_payload(self, post):
        post.return_value = response({"content": [{"type": "text", "text": "OK"}]})
        config = dict(self.config, provider="Anthropic (Claude)", api_key="test",
                      base_url="https://api.anthropic.com/v1", temperature=0.25)
        for model, temp in (("claude-sonnet-4-5", 0.25), ("claude-opus-4-1-20250805", 0.25),
                            ("claude-haiku-4-5", 0.25), ("claude-sonnet-4-6", 0.25),
                            ("claude-opus-4-7", None), ("claude-mythos-preview", None)):
            messages = self.node._messages("Role", "Question", ["encoded"])
            self.assertEqual(agent.LLMClient.chat_completion(dict(config, model=model), messages), "OK")
            payload = post.call_args.kwargs["json"]
            self.assertEqual(payload["system"], "Role")
            self.assertEqual(payload.get("temperature"), temp)
            self.assertEqual(payload["messages"][0]["content"][1]["source"]["data"], "encoded")
            self.assertEqual(post.call_args.kwargs["headers"]["anthropic-version"], "2023-06-01")

    @patch.object(agent.socket, "getaddrinfo")
    def test_validated_fallback_without_new_dns_lookup(self, resolve):
        resolve.return_value = [(0, 0, 0, "", (ip, 443)) for ip in
                                ("2001:4860:4860::8888", "2001:4860:4860::8888", "8.8.8.8")]
        with agent.requests.Session() as session:
            success = object()
            session.get = Mock(side_effect=[agent.requests.ConnectTimeout(), success])
            result = agent.SearchTool._get_page(session, "https://example.org/tree", 10, None)
            self.assertIs(result, success)
            resolve.assert_called_once()
            self.assertEqual([c.args[0] for c in session.get.call_args_list],
                             ["https://[2001:4860:4860::8888]/tree", "https://8.8.8.8/tree"])
            for call in session.get.call_args_list:
                self.assertEqual(call.kwargs["headers"]["Host"], "example.org")
                self.assertFalse(call.kwargs["allow_redirects"])
            pool = session.get_adapter("https://8.8.8.8/").poolmanager.connection_pool_kw
            self.assertEqual(pool["server_hostname"], "example.org")
            self.assertEqual(pool["assert_hostname"], "example.org")
            resolve.return_value.append((0, 0, 0, "", ("127.0.0.1", 443)))
            with self.assertRaises(ValueError):
                agent.SearchTool._get_page(session, "https://example.org/tree", 10, None)
            self.assertEqual(session.get.call_count, 2)

    @patch.object(agent.requests.Session, "get")
    @patch.object(agent.socket, "getaddrinfo")
    def test_redirect(self, resolve, get):
        resolve.side_effect = [[(0, 0, 0, "", (ip, 80))] for ip in ("8.8.8.8", "127.0.0.1")]
        get.return_value.__enter__.return_value.headers = {"Location": "http://localhost/"}
        self.assertEqual(agent.SearchTool.fetch_url_content("https://example.org"), "")
        get.assert_called_once()
        self.assertEqual(get.call_args.args[0], "https://8.8.8.8/")
        self.assertEqual(get.call_args.kwargs["headers"]["Host"], "example.org")
        self.assertFalse(get.call_args.kwargs["allow_redirects"])

    @patch.object(agent.requests.Session, "get")
    @patch.object(agent.socket, "getaddrinfo")
    def test_extract(self, resolve, get):
        resolve.return_value = [(0, 0, 0, "", ("8.8.8.8", 443))]
        page = get.return_value.__enter__.return_value
        page.is_redirect = False
        page.status_code = 200
        page.headers = {"Content-Type": "text/html; charset=UTF-8"}
        page.iter_content.return_value = [b"<nav>Skip</nav><main>Tree<script>ignored</script> bark</main>"]
        self.assertEqual(agent.SearchTool.fetch_url_content("https://example.org/tree"), "Tree bark")
        page.status_code = 202
        self.assertEqual(agent.SearchTool.fetch_url_content("https://example.org/tree"), "")
        resolve.return_value.append((0, 0, 0, "", ("::1", 443)))
        self.assertFalse(agent.SearchTool.public_url("https://example.org"))

    @patch.object(agent.SearchTool, "search_duckduckgo")
    @patch.object(agent.LLMClient, "chat_completion")
    def test_failed_optimization_never_sends_raw_prompt(self, chat, search):
        for answer in ("Error: Empty Ollama answer.", "<think>partial", "one\ntwo", ""):
            chat.return_value = answer
            result = self.node.process_search("private", self.config, {
                "optimize_query": True,
            })
            self.assertIn("No search was sent", result[0])
            self.assertEqual(result[1:], ("", ""))
        search.assert_not_called()

    @patch.object(agent, "DDGS")
    def test_verification_error(self, ddgs):
        ddgs.return_value.__enter__.return_value.text.side_effect = RuntimeError("No results found.")
        settings, = package.LiveSearch_Settings().load_settings("T2T", True, 3, "English", False, "")
        answer, _, _ = self.node.process_search("tree", self.config, settings)
        self.assertIn("verification", answer)

    @patch.object(agent.SearchTool, "search_duckduckgo", return_value=[])
    def test_empty(self, search):
        result = self.node.process_search("trees", self.config, {"optimize_query": False})
        self.assertIn("No usable", result[0])
        with self.assertRaises(ValueError):
            self.node.process_search("image", self.config, {"mode": "TI2T"})


@patch.dict(os.environ, {"LIVE_SEARCH_OLLAMA_URL": "http://localhost:11434"})
class CapabilityTests(unittest.TestCase):
    def setUp(self):
        loader._capability_cache.clear()
        self.addCleanup(loader._capability_cache.clear)

    @patch.object(loader.requests.Session, "get")
    def test_discovery_errors_are_sanitized(self, get):
        get.side_effect = loader.requests.ConnectionError("sensitive details")
        result = asyncio.run(loader.list_models(None))
        self.assertEqual(result.status, 502)
        self.assertNotIn("sensitive", result.text)

    @patch.object(loader.requests.Session, "post")
    @patch.object(loader.requests.Session, "get")
    def test_catalog_and_refresh(self, get, post):
        tags = [{"name": name, "digest": name} for name in ("text", "dual", "vector", "other")]
        get.return_value = response({"models": [None, {}, *tags]})
        caps = {"text": ["completion"], "dual": ["completion", "vision"],
                "vector": ["embedding", "vision"], "other": ["audio"]}
        post.side_effect = lambda url, json, **kw: response({"capabilities": caps[json["model"]]})
        catalog = loader.ollama_catalog()
        self.assertEqual(catalog["models"], ["dual", "other", "text", "vector"])
        self.assertEqual(catalog["t2t_models"], ["dual", "text"])
        self.assertEqual(catalog["ti2t_models"], ["dual"])
        self.assertEqual(catalog["embedding_models"], ["vector"])
        self.assertEqual(post.call_args.args[0], "http://localhost:11434/api/show")
        self.assertFalse(post.call_args.kwargs["allow_redirects"])
        self.assertEqual(loader.ollama_catalog(), catalog)
        self.assertEqual(post.call_count, 4)
        tags[0]["digest"] = "updated"
        caps["text"].append("vision")
        self.assertEqual(loader.ollama_catalog()["ti2t_models"], ["dual", "text"])
        self.assertEqual(post.call_count, 5)

    @patch.object(loader.requests.Session, "post")
    @patch.object(loader.requests.Session, "get")
    def test_partial_failure_and_legacy_servers(self, get, post):
        get.return_value = response({"models": [{"name": tag} for tag in ("a", "b", "c", "d")]})
        post.side_effect = [loader.requests.Timeout(), response({}), response({"capabilities": "vision"}),
                            response({"capabilities": ["completion"]})]
        catalog = loader.ollama_catalog()
        self.assertEqual(catalog["unknown_models"], ["a", "b", "c"])
        self.assertEqual(catalog["t2t_models"], ["d"])
        self.assertFalse(catalog["ti2t_models"])

    @patch.object(agent.SearchTool, "search_duckduckgo")
    @patch.object(loader.requests.Session, "post")
    def test_active_model_checked_before_search(self, post, search):
        config, = loader.LiveSearch_API_Loader().load_api(loader.OLLAMA, "embed", "text")
        for mode, caps in (("T2T", ["embedding"]), ("TI2T", ["completion"]), ("T2T", ["completion"])):
            post.return_value = response({"capabilities": caps})
            with self.assertRaisesRegex(ValueError, mode):
                agent.LiveSearch_Agent().process_search("test", config, {"mode": mode}, torch.ones(1, 4, 5, 3))
        search.assert_not_called()
        self.assertEqual(post.call_count, 3)



class ConfigTests(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    @patch.object(package.config_manager, "dotenv_values", return_value={"OPENAI_API_KEY": "file-key"})
    def test_private_dotenv_and_precedence(self, dotenv):
        manager = package.config_manager.ConfigManager()
        self.assertEqual(manager.get_api_key("OpenAI"), "file-key")
        self.assertNotIn("OPENAI_API_KEY", os.environ)
        os.environ["OPENAI_API_KEY"] = "environment-key"
        self.assertEqual(manager.get_api_key("OpenAI"), "environment-key")
        self.assertEqual(manager.get_api_key("OpenAI", "input-key"), "input-key")
