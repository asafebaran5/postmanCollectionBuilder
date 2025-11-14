import shlex
import json
import re
from urllib.parse import urlparse, parse_qsl

# RegEx to find this syntax {{var>>exemple}}
VAR_REGEX = re.compile(r'^\s*\{\{([a-zA-Z0-9_]+)>>([^}]+)\}\}\s*$')

class CurlParser:
    """Parses a cURL command and returns it as a Python dictionary."""

    def _attempt_type_cast(self, value: str):
        """Converts 'true'/'false' to bool, numbers to int/float."""
        val_lower = value.lower()
        if val_lower == 'true':
            return True
        if val_lower == 'false':
            return False
        try:
            return int(value)
        except ValueError:
            try:
                return float(value)
            except ValueError:
                return value

    def _process_value(self, value):
        """Checks if a value matches the new syntax and splits it."""
        if not isinstance(value, str):
            return value

        match = VAR_REGEX.match(value)
        if match:
            var_name = match.group(1)
            example_value = match.group(2)
            
            return {
                "var": f"{{{{{var_name}}}}}",
                "example": self._attempt_type_cast(example_value)
            }
        return value
    
    def _recursive_process(self, obj):
        """Recursively applies _process_value to the request dict."""
        if isinstance(obj, dict):
            return {k: self._recursive_process(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self._recursive_process(item) for item in obj]
        
        return self._process_value(obj)

    def parse(self, curl_command: str) -> dict:
        tokens = shlex.split(curl_command)
        
        base_request = {
            "method": "GET",
            "url": None,
            "path": None,
            "headers": {},
            "body": None,
            "params": {}
        }

        if tokens and tokens[0].lower() == 'curl':
            tokens = tokens[1:]

        i = 0
        while i < len(tokens):
            token = tokens[i]
            
            if token in ('-X', '--request'):
                base_request['method'] = tokens[i+1].upper()
                i += 1
            elif token in ('-H', '--header'):
                try:
                    key, value = tokens[i+1].split(':', 1)
                    base_request['headers'][key.strip()] = value.strip()
                except ValueError:
                    print(f"⚠️  Warning: Malformed header ignored: {tokens[i+1]}")
                i += 1
            elif token in ('-d', '--data', '--data-raw'):
                data = tokens[i+1]
                # The user MUST use quotes in the {{var>>example}} syntax inside a body.
                # Ex: '{"id": "{{id>>123}}", "active": "{{isActive>>true}}"}'
                try:
                    base_request['body'] = json.loads(data)
                except json.JSONDecodeError:
                    base_request['body'] = data
                if base_request['method'] == 'GET':
                    base_request['method'] = 'POST'
                i += 1
            elif not token.startswith('-'):
                if base_request['url'] is None:
                    parsed_url = urlparse(token)
                    base_request['url'] = f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}"
                    base_request['path'] = parsed_url.path
                    base_request['params'] = dict(parse_qsl(parsed_url.query))
            i += 1

        if not base_request['url']:
            raise ValueError("Could not find a URL in the cURL command.")
    
        print("⚙️  Parsing special variable syntax {{var>>example}}...")
        base_request['params'] = self._recursive_process(base_request['params'])
        base_request['headers'] = self._recursive_process(base_request['headers'])
        base_request['body'] = self._recursive_process(base_request['body'])
            
        return base_request