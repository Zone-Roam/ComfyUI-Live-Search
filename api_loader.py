"""
LiveSearch API Loader Node
Handles LLM API configuration separately from the main search logic
"""

import asyncio
import threading
import time
from urllib.parse import urlsplit

import requests
from aiohttp import web
from .config_manager import ConfigManager

config_manager = ConfigManager()

# Expanded model configurations
# 每个 provider 包含 base_url、t2t_models（文本模型）、ti2t_models（视觉模型）
MODEL_CONFIGS = {
    "OpenAI": {
        "base_url": "https://api.openai.com/v1",
        "t2t_models": [
            "gpt-5.1",
            "gpt-5",
            "gpt-5-mini",
            "gpt-5-nano",
            "gpt-5-pro",
            "gpt-4.1",
            "gpt-4.1-mini",
            "gpt-4.1-nano",
            "gpt-4o",
            "gpt-4o-mini",
            "gpt-4-turbo",
            "gpt-4",
            "gpt-3.5-turbo",
            "o3",
            "o3-pro",
            "o3-mini",
            "o3-deep-research",
            "o4-mini-deep-research",
            "o1",
            "o1-pro"
        ],
        "ti2t_models": [
            # OpenAI 视觉模型（使用 OpenAI 兼容格式，与 SiliconFlow 相同）
            "gpt-5.1",
            "gpt-5.1-mini",
            "gpt-5",
            "gpt-5-mini",
            "gpt-5-pro",
            "gpt-4o",
            "gpt-4o-mini",
            "gpt-4-turbo"
        ]
    },
    "DeepSeek (Official)": {
        "base_url": "https://api.deepseek.com",
        "t2t_models": [
            "deepseek-chat",
            "deepseek-reasoner",
            "deepseek-v3"
        ],
        "ti2t_models": []
    },
    "DeepSeek (Aliyun)": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "t2t_models": [
            "deepseek-v3",
            "deepseek-v2.5",
            "deepseek-chat"
        ],
        "ti2t_models": []
    },
    "Gemini (OpenAI-Format)": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "t2t_models": [
            "gemini-3-pro",
            "gemini-2.5-pro",
            "gemini-2.5-flash",
            "gemini-2.5-flash-lite",
            "gemini-2.0-flash",
            "gemini-2.0-flash-lite",
            "gemini-1.5-pro",
            "gemini-1.5-flash",
            "gemini-1.5-flash-8b"
        ],
        "ti2t_models": []
    },
    "Anthropic (Claude)": {
        "base_url": "https://api.anthropic.com/v1",
        "t2t_models": [
            "claude-sonnet-4-5-20250929",
            "claude-sonnet-4-5",
            "claude-haiku-4-5-20251001",
            "claude-haiku-4-5",
            "claude-opus-4-1-20250805",
            "claude-opus-4-1"
        ],
        "ti2t_models": []
    },
    "Grok": {
        "base_url": "https://api.x.ai/v1",
        "t2t_models": [
            "grok-2-1212",
            "grok-2-vision-1212",
            "grok-2",
            "grok-beta"
        ],
        "ti2t_models": []
    },
    "Volcengine (Doubao)": {
        "base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "t2t_models": [
            # 豆包主力模型 (Model ID)
            "doubao-seed-1-6-251015",      # doubao-seed-1.6 (最新)
            "doubao-seed-1-6-250615",      # doubao-seed-1.6 (稳定)
            "doubao-seed-1-6-lite-251015", # doubao-seed-1.6-lite
            "doubao-seed-1-6-flash-250828",# doubao-seed-1.6-flash
            "doubao-seed-1-6-thinking-250715", # doubao-seed-1.6-thinking
            "doubao-seed-code-preview-251028", # doubao-seed-code
            "doubao-seed-1-6-vision-250815",   # doubao-seed-1.6-vision
            # DeepSeek (火山引擎托管)
            "deepseek-v3-1-terminus",
            "deepseek-v3-1-250821",
            # 第三方兼容 (如需自定义)
            "custom-endpoint-id"
        ],
        "ti2t_models": []
    },
    "Qwen (Aliyun)": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "t2t_models": [
            "qwen3-max",
            "qwen3-max-preview",
            "qwen-plus",
            "qwen-plus-latest",
            "qwen-flash",
            "qwen-max",
            "qwen-turbo"
        ],
        "ti2t_models": []
    },
    "SiliconFlow (硅基流动)": {
        "base_url": "https://api.siliconflow.cn/v1",
        "t2t_models": [
            # DeepSeek 系列
            "deepseek-ai/DeepSeek-V3.2-Exp",
            "Pro/deepseek-ai/DeepSeek-V3.2-Exp",
            "Pro/deepseek-ai/DeepSeek-V3.1-Terminus",
            "deepseek-ai/DeepSeek-V3.1-Terminus",
            "Pro/deepseek-ai/DeepSeek-R1",
            "Pro/deepseek-ai/DeepSeek-V3",
            "deepseek-ai/DeepSeek-R1",
            "deepseek-ai/DeepSeek-V3",
            "deepseek-ai/DeepSeek-R1-0528-Qwen3-8B",
            "deepseek-ai/DeepSeek-R1-Distill-Qwen-32B",
            "deepseek-ai/DeepSeek-R1-Distill-Qwen-14B",
            "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B",
            "Pro/deepseek-ai/DeepSeek-R1-Distill-Qwen-7B",
            "deepseek-ai/DeepSeek-V2.5",
            # Qwen 系列
            "Qwen/Qwen3-Next-80B-A3B-Instruct",
            "Qwen/Qwen3-Next-80B-A3B-Thinking",
            "Qwen/Qwen3-Coder-30B-A3B-Instruct",
            "Qwen/Qwen3-Coder-480B-A35B-Instruct",
            "Qwen/Qwen3-30B-A3B-Thinking-2507",
            "Qwen/Qwen3-30B-A3B-Instruct-2507",
            "Qwen/Qwen3-235B-A22B-Thinking-2507",
            "Qwen/Qwen3-235B-A22B-Instruct-2507",
            "Qwen/Qwen3-30B-A3B",
            "Qwen/Qwen3-32B",
            "Qwen/Qwen3-14B",
            "Qwen/Qwen3-8B",
            "Qwen/Qwen3-235B-A22B",
            "Qwen/Qwen2.5-72B-Instruct-128K",
            "Qwen/Qwen2.5-72B-Instruct",
            "Qwen/Qwen2.5-32B-Instruct",
            "Qwen/Qwen2.5-14B-Instruct",
            "Qwen/Qwen2.5-7B-Instruct",
            "Qwen/Qwen2.5-Coder-32B-Instruct",
            "Qwen/Qwen2.5-Coder-7B-Instruct",
            "Qwen/Qwen2-7B-Instruct",
            "Qwen/QwQ-32B",
            "Pro/Qwen/Qwen2.5-7B-Instruct",
            "Pro/Qwen/Qwen2-7B-Instruct",
            # GLM 系列（智谱）
            "zai-org/GLM-4.6",
            "zai-org/GLM-4.5-Air",
            "zai-org/GLM-4.5",
            "THUDM/GLM-Z1-32B-0414",
            "THUDM/GLM-4-32B-0414",
            "THUDM/GLM-Z1-Rumination-32B-0414",
            "THUDM/GLM-4-9B-0414",
            "THUDM/glm-4-9b-chat",
            "Pro/THUDM/glm-4-9b-chat",
            # 其他模型
            "inclusionAI/Ling-1T",
            "inclusionAI/Ring-flash-2.0",
            "inclusionAI/Ling-flash-2.0",
            "inclusionAI/Ling-mini-2.0",
            "moonshotai/Kimi-K2-Instruct-0905",
            "ByteDance-Seed/Seed-OSS-36B-Instruct",
            "stepfun-ai/step3",
            "baidu/ERNIE-4.5-300B-A47B",
            "ascend-tribe/pangu-pro-moe",
            "tencent/Hunyuan-A13B-Instruct",
            "MiniMaxAI/MiniMax-M1-80k",
            "Tongyi-Zhiwen/QwenLong-L1-32B",
            "internlm/internlm2_5-7b-chat"
        ],
        "ti2t_models": [
            # DeepSeek VLM 系列
            "deepseek-ai/DeepSeek-OCR",
            "deepseek-ai/deepseek-vl2",
            # Qwen3 VL 系列
            "Qwen/Qwen3-VL-32B-Instruct",
            "Qwen/Qwen3-VL-32B-Thinking",
            "Qwen/Qwen3-VL-8B-Instruct",
            "Qwen/Qwen3-VL-8B-Thinking",
            "Qwen/Qwen3-VL-30B-A3B-Instruct",
            "Qwen/Qwen3-VL-30B-A3B-Thinking",
            "Qwen/Qwen3-VL-235B-A22B-Instruct",
            "Qwen/Qwen3-VL-235B-A22B-Thinking",
            # Qwen2.5 VL 系列
            "Qwen/Qwen2.5-VL-32B-Instruct",
            "Qwen/Qwen2.5-VL-72B-Instruct",
            "Pro/Qwen/Qwen2.5-VL-7B-Instruct",
            # Qwen2 VL 系列
            "Qwen/Qwen2-VL-72B-Instruct",
            # Qwen3 Omni 系列
            "Qwen/Qwen3-Omni-30B-A3B-Instruct",
            "Qwen/Qwen3-Omni-30B-A3B-Thinking",
            "Qwen/Qwen3-Omni-30B-A3B-Captioner",
            # QVQ 系列
            "Qwen/QVQ-72B-Preview",
            # GLM V 系列（视觉）
            "zai-org/GLM-4.5V",
            "Pro/THUDM/GLM-4.1V-9B-Thinking",
            "THUDM/GLM-4.1V-9B-Thinking"
        ]
    },
    "Ollama (Local)": {
        "base_url": "",
        "t2t_models": [],
        "ti2t_models": [],
    },
    "Custom": {
        "base_url": "",
        "t2t_models": ["custom-model"],
        "ti2t_models": ["custom-vlm-model"]
    }
}

OLLAMA = "Ollama (Local)"
_discovery_lock = threading.Lock()
_capability_cache = {}


def ollama_root(url=""):
    root = (url.strip() or config_manager.get_setting("LIVE_SEARCH_OLLAMA_URL")
            or "http://127.0.0.1:11434").rstrip("/")
    parts = urlsplit(root)
    if (parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None
            or parts.query or parts.fragment or "\\" in root):
        raise ValueError("Use an HTTP(S) Ollama base URL without credentials, query or fragment.")
    for suffix in ("/api/chat", "/api/tags", "/api/show", "/api", "/v1/chat/completions", "/v1"):
        if root.endswith(suffix):
            return root[:-len(suffix)]
    return root


def _ollama_session(key):
    session = requests.Session()
    session.trust_env = False
    if key:
        session.headers["Authorization"] = f"Bearer {key}"
    return session


def _installed_tags(session, root):
    response = session.get(root + "/api/tags", timeout=(3, 6), allow_redirects=False)
    if response.status_code != 200:
        raise requests.HTTPError(f"Ollama tags returned HTTP {response.status_code}")
    models = response.json()["models"]
    if not isinstance(models, list):
        raise ValueError("Invalid Ollama tags response.")
    tags = {}
    for item in models:
        if not isinstance(item, dict):
            continue
        name = item.get("name") or item.get("model")
        if isinstance(name, str) and name.strip():
            tags[name] = item.get("digest")
    return dict(sorted(tags.items(), key=lambda item: item[0].casefold()))


def installed_models():
    with _ollama_session(config_manager.get_api_key(OLLAMA)) as session:
        return list(_installed_tags(session, ollama_root()))


def _capabilities(session, root, name):
    # Older servers and some model registries do not expose capabilities.
    try:
        response = session.post(root + "/api/show", json={"model": name},
                                timeout=(2, 4), allow_redirects=False)
        if response.status_code == 200:
            data = response.json()
            caps = data.get("capabilities") if isinstance(data, dict) else None
            if isinstance(caps, list):
                return {c for c in caps if isinstance(c, str) and c}
    except (requests.RequestException, ValueError):
        pass
    return set()


def check_ollama_model(config, mode, has_images=False):
    # Only check the active slot. Saved workflows and API clients can bypass the menus.
    root = config["base_url"]
    if root != ollama_root():
        return
    with _ollama_session(config.get("api_key")) as session:
        caps = _capabilities(session, root, config["model"])
    required = {"completion", "vision"} if mode == "TI2T" or has_images else {"completion"}
    if caps and not required.issubset(caps):
        missing = " and ".join(sorted(required - caps))
        raise ValueError(f"{config['model']} lacks {missing} support for {mode}. "
                         "Choose a compatible Ollama model in Live Search API Loader.")


def ollama_catalog():
    # Never take a discovery URL or credentials from the browser.
    root = ollama_root()
    with _discovery_lock, _ollama_session(config_manager.get_api_key(OLLAMA)) as session:
        tags = _installed_tags(session, root)
        catalog = {"models": list(tags), "base_url": root, "t2t_models": [],
                   "ti2t_models": [], "embedding_models": [], "unknown_models": []}
        # Refresh the tag list every time. Reuse only verified, unchanged entries.
        cache = {}
        deadline = time.monotonic() + 12
        for name, digest in tags.items():
            key = (root, name, digest)
            caps = _capability_cache.get(key) if isinstance(digest, str) and digest else None
            if not caps and time.monotonic() < deadline:
                caps = _capabilities(session, root, name)
            if not caps:
                catalog["unknown_models"].append(name)
                continue
            if isinstance(digest, str) and digest:
                cache[key] = caps
            if "completion" in caps:
                catalog["t2t_models"].append(name)
                if "vision" in caps:
                    catalog["ti2t_models"].append(name)
            if "embedding" in caps:
                catalog["embedding_models"].append(name)
        _capability_cache.clear()
        _capability_cache.update(cache)
        return catalog


async def list_models(request):
    try:
        catalog = await asyncio.get_running_loop().run_in_executor(None, ollama_catalog)
        return web.json_response(catalog, headers={"Cache-Control": "no-store"})
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError) as exc:
        return web.json_response({"error": f"Ollama discovery failed ({type(exc).__name__})"}, status=502)


try:
    from server import PromptServer
except ImportError:
    PromptServer = None

if PromptServer is not None and hasattr(PromptServer, "instance"):
    PromptServer.instance.routes.get("/live_search/ollama/models")(list_models)


class LiveSearch_API_Loader:
    """
    API Configuration Loader Node
    Separated from main search logic for better organization
    """

    @classmethod
    def INPUT_TYPES(cls):
        # Get all providers
        providers = list(MODEL_CONFIGS.keys())

        # Get all unique models for T2T
        all_t2t_models = []
        for config in MODEL_CONFIGS.values():
            all_t2t_models.extend(config.get("t2t_models", []))
        unique_t2t_models = list(dict.fromkeys(all_t2t_models))
        # Add placeholder for validation when list is empty in frontend
        unique_t2t_models.append("No T2T models available")

        # Get all unique models for TI2T
        all_ti2t_models = []
        for config in MODEL_CONFIGS.values():
            all_ti2t_models.extend(config.get("ti2t_models", []))
        unique_ti2t_models = list(dict.fromkeys(all_ti2t_models))
        # Add placeholder for validation when list is empty in frontend
        unique_ti2t_models.append("No VLM models available")

        return {
            "required": {
                "provider": (providers, {"default": "DeepSeek (Official)", "live_search_models": MODEL_CONFIGS}),
                "t2t_model": (unique_t2t_models, {"default": "deepseek-chat"}),
                "ti2t_model": (unique_ti2t_models, {"default": "Qwen/Qwen2.5-VL-72B-Instruct"}),
            },
            "optional": {
                "api_key": ("STRING", {"default": "", "placeholder": "Leave empty to use .env or config file"}),
                "base_url": ("STRING", {"default": "", "placeholder": "Leave empty to use default"}),
                "temperature": ("FLOAT", {"default": 0.7, "min": 0.0, "max": 2.0, "step": 0.1}),
                "max_tokens": ("INT", {"default": 2048, "min": 1, "max": 128000, "step": 1,
                                       "tooltip": "Output limit per call. Ollama context size is set on the server."}),
                "timeout": ("INT", {"default": 120, "min": 10, "max": 600, "step": 10}),
            }
        }

    RETURN_TYPES = ("MODEL_CONFIG",)
    RETURN_NAMES = ("model_config",)
    FUNCTION = "load_api"
    CATEGORY = "LiveSearch"

    @classmethod
    def VALIDATE_INPUTS(cls, t2t_model, ti2t_model):
        # ComfyUI's static combo list cannot include dynamically installed tags.
        return all(isinstance(value, str) and value.strip() for value in (t2t_model, ti2t_model))

    def load_api(self, provider, t2t_model, ti2t_model, api_key="", base_url="", temperature=0.7, max_tokens=2048, timeout=120):
        """
        Load and validate API configuration
        Returns a config dict that can be passed to other nodes
        """
        default = MODEL_CONFIGS[provider]["base_url"]
        resolved_base_url = base_url.strip().rstrip("/") or default
        if provider == OLLAMA:
            default = ollama_root()
            resolved_base_url = ollama_root(base_url)
        if not resolved_base_url:
            raise ValueError("Custom provider requires a base URL.")
        # Never forward stored provider secrets to a workflow-supplied alternate host.
        resolved_api_key = api_key.strip()
        if resolved_base_url == default:
            resolved_api_key = config_manager.get_api_key(provider, resolved_api_key)

        model_config = {
            "provider": provider,
            "t2t_model": t2t_model,
            "ti2t_model": ti2t_model,
            "api_key": resolved_api_key,
            "base_url": resolved_base_url,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "timeout": timeout
        }

        return (model_config,)

NODE_CLASS_MAPPINGS = {
    "LiveSearch_API_Loader": LiveSearch_API_Loader
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "LiveSearch_API_Loader": "🔑 Live Search API Loader"
}

