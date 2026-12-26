<div align="center">

# 🌐 Live Search - Real-time Web Search for ComfyUI

**Connect Your ComfyUI to the Internet | Search, Scrape, Summarize**

[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.8%2B-green)](https://www.python.org/)
[![LLM](https://img.shields.io/badge/LLM-8%2B_Providers-orange)](https://github.com/Zone-Roam/ComfyUI-Live-Search)

**🔥 Use Cases**: Real-time Weather · News Summary · Fact Checking · Product Reviews · Web Scraping · GPS Coordinate Conversion

**🤖 Supported Models**: GPT-5.1 · DeepSeek-V3 · Gemini 3 Pro · Claude 4.5 · Qwen3 · Doubao · Llama 4 · Ollama

[中文文档](README_CN.md) | [English](README.md)

</div>

---

## 📖 Why Choose Live Search?

**ComfyUI Live Search** brings the internet directly to your workflows! This powerful **internet search node** provides:

✅ **Real-time Search**: DuckDuckGo search engine, stable and reliable  
✅ **AI Summarization**: Automatically reads web pages and extracts key information  
✅ **Multi-LLM Support**: GPT-5.1, DeepSeek-V3, Gemini 3 Pro, Claude 4.5, Qwen3, and 8+ LLM providers  
✅ **Modular Architecture**: Separated API config, search settings, and execution logic  
✅ **Chinese-Friendly**: Perfect support for Chinese LLM providers (Qwen, Doubao, DeepSeek)

**Typical Use Cases**:
- 🌤️ Query real-time weather to generate scene images
- 📰 Fetch latest news and generate related content
- 🔍 Fact checking and information verification
- 🛍️ Product information lookup and review summarization
- 📍 GPS coordinate to location conversion (e.g., "40.00023, 116.27808" → "Beijing, Haidian District")
- 💬 Pure LLM chat (disable web search for direct AI conversations)
- 🌐 Any creative workflow requiring internet information

## 🏗️ New Modular Architecture

**Inspired by [comfyui_LLM_party](https://github.com/heshengtao/comfyui_LLM_party)'s excellent design**, we adopt a **modular layered architecture**:

### 📊 Node Composition

```
🔑 API Loader → ⚙️ Settings → 🌐 Search Agent → Results
```

| Node | Function | Output |
|------|----------|--------|
| **🔑 Live Search API Loader** | API config & model selection | MODEL_CONFIG |
| **⚙️ Live Search Settings** | Search parameters | SEARCH_SETTINGS |
| **🌐 Live Search Agent** | Main search logic | answer, source_urls, optimized_prompt |

### ✅ New Architecture Benefits

- **Modular Design**: Separation of config and logic, easier to maintain
- **Reusability**: One API Loader can connect to multiple Agents
- **Flexibility**: Different Settings for different scenarios
- **Professional**: Best practices from large-scale projects

### 🔄 Backward Compatibility

- This package registers the three nodes above. Existing three-node workflows default to direct DuckDuckGo search.

---

## ✨ Key Features

- **🔍 DuckDuckGo Search Engine**  
  Search directly without a key or select an optional SerpApi backend.
  
- **🧠 Multi-Provider Model Hub (Text & Vision)**  
  - **OpenAI**: GPT-5.x, GPT-4.1 family, GPT-4o (now fully TI2T-capable)  
  - **SiliconFlow**: DeepSeek, Qwen3/Qwen2.5 VL, GLM-4.5V, Qwen3-Omni, etc. (single provider covering 70+ CN models)  
  - **DeepSeek Official / Aliyun / Volcengine**, **Gemini (OpenAI-format)**, **Anthropic Claude**, **Qwen (Aliyun)**, **Grok**, **Doubao**, **Ollama (local)**  

- **🖼️ Dual Mode: T2T & TI2T**  
  - **T2T**: Text search and summarization. Ollama also receives any connected images.
  - **TI2T**: Vision-language pipeline (prompt + IMAGE) for reverse image search, landmark recognition, document reading, etc.
  - TI2T can combine image context with live search using a vision-capable model, including local Ollama models.

- **🌦️ Structured Tooling**  
  - **Open-Meteo** integration for precise real-time weather/time when GPS coordinates are provided  
  - **geopy + Nominatim** reverse geocoding (lat/lon → city/country)  
  - **Query Optimization** (rename: `optimize_query`) improves English search keywords while keeping answers in your selected language  
  - The agent asks the model to distinguish image observations from web evidence and cite numbered sources.

- **🈚 Multi-Language Output**  
  Explicit output control: **中文** or **English** (no more “Auto” surprises). System prompts enforce consistency for both LLM and VLM flows.

- **🔐 API keys**
  Keep secrets on the server. Widget values can be saved in workflows and image metadata.

## 🧠 T2T vs TI2T Modes

| Mode | Inputs | Model Slot | Flow | Perfect For |
|------|--------|------------|------|-------------|
| **T2T (Text → Text)** | Prompt, optional images for Ollama | `t2t_model` | Search (DuckDuckGo) → read public pages → inject Open-Meteo & geopy context → LLM summarization. | Weather/time, news, fact checking, research, pure LLM chat (disable web search). |
| **TI2T (Text + IMAGE → Text)** | Prompt + ComfyUI IMAGE tensor | `ti2t_model` | Optional Google Lens lookup → VLM query generation → DuckDuckGo → VLM answer with images and sources. | Landmark recognition, “reverse image” info, screenshot comprehension, visual + real-time hybrid tasks. |

**Implementation Notes**
- API Loader now provides **independent `t2t_model` / `ti2t_model` dropdowns** per provider. Agent auto-selects based on Settings `mode`.
- Ollama receives **all attached images in order on every model call**, including T2T and web-off requests. Use a vision-capable model in the active slot when attaching images. Other providers receive only the first image in TI2T and no images in T2T.
- For reverse search, select **SerpApi (Google Lens + DuckDuckGo Light)**. TI2T uses the first image for Lens and the whole Ollama batch for query generation and the final answer. T2T uses Light only.
- Both modes reuse the unified **`MODEL_CONFIG`** output, so legacy workflows remain compatible.

#### OpenAI GPT-5.x usage notes
- Access to GPT-5.1 family still requires an OpenAI plan with GPT-5 privileges (Pro/Team/Enterprise). If the API returns 404/403, double-check your account permissions.
- Live Search automatically switches GPT-5.* calls to the **Responses API**. You do not need to edit the base URL; simply pick `gpt-5.1`, `gpt-5.1-mini`, `gpt-5`, `gpt-5-mini`, or `gpt-5-pro` in API Loader.
- The node maps `max_tokens` → OpenAI's `max_output_tokens` under the hood, so you can keep using the same control in the UI.
- TI2T (image + text) is currently validated for `gpt-5.1`, `gpt-5.1-mini`, `gpt-5`, `gpt-5-mini`, and `gpt-5-pro`. Older GPT-4 models stay available for backward compatibility.

## 🚀 Installation

### Method 1: via ComfyUI Manager (Recommended)

1. Open **Manager** panel in ComfyUI
2. Click **Install Custom Nodes**
3. Search for `Live Search`
4. Click **Install** and restart ComfyUI

### Method 2: Git Clone

Navigate to your ComfyUI `custom_nodes` directory and run:

```bash
git clone https://github.com/Zone-Roam/ComfyUI-Live-Search.git
cd ComfyUI-Live-Search

# If using Portable version of ComfyUI (Recommended)
..\..\..\python_embeded\python.exe -m pip install -r requirements.txt

# If using system Python or virtual environment
pip install -r requirements.txt
```

Then restart ComfyUI.

### Method 3: Manual Installation

1. Download the ZIP file
2. Extract it to `ComfyUI/custom_nodes/ComfyUI-Live-Search`
3. Install dependencies as shown in Method 2
4. Restart ComfyUI

## 🛠️ Usage Guide

### 📸 Demo Screenshots

| Screenshot | Scenario |
|------------|----------|
| ![TI2T Landmark + Weather](images/ScreenShot_2025-11-26_031749_809.png) | **TI2T · Eiffel Tower + Web Search**: upload an Eiffel Tower photo, let GPT‑5.1 VLM generate `current local time weather Eiffel Tower Paris France`, run DuckDuckGo, and answer “这里是巴黎埃菲尔铁塔 … 当前温度 …”. |
| ![TI2T Object ID](images/ScreenShot_2025-11-26_023515_251.png) | **TI2T · Cartoon Recognition**: feed a Pikachu image with prompt “这个东西是什么？”，VLM 模型在 `Web Search OFF` 下直接描述颜色、特征与动画背景。 |
| ![T2T Coordinates Weather](images/ScreenShot_2025-11-26_184426_283.png) | **T2T · GPS Weather Lookup**: text prompt “Please help me find the current time and weather for coordinates 40.00023661635351, 116.27808154448789...”，启用 web search 获取海淀区实时天气并输出中文摘要。 |

> Tip: mix and match Settings (mode, language, proxy) with different providers to recreate these flows or capture your own demos.

---

### Modular Node Workflow (Recommended) ⭐

#### **🔑 Live Search API Loader**

Configure LLM API and model parameters.

#### Ollama setup

Select **Ollama (Local)** and leave **base_url** blank for a local installation.
If a saved workflow contains a bare address such as `127.0.0.1:11434`, clear it or enter
`http://127.0.0.1:11434`. The server lists installed tags with `/api/tags` and checks [Ollama capabilities](https://docs.ollama.com/api-reference/show-model-details)
with `/api/show`. **T2T** lists completion models. **TI2T** requires both completion
and vision. A multimodal chat model appears in both lists. Embedding-only models
appear in neither. **Refresh Ollama models** checks for new or changed tags and
retries missing capability data. Unverified tags can be entered by right-clicking
the loader. Saved tags are retained, and an incompatible active model produces an
error before any search. The unused slot does not need a working model.

For another Ollama server, set `LIVE_SEARCH_OLLAMA_URL` in this node's `.env` and
restart ComfyUI. Leave the widget blank or match that URL. A workflow URL override
only changes inference. Discovery always uses the server configuration. Ollama
requests use native `/api/chat` and accept existing URLs ending in `/v1`.
Stored provider keys only apply to the configured default endpoint.

With web search enabled, the selected backend receives the query. Disabling
optimization sends the original prompt as the query, except in the two-stage Lens
flow, which always generates a query. If generation fails, the node stops before
text search. Coordinates can also go to Nominatim and weather queries to Open-Meteo.
The search proxy does not apply to Ollama. With search off, only the model provider is contacted.
For troubleshooting, try T2T with search off first, then enable search and check
the source URLs and actual query.

Ollama controls the context window. The loader's `max_tokens` sets the output
limit per call (`num_predict`). Each call has its own context. Allow room for the
prompt, images, excerpts, reasoning and answer in the largest call. Larger batches
can increase token usage and latency. Debug logs report token counts for each call.

Run offline tests from the repository root with ComfyUI's Python using
`python -m unittest discover -s tests` and with Node using `node tests/dropdowns.mjs`.

#### Loader inputs

| Parameter | Description |
|-----------|-------------|
| **provider** | Choose provider: OpenAI, SiliconFlow, DeepSeek, Gemini, Anthropic, Qwen, Doubao, Ollama, etc. |
| **t2t_model** | Text-capable model for T2T mode (LLM) |
| **ti2t_model** | Vision-language model for TI2T mode (VLM). Shows “No VLM models available” if the provider has none. |
| **api_key** | API key (optional, supports .env) |
| **base_url** | API endpoint (optional, falls back to provider defaults) |
| **temperature** | Temperature (0.0-2.0) |
| **max_tokens** | Maximum output length |
| **timeout** | Request timeout |

#### **⚙️ Live Search Settings**

Configure search behavior.

| Parameter | Description |
|-----------|-------------|
| **mode** | `T2T` (text) or `TI2T` (text + image). TI2T expects an IMAGE input on the Agent node. |
| **enable_web_search** | Enable/disable web search (OFF = use as pure LLM) |
| **num_results** | Maximum sources per search (1–10). Lens and text each use this limit. |
| **output_language** | Output language: `中文` or `English` |
| **optimize_query** | LLM-powered search keyword optimization (English-focused for better search recall) |
| **proxy** | Proxy address (optional) |
| **search_backend** | Direct DuckDuckGo (default), or SerpApi with DuckDuckGo Light, Search, Images, or Google Lens + DuckDuckGo Light |

#### **🌐 Live Search Agent**

Main search node, connects to the above two nodes.

| Input | Type | Description |
|-------|------|-------------|
| **prompt** | STRING | Your question |
| **model_config** | MODEL_CONFIG | From API Loader |
| **search_settings** | SEARCH_SETTINGS | From Settings |
| *(optional)* **image** | IMAGE | Required when `mode = TI2T`. Pass any ComfyUI image tensor (RGB/RGBA). |
| *(optional)* **role** | STRING | Custom system prompt injected before the default instructions. |

| Output | Description |
|--------|-------------|
| **answer** | AI-generated answer |
| **source_urls** | Referenced source links |
| **optimized_prompt** | Optimized search query |

---

## 🔍 Choosing a search backend

**DuckDuckGo** uses `ddgs` directly. A verification page can look like an empty
result to the library. The node never automatically switches to a paid service.

To use SerpApi, set `SERPAPI_API_KEY` in the node's ignored `.env` file, restart
ComfyUI, reload the frontend and choose **search_backend** in **Live Search Settings**.
Leave the API Loader key for the model provider. Each enabled SerpApi search sends
the query to SerpApi and may use a credit, including when you rerun a workflow.

| Setting | Sources used for the answer |
|---|---|
| [SerpApi (DuckDuckGo Light)](https://serpapi.com/duckduckgo-light-api) | Organic web results. A good first choice for summaries. |
| [SerpApi (DuckDuckGo)](https://serpapi.com/duckduckgo-search-api) | Organic results from the regular search endpoint. |
| [SerpApi (DuckDuckGo Images)](https://serpapi.com/duckduckgo-images-api) | Pages hosting matching images. Uses text keywords and never uploads the input image to SerpApi. |
| **SerpApi (Google Lens + DuckDuckGo Light)** | TI2T runs a reverse image search followed by a text search. T2T runs Light only. |

#### Reverse image search in TI2T

1. Connect an IMAGE batch and select **TI2T**, **Web Search ON** and **SerpApi (Google Lens + DuckDuckGo Light)**. This can use **two search credits per run**. Only choose it for photos you are comfortable sharing.
2. The node sends a copy of **image 1 only** to the [SerpApi Image API](https://serpapi.com/image-api) and uses its temporary ID with [Google Lens](https://serpapi.com/google-lens-api). If needed the upload copy is resized and JPEG encoded to fit 500 KB. The model still receives the original resolution.
3. The model receives your question followed by Lens match titles and writes an English query for DuckDuckGo Light. This step runs even if `optimize_query` is off. A failed upload or Lens request stops the run. A successful lookup with no matches still allows text search.
4. The model sees both sets of sources and the original question. Lens titles are identification clues for the first image. Text results supply page excerpts or snippets. If only Lens returns usable evidence, the answer includes a warning. Check `optimized_prompt` for the actual text query.

Each search uses up to `num_results` unique sources. If extraction fails, the node uses the
search snippet when available. Images can try up to three extra pages from the
same response to replace inaccessible results. The order of `source_urls` matches
the numbers supplied to the model. The model can add background knowledge only
when very confident and is asked to label it as unverified by the search.
Confidence and citations are model judgments. Verify important claims against the original pages.
Only use a trusted proxy, since it controls the final connection to each page.

---

## ⚙️ Configuration (Optional)

For local users who don't want to paste their API key every time, there are two configuration methods:

### Method 1: Use .env File (Recommended) ⭐

1. Copy `.env.example` to `.env`
2. Edit `.env` and fill in your API keys:

```bash
OPENAI_API_KEY=sk-your-openai-key-here
DEEPSEEK_OFFICIAL_API_KEY=sk-your-deepseek-key-here
```

**Advantages**:
- ✅ Industry standard practice
- ✅ Automatically excluded by `.gitignore`, won't be accidentally committed
- ✅ More secure and professional

### Method 2: Use api_config.json

1. Rename `api_config_example.json` to `api_config.json`
2. Edit and fill in your API keys:

```json
{
    "openai_api_key": "sk-...",
    "deepseek (official)_api_key": "sk-..."
}
```

### API Key Priority

```
Node Input (Highest) > .env File > api_config.json (Lowest)
```

> Keep keys out of shared workflows. Only use trusted workflows and endpoints.

## 📄 License

Apache 2.0 License
