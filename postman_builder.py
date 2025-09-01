import json
import uuid
from urllib.parse import urlparse, parse_qsl, urlencode

class PostmanCollectionBuilder:
    """A class to programmatically build a Postman collection.json file (v2.1.0)."""
    def __init__(self, collection_name: str, description: str = ""):
        self.collection = {
            "info": {"_postman_id": str(uuid.uuid4()), "name": collection_name, "description": description, "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
            "item": []
        }

    def _convert_dict_to_key_value_list(self, data_dict: dict) -> list:
        if not data_dict: return []
        return [{"key": k, "value": str(v)} for k, v in data_dict.items()]

    def _parse_url(self, url_string: str, params_dict: dict = None) -> dict:
        parsed = urlparse(url_string)
        query_list = [{"key": k, "value": v} for k, v in parse_qsl(parsed.query)]
        if params_dict:
            query_list.extend([{"key": k, "value": str(v)} for k, v in params_dict.items()])
        
        # Recalculate the raw URL to include the new params
        raw_url_base = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        query_string = urlencode([(q['key'], q['value']) for q in query_list])
        raw_url = f"{raw_url_base}?{query_string}" if query_string else raw_url_base

        return {
            "raw": raw_url,
            "protocol": parsed.scheme,
            "host": parsed.netloc.split('.'),
            "path": [p for p in parsed.path.split('/') if p],
            "query": query_list
        }

    def add_folder(self, folder_name: str, description: str = "") -> dict:
        folder = {"name": folder_name, "description": description, "item": []}
        self.collection["item"].append(folder)
        return folder

    def add_request(self, config: dict, parent_folder: dict):
        if 'name' not in config or 'url' not in config:
            raise ValueError("Request configuration must include 'name' and 'url'.")

        parsed_url = self._parse_url(config.get("url"), config.get("params"))
        
        request_item = {
            "name": config.get("name"),
            "request": {
                "method": config.get("method", "GET").upper(),
                "header": self._convert_dict_to_key_value_list(config.get("headers")),
                "body": {"mode": "raw", "raw": config.get("body", ""), "options": {"raw": {"language": "json"}}} if config.get("body") is not None else None,
                "url": parsed_url,
                "description": config.get("description", "")
            },
            "response": [],
            # Adds a generic status code test
            "event": [{
                "listen": "test",
                "script": { "exec": config.get("test_script", "").split('\n'), "type": "text/javascript" }
            }] if config.get("test_script") else []
        }

        # Remove the body if not applicable
        if request_item["request"]["body"] is None:
            del request_item["request"]["body"]

        parent_folder["item"].append(request_item)

    def save(self, filename: str):
        if not filename.lower().endswith('.json'):
            filename += '.json'
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.collection, f, indent=4, ensure_ascii=False)
        print(f"\n✅ Test collection '{filename}' saved successfully!")