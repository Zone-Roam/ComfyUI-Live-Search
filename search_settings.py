"""
LiveSearch Settings Node
Handles search configuration separately from API and main logic
"""

DIRECT = "DuckDuckGo"
LENS = "SerpApi (Google Lens + DuckDuckGo Light)"
LIGHT = "SerpApi (DuckDuckGo Light)"
SERPAPI_ENGINES = {
    LIGHT: "duckduckgo_light",
    "SerpApi (DuckDuckGo)": "duckduckgo",
    "SerpApi (DuckDuckGo Images)": "duckduckgo_images",
}


class LiveSearch_Settings:
    """
    Search Settings Node
    Configures search behavior and optimization options
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "mode": (["T2T", "TI2T"], {"default": "T2T"}),
                "enable_web_search": ("BOOLEAN", {"default": True, "label_on": "Web Search ON", "label_off": "Web Search OFF"}),
                "num_results": ("INT", {"default": 3, "min": 1, "max": 10, "step": 1}),
                "output_language": (["中文", "English"], {"default": "中文"}),
                "optimize_query": ("BOOLEAN", {"default": True, "label_on": "Query Optimization ON", "label_off": "Query Optimization OFF"}),
            },
            "optional": {
                "proxy": ("STRING", {"default": "", "placeholder": "http://127.0.0.1:7890 (Optional)"}),
                "search_backend": ([DIRECT, *SERPAPI_ENGINES, LENS], {
                    "default": DIRECT,
                    "tooltip": "SerpApi searches may use credits. With web enabled in TI2T, Google Lens "
                               "uploads the first image to SerpApi, then the model writes a DuckDuckGo "
                               "Light query (two searches, always optimized). T2T uses Light only. "
                               "Other backends use keywords only.",
                }),
            }
        }

    RETURN_TYPES = ("SEARCH_SETTINGS",)
    RETURN_NAMES = ("search_settings",)
    FUNCTION = "load_settings"
    CATEGORY = "LiveSearch"

    def load_settings(self, mode, enable_web_search, num_results, output_language, optimize_query,
                      proxy="", search_backend=DIRECT):
        """
        Load search settings
        Returns a settings dict that can be passed to the search agent
        """
        normalized_mode = mode if mode in ("T2T", "TI2T") else "T2T"

        search_settings = {
            "mode": normalized_mode,
            "enable_web_search": enable_web_search,
            "num_results": num_results,
            "output_language": output_language,
            "optimize_query": optimize_query,
            "proxy": proxy.strip() if proxy else None,
            "search_backend": search_backend,
        }

        return (search_settings,)

NODE_CLASS_MAPPINGS = {
    "LiveSearch_Settings": LiveSearch_Settings
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "LiveSearch_Settings": "⚙️ Live Search Settings"
}

