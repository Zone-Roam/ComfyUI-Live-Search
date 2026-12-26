<div align="center">

# 🌐 Live Search - ComfyUI 实时联网搜索节点

**让你的 ComfyUI 接入互联网 | 搜索、抓取、总结一站式解决**

[![License](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.8%2B-green)](https://www.python.org/)
[![LLM](https://img.shields.io/badge/LLM-8%2B_Providers-orange)](https://github.com/Zone-Roam/ComfyUI-Live-Search)

**🔥 热门场景**: 实时天气 · 新闻摘要 · 事实查询 · 产品评测 · 网页抓取 · GPS坐标转换

**🤖 支持模型**: GPT-5.1 · DeepSeek-V3 · Gemini 3 Pro · Claude 4.5 · Qwen3 · Doubao · Llama 4 · Ollama

[中文文档](README_CN.md) | [English](README.md)

</div>

---

## 📖 为什么选择 Live Search?

**ComfyUI Live Search** 让你的工作流直接访问互联网！这是一个功能强大的**联网搜索节点**，支持：

✅ **实时搜索**: DuckDuckGo 搜索引擎，稳定可靠  
✅ **智能总结**: AI 自动阅读网页并提取关键信息  
✅ **多模型支持**: GPT-5.1、DeepSeek-V3、Gemini 3 Pro、Claude 4.5、Qwen3 等 8+ LLM 提供商  
✅ **模块化架构**: API 配置、搜索设置、执行逻辑分离，灵活复用  
✅ **国内友好**: 完美支持国产大模型（通义千问/Qwen、豆包/Doubao、DeepSeek）

**典型应用场景**:
- 🌤️ 查询实时天气生成对应场景图
- 📰 获取最新新闻并生成相关内容
- 🔍 事实核查和信息验证
- 🛍️ 产品信息查询和评测总结
- 📍 GPS 坐标转地名（如 "40.00023, 116.27808" → "北京海淀区"）
- 💬 纯 LLM 对话（关闭联网搜索，直接 AI 对话）
- 🌐 任何需要联网信息的创意工作流

## 🏗️ 新版架构设计

**参考 [comfyui_LLM_party](https://github.com/heshengtao/comfyui_LLM_party) 的优秀设计**，我们采用了**模块化分层架构**：

### 📊 节点组合

```
🔑 API Loader → ⚙️ Settings → 🌐 Search Agent → 输出结果
```

| 节点 | 功能 | 输出 |
|------|------|------|
| **🔑 Live Search API Loader** | API 配置和模型选择 | MODEL_CONFIG |
| **⚙️ Live Search Settings** | 搜索参数配置 | SEARCH_SETTINGS |
| **🌐 Live Search Agent** | 主搜索逻辑 | answer, source_urls, optimized_prompt |

### ✅ 新架构优势

- **模块化设计**：配置与逻辑分离，更易维护
- **可复用性**：一个 API Loader 可连接多个 Agent
- **灵活性**：不同场景使用不同的 Settings 组合
- **专业性**：符合大型项目的最佳实践

### 🔄 向后兼容

- 本包注册三个节点。已有三节点工作流默认直接使用 DuckDuckGo。

---

## ✨ 核心特性

- **🔍 DuckDuckGo 搜索引擎**  
  默认免 API Key，也可选择通过 SerpApi 查询。
  
- **🧠 文本 + 视觉模型一网打尽**  
  - **OpenAI**: GPT-5.x、GPT-4.1 系列、GPT-4o（已全面接入 TI2T）  
  - **硅基流动**: DeepSeek、Qwen3/Qwen2.5 VL、GLM-4.5V、Qwen3-Omni……单一供应商覆盖 70+ VLM  
  - **DeepSeek 官方/阿里/火山**、**Gemini (OpenAI-Format)**、**Anthropic Claude**、**Qwen (阿里云)**、**Grok**、**Doubao**、**Ollama 本地**  

- **🖼️ 双模式管线（T2T & TI2T）**  
  - **T2T**：文本搜索和总结，Ollama 也会收到已连接的图片。
  - **TI2T**：文本 + 图片输入，走 Vision-Language 流程，可做图片反推、地标识别、截图理解  
  - TI2T 支持 **双阶段搜索**（VLM 生成搜索词 → 搜索 → VLM 最终回答），包括支持视觉的 Ollama 模型。

- **🌦️ 专业级工具链**  
  - **Open-Meteo** 精准注入实时天气/时间（有坐标即可）  
  - **geopy + Nominatim** 自动把经纬度反查城市名称  
  - **Query Optimization (`optimize_query`)**：LLM 将自然语言提示转为高命中英文关键词，但回答仍按设定语言输出  
  - 提示模型区分图像观察和网页证据，并按编号引用来源。

- **🈚 输出语言可控**  
  只保留 **中文 / English** 两种模式，系统 prompt 保证 LLM/VLM 双通道都严格遵守。

- **🔐 云环境友好**  
  建议在服务器端通过 `.env` 或 `api_config.json` 配置密钥。节点输入值可能保存在工作流和图片元数据中。

## 🧠 T2T 与 TI2T 模式对比

| 模式 | 输入 | 模型槽位 | 流程 | 典型场景 |
|------|------|-----------|------|----------|
| **T2T（Text → Text）** | Prompt，Ollama 可选图片 | `t2t_model` | DuckDuckGo 搜索 → 抓取可信站点 → 注入 Open-Meteo & geopy 信息 → LLM 总结 | 实时天气、新闻、事实核查、只想纯 LLM 聊天（可关搜索）。 |
| **TI2T（Text+Image → Text）** | Prompt + ComfyUI IMAGE 张量 | `ti2t_model` | 图像编码 → VLM 生成搜索词 → 搜索 → VLM 最终回答（融合图像+搜索） | 图片反推、地标识别、截图理解、视觉 + 实时信息混合任务。 |

**实现要点**
- API Loader 提供 **独立的 `t2t_model` / `ti2t_model` 下拉菜单**，Agent 会根据 Settings.mode 自动选择。
- Ollama 在每次调用时都会按顺序收到整批图片，包括 T2T 和关闭联网搜索时。连接图片后请确保当前模型支持视觉。其他提供商仍仅在 TI2T 中接收首张图片。
- Ollama 的上下文由服务器设置。`max_tokens` 控制每次生成的输出上限。每次调用独立计算上下文，需为图片、提示词、网页内容、推理和回答留出空间。
- 两种模式共用统一的 **`MODEL_CONFIG`** 输出，旧版工作流无需重建。

#### OpenAI GPT-5.x 使用提示
- GPT-5.1 家族需要具备 GPT-5 权限的 OpenAI 账号（Pro / Team / Enterprise 等）。若 API 返回 403/404，请先确认账号额度。
- 选择 `gpt-5.*` 时会自动切换到 **Responses API**，无需更改 base_url，只需在 API Loader 中选择 `gpt-5.1`、`gpt-5.1-mini`、`gpt-5`、`gpt-5-mini` 或 `gpt-5-pro`。
- 节点会自动把 `max_tokens` 映射为 `max_output_tokens`，界面设置保持不变。
- TI2T（图文输入）已验证支持 `gpt-5.1`、`gpt-5.1-mini`、`gpt-5`、`gpt-5-mini`、`gpt-5-pro`，旧版 GPT-4 系列仍可兼容。

## 🚀 安装说明

### 方法一：通过 ComfyUI Manager 安装（推荐）

1. 在 ComfyUI 中打开 **Manager** 面板
2. 点击 **Install Custom Nodes**
3. 搜索 `Live Search`
4. 点击 **Install** 并重启 ComfyUI

### 方法二：Git 克隆

进入你的 ComfyUI `custom_nodes` 目录并运行：

```bash
git clone https://github.com/Zone-Roam/ComfyUI-Live-Search.git
cd ComfyUI-Live-Search

# 如果使用 Portable 版本的 ComfyUI（推荐）
..\..\..\python_embeded\python.exe -m pip install -r requirements.txt

# 如果使用系统 Python 或虚拟环境
pip install -r requirements.txt
```

然后重启 ComfyUI。

### 方法三：手动安装

1. 下载本项目的 ZIP 压缩包
2. 解压到 `ComfyUI/custom_nodes/ComfyUI-Live-Search`
3. 参考方法二安装依赖
4. 重启 ComfyUI

## 🛠️ 使用指南

### 📸 截图展示

| 截图 | 场景说明 |
|------|----------|
| ![TI2T 地标侦探](images/ScreenShot_2025-11-26_031749_809.png) | **TI2T + 联网**：上传埃菲尔铁塔照片，提示“这里是什么地方？告诉我这个地方现在的时间和天气”，VLM 生成 `current local time weather Eiffel Tower Paris France`，DuckDuckGo 获取权威站点并输出中文天气。 |
| ![TI2T 卡通识别](images/ScreenShot_2025-11-26_023515_251.png) | **TI2T + 纯视觉**：上传皮卡丘图片，提问“这个东西是什么？”，在关闭 Web Search 的情况下由 VLM 直接描述颜色、特征、作品来源。 |
| ![T2T 坐标天气](images/ScreenShot_2025-11-26_184426_283.png) | **T2T + 坐标查询**：纯文本输入“Please help me find the current time and weather for coordinates 40.000236...”，开启 Web Search 后抓取海淀区实时天气并输出中文摘要。 |

> 建议根据需要切换 Settings（模式、语言、代理）与不同 Provider，快速复刻或录制自己的演示流程。

---

### 模块化节点配置（推荐）⭐

#### **🔑 Live Search API Loader**

配置 LLM API 和模型参数。

选择 **Ollama (Local)**，留空 `base_url` 使用本机服务。
若工作流只填写了 `127.0.0.1:11434`，请清空该字段或填写完整的 `http://127.0.0.1:11434`。
服务器通过 `/api/tags` 发现模型，
通过 `/api/show` 查询能力。T2T 列出支持文本生成的模型，TI2T 还需支持视觉。
纯嵌入模型不会出现在两个菜单中。点击刷新可重新发现模型，右键可手动输入标签。
已保存的标签会保留。若当前模式与已知模型能力不兼容，节点会在搜索前提示错误。
要更换发现服务，在 `.env` 中设置 `LIVE_SEARCH_OLLAMA_URL` 并重启 ComfyUI。
工作流中的地址仅用于推理。兼容以 `/v1` 结尾的旧地址。搜索代理不用于 Ollama。

| 参数 | 说明 |
|------|------|
| **provider** | 选择提供商：OpenAI、硅基流动、DeepSeek、Gemini、Anthropic、Qwen、Doubao、Ollama 等 |
| **t2t_model** | 文本模型（T2T 模式使用） |
| **ti2t_model** | 视觉模型（TI2T 模式使用，无可用模型时会显示占位提示） |
| **api_key** | API密钥（可选，支持 .env） |
| **base_url** | API地址（可选，默认使用标准地址） |
| **temperature** | 温度参数 (0.0-2.0) |
| **max_tokens** | 最大输出长度 |
| **timeout** | 请求超时时间 |

#### **⚙️ Live Search Settings**

配置搜索行为。

| 参数 | 说明 |
|------|------|
| **mode** | `T2T`（文本）或 `TI2T`（文本+图像）。TI2T 需连接 IMAGE 输入。 |
| **enable_web_search** | 启用/禁用联网搜索（关闭 = 作为纯 LLM 使用） |
| **num_results** | 搜索结果数量 (1-10) |
| **output_language** | 输出语言：`中文` 或 `English` |
| **optimize_query** | LLM 搜索词优化（更利于英文搜索结果召回） |
| **proxy** | 代理地址（可选） |
| **search_backend** | 默认直接使用 DuckDuckGo。也可选择 SerpApi 的 DuckDuckGo Light、常规、图片搜索或 Google Lens + DuckDuckGo Light。 |

#### **🌐 Live Search Agent**

主搜索节点，连接上述两个节点。

| 输入 | 类型 | 说明 |
|------|------|------|
| **prompt** | STRING | 你的问题 |
| **model_config** | MODEL_CONFIG | 来自 API Loader |
| **search_settings** | SEARCH_SETTINGS | 来自 Settings |
| （可选）**image** | IMAGE | 当 `mode = TI2T` 时必须连接，支持任何 ComfyUI 图像张量 |
| （可选）**role** | STRING | 自定义系统提示，注入在默认规则前 |

| 输出 | 说明 |
|------|------|
| **answer** | AI 生成的答案 |
| **source_urls** | 引用来源链接 |
| **optimized_prompt** | 优化后的搜索词 |

---

## 🔍 选择搜索服务

直接搜索遇到验证页面时可能没有结果，节点不会自动切换到付费服务。
如需使用 SerpApi，请在节点的 `.env` 文件中设置 `SERPAPI_API_KEY`，重启 ComfyUI 并刷新页面，
再在 Settings 中选择对应的 `search_backend`。每次搜索会将查询词发送给 SerpApi，可能消耗额度。
Light 和常规搜索使用自然搜索结果，Images 根据文字关键词查找图片所在的网页，不会上传原图。
网页提取失败时会使用可用的搜索摘要。图片搜索可从同一批结果中再尝试最多三个网页。
模型可以补充非常有把握的背景知识，并须标明未经本次搜索验证。重要信息请对照原文核实。
请仅使用可信代理。

**以图搜图**：选择 TI2T、开启联网并设置 `SerpApi (Google Lens + DuckDuckGo Light)`，每次运行可能消耗两次搜索额度。
仅首张图片的副本会上传至 [SerpApi](https://serpapi.com/image-api) 并交给 [Google Lens](https://serpapi.com/google-lens-api)。
必要时会缩放副本并转成 JPEG 以满足 500 KB 限制。请仅使用允许对外分享的图片。
模型结合原始问题和视觉匹配标题生成文字搜索词，再结合两组来源作答。每组最多使用 `num_results` 条来源。
上传或 Lens 请求失败时停止。没有匹配时仍可继续文字搜索。T2T 仅使用 Light。
关闭联网搜索后仅访问模型提供方。关闭查询优化时会发送原始问题，但双阶段以图搜图始终生成搜索词。
若查询优化失败，节点会在文字搜索前停止。联网时坐标还可能发送至 Nominatim 和 Open-Meteo。

---

## ⚙️ 高级配置（可选）

如果你是在本地电脑使用，不想每次都复制粘贴 API Key，有两种配置方式：

### 方式一：使用 .env 文件（推荐）⭐

1. 将 `.env.example` 复制为 `.env`
2. 编辑 `.env` 文件并填入你的 API keys：

```bash
OPENAI_API_KEY=sk-your-openai-key-here
DEEPSEEK_OFFICIAL_API_KEY=sk-your-deepseek-key-here
```

**优势**：
- ✅ 符合业界标准实践
- ✅ 自动被 `.gitignore` 排除，不会意外提交到 Git
- ✅ 更安全，更专业

### 方式二：使用 api_config.json

1. 将 `api_config_example.json` 重命名为 `api_config.json`
2. 编辑并填入你的 API keys：

```json
{
    "openai_api_key": "sk-...",
    "deepseek (official)_api_key": "sk-..."
}
```

### API Key 优先级

```
节点输入框 (最高) > .env 文件 > api_config.json (最低)
```

> 请勿在共享工作流中保存密钥。仅使用可信的工作流和服务地址。

## 📄 许可证

Apache 2.0 License

