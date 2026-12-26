import json
import logging
import os
import re

logger = logging.getLogger(__name__)

try:
    from dotenv import dotenv_values
except ImportError:
    dotenv_values = None


class ConfigManager:
    def __init__(self):
        root = os.path.dirname(os.path.realpath(__file__))
        self.config_path = os.path.join(root, "api_config.json")
        # Keep this node's file-based credentials out of the shared ComfyUI environment.
        self.settings = dotenv_values(os.path.join(root, ".env"), encoding="utf-8-sig") if dotenv_values else {}

    def get_setting(self, name):
        return (os.getenv(name, self.settings.get(name)) or "").strip()

    def get_config(self):
        try:
            if not os.path.exists(self.config_path):
                return {}
            with open(self.config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except (OSError, ValueError) as e:
            logger.warning("Could not load Live Search configuration (%s)", type(e).__name__)
            return {}

    def save_config(self, config):
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
            return True
        except (OSError, ValueError, TypeError) as e:
            logger.warning("Could not save Live Search configuration (%s)", type(e).__name__)
            return False

    def get_api_key(self, provider_name, node_input_key=None):
        """
        Helper to get API key with priority:
        1. Node input (highest priority)
        2. Environment variable (.env file)
        3. Config file (api_config.json)
        """
        # 1. Check if provided directly in node input
        if node_input_key and isinstance(node_input_key, str) and node_input_key.strip():
            return node_input_key.strip()

        # 2. Check environment variable
        env_key_name = f"{provider_name.upper().replace(' ', '_').replace('(', '').replace(')', '')}_API_KEY"
        env_value = self.get_setting(env_key_name) or self.get_setting(re.sub("[^A-Z0-9_]", "", env_key_name))
        if env_value:
            return env_value

        # 3. Check config file
        config = self.get_config()
        key_name = f"{provider_name.lower()}_api_key"
        stored = config.get(key_name, "")
        return stored.strip() if isinstance(stored, str) else ""

