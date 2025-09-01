import shlex
import json
from urllib.parse import urlparse, parse_qsl

class CurlParser:
    """Parses a cURL command and returns it as a Python dictionary."""
    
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
                try:
                    base_request['body'] = json.loads(tokens[i+1])
                except json.JSONDecodeError:
                    base_request['body'] = tokens[i+1]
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
            
        return base_request