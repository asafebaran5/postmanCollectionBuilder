import json
import copy
from postman_builder import PostmanCollectionBuilder
from curl_parser import CurlParser

LONG_STRING_LENGTH = 256

# Scripts SCRIPT_BODY_HEADER e SCRIPT_PARAMS
SCRIPT_BODY_HEADER = """
var resbody = JSON.parse(responseBody);
var statusCode = 400;
var messageError = ""; // Customize esta mensagem

pm.test("Status code is " + statusCode, function () { pm.response.to.have.status(statusCode); });
pm.test("Validate error message", function () { pm.expect(resbody.message).to.be.contains(messageError); });
""".strip()

SCRIPT_PARAMS = """
var resbody = JSON.parse(responseBody);
var statusCode = 400;
var messageError = ""; // Customize esta mensagem

pm.test("Status code is " + statusCode, function () { pm.response.to.have.status(statusCode); });
pm.test("Validate error message", function () { pm.expect(resbody.message).to.be.contains(messageError); });
pm.test("Validate error message", function () { pm.expect(resbody).to.be.not.empty; });
""".strip()


class TestGenerator:
    """Generates a complete test suite from a base request."""

    def _build_request_version(self, source_obj, use_key: str):
        """
        Recursively builds a request version, pulling 'var' or 'example'
        from the parsed object.
        """
        if isinstance(source_obj, dict):
            if "var" in source_obj and "example" in source_obj:
                return source_obj[use_key]
            return {k: self._build_request_version(v, use_key) for k, v in source_obj.items()}
        
        if isinstance(source_obj, list):
            return [self._build_request_version(item, use_key) for item in source_obj]

        return source_obj

    def __init__(self, curl_command: str, collection_name: str):
        print("⚙️  Parsing cURL command...")
        self.parser = CurlParser()
        self.parsed_request = self.parser.parse(curl_command)
        
        # self.base_request agora é a versão com {{variáveis}}
        self.base_request = self._build_request_version(self.parsed_request, use_key='var')
        
        # self.example_data é a versão com os valores de exemplo (para sabermos os tipos)
        self.example_data = self._build_request_version(self.parsed_request, use_key='example')
        
        path = self.base_request.get('path', '/')
        self.endpoint_name = path.strip('/').split('/')[-1] or 'root'

        self.builder = PostmanCollectionBuilder(collection_name, "Automatically generated robustness test collection.")
        self.tc_counter = 1
        self.large_number = 99999999999999999999

    def _create_long_string(self, original_value: str) -> str:
        """Creates a long string for testing based on the original value."""
        original_value = str(original_value)
        if not original_value:
            return "a" * LONG_STRING_LENGTH
        
        last_char = original_value[-1]
        padding_length = LONG_STRING_LENGTH - len(original_value)
        
        if padding_length <= 0:
            return original_value + last_char
            
        return original_value + (last_char * padding_length)

    def _get_test_case_name(self, field: str, test_type: str) -> str:
        """Creates a standardized name for the Test Case."""
        name = f"TC{self.tc_counter:03d} - {field} - {test_type} - {self.base_request['method']} {self.endpoint_name}"
        self.tc_counter += 1
        return name

    def _add_test_request(self, folder, name, request_body_override=None, headers_override=None, params_override=None, test_script=""):
        """Adds a new test request to the collection."""
        config = copy.deepcopy(self.base_request)
        config['name'] = name
        config['test_script'] = test_script

        if request_body_override is not None:
            if isinstance(request_body_override, (dict, list)):
                config['body'] = json.dumps(request_body_override, indent=2)
            else:
                config['body'] = request_body_override
        elif isinstance(config.get('body'), (dict, list)):
            config['body'] = json.dumps(config['body'], indent=2)

        if headers_override is not None:
            config['headers'] = headers_override
        
        if params_override is not None:
            config['params'] = params_override

        self.builder.add_request(config, parent_folder=folder)

    def run(self):
        """Orchestrates the generation of all tests."""
        print("🚀 Generating test suite...")
        self._generate_operation_flow()
        self._generate_headers_tests()
        self._generate_body_tests()
        self._generate_params_tests()
        self._generate_product_tests()
        
        print(f"✅ {self.tc_counter - 1} test cases generated.")
        return self.builder

    def _generate_operation_flow(self):
        """Generates the operation flow test (Happy Path)."""
        folder = self.builder.add_folder("Operation Flow")
        status_map = {"POST": 201, "PUT": 200, "PATCH": 200, "DELETE": 204}
        success_code = status_map.get(self.example_data['method'], 200)
        
        test_script = f"pm.test(\"Status code is {success_code}\", function () {{ pm.response.to.have.status({success_code}); }});"
        
        config = copy.deepcopy(self.base_request)
        config['name'] = f"Happy Path - {self.base_request['method']} {self.endpoint_name}"
        config['test_script'] = test_script
        
        if isinstance(config.get('body'), (dict, list)):
            config['body'] = json.dumps(config['body'], indent=2)

        self.builder.add_request(config, parent_folder=folder)
        
    def _generate_headers_tests(self):
        """Generates robustness tests for Headers."""
        if not self.example_data.get('headers'): return
        folder = self.builder.add_folder("Headers Tests")

        if 'Authorization' in self.example_data['headers']:
            headers = self.base_request['headers'].copy(); del headers['Authorization']
            self._add_test_request(folder, self._get_test_case_name("Authorization", "Missing"), headers_override=headers, test_script=SCRIPT_BODY_HEADER)
            headers = self.base_request['headers'].copy(); headers['Authorization'] = ""
            self._add_test_request(folder, self._get_test_case_name("Authorization", "Empty"), headers_override=headers, test_script=SCRIPT_BODY_HEADER)
            headers = self.base_request['headers'].copy(); headers['Authorization'] = "Bearer token.invalid.123"
            self._add_test_request(folder, self._get_test_case_name("Authorization", "Invalid"), headers_override=headers, test_script=SCRIPT_BODY_HEADER)
            headers = self.base_request['headers'].copy(); headers['Authorization'] = "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiZXhwIjoxNTE2MjM5MDIyfQ.crG3V52v9xU1iUIXTr-f_a7_g1aAbeww2Q_m2aVUXwA"
            self._add_test_request(folder, self._get_test_case_name("Authorization", "Expired (simulated)"), headers_override=headers, test_script=SCRIPT_BODY_HEADER)

        if 'Content-Type' in self.example_data['headers']:
            headers = self.base_request['headers'].copy(); headers['Content-Type'] = 'application/xml'
            self._add_test_request(folder, self._get_test_case_name("Content-Type", "Different"), headers_override=headers, test_script=SCRIPT_BODY_HEADER)
            headers = self.base_request['headers'].copy(); del headers['Content-Type']
            self._add_test_request(folder, self._get_test_case_name("Content-Type", "Missing"), headers_override=headers, test_script=SCRIPT_BODY_HEADER)
            headers = self.base_request['headers'].copy(); headers['Content-Type'] = ""
            self._add_test_request(folder, self._get_test_case_name("Content-Type", "Empty"), headers_override=headers, test_script=SCRIPT_BODY_HEADER)
            headers = self.base_request['headers'].copy(); headers['Content-Type'] = 'applicationnaiuiuey82/plain3214'
            self._add_test_request(folder, self._get_test_case_name("Content-Type", "Invalid"), headers_override=headers, test_script=SCRIPT_BODY_HEADER)


    def _generate_body_tests(self):
        """Generates robustness tests for the Body."""
        if not isinstance(self.example_data.get('body'), dict): return
        folder = self.builder.add_folder("Body Tests")
        self._traverse_and_generate_body_tests([], self.example_data['body'], folder)
    
    def _traverse_and_generate_body_tests(self, path, current_obj, folder):
        """Recursive function to generate tests for each body field."""
        if not isinstance(current_obj, dict): return

        for key, value in current_obj.items():
            current_path = path + [key]
            field_name = ".".join(current_path)

            new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, ""); self._add_test_request(folder, self._get_test_case_name(field_name, "Empty"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)
            new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, None); self._add_test_request(folder, self._get_test_case_name(field_name, "Null"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)
            new_body = copy.deepcopy(self.base_request['body']); _del_nested_value(new_body, current_path); self._add_test_request(folder, self._get_test_case_name(field_name, "Missing"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)

            if isinstance(value, str):
                new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, 12345); self._add_test_request(folder, self._get_test_case_name(field_name, "Invalid Type (number)"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)
                long_string = self._create_long_string(value)
                new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, long_string); self._add_test_request(folder, self._get_test_case_name(field_name, "Size > 255"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)

            elif isinstance(value, (int, float)):
                new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, "abc"); self._add_test_request(folder, self._get_test_case_name(field_name, "Invalid Type (string)"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)
                new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, self.large_number); self._add_test_request(folder, self._get_test_case_name(field_name, "Very Large Number"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)
                long_string_number = self._create_long_string(str(value))
                new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, long_string_number); self._add_test_request(folder, self._get_test_case_name(field_name, "Size > 255"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)
            
            elif isinstance(value, bool):
                opposite_value = not value
                new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, opposite_value); self._add_test_request(folder, self._get_test_case_name(field_name, "Opposite Value"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)
                new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, "not_a_boolean"); self._add_test_request(folder, self._get_test_case_name(field_name, "Invalid Type (string)"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)

            elif isinstance(value, list):
                new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, []); self._add_test_request(folder, self._get_test_case_name(field_name, "Empty Array"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)
                new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, [None]); self._add_test_request(folder, self._get_test_case_name(field_name, "Array with Null Item"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)

            elif isinstance(value, dict):
                 new_body = copy.deepcopy(self.base_request['body']); _set_nested_value(new_body, current_path, {}); self._add_test_request(folder, self._get_test_case_name(field_name, "Empty Object"), request_body_override=new_body, test_script=SCRIPT_BODY_HEADER)
                 self._traverse_and_generate_body_tests(current_path, value, folder)

    def _generate_params_tests(self):
        """Generates robustness tests for URL Parameters."""
        if not self.example_data.get('params'): return
        folder = self.builder.add_folder("Params Tests")

        for key, value in self.example_data['params'].items():
            params = self.base_request['params'].copy(); params[key] = ""; self._add_test_request(folder, self._get_test_case_name(key, "Empty"), params_override=params, test_script=SCRIPT_PARAMS)
            params = self.base_request['params'].copy(); params[key] = "null"; self._add_test_request(folder, self._get_test_case_name(key, "Null"), params_override=params, test_script=SCRIPT_PARAMS)
            params = self.base_request['params'].copy(); del params[key]; self._add_test_request(folder, self._get_test_case_name(key, "Missing"), params_override=params, test_script=SCRIPT_PARAMS)
            
            params = self.base_request['params'].copy(); params[key] = "abc" if str(value).isnumeric() else "123"; self._add_test_request(folder, self._get_test_case_name(key, "Invalid Type"), params_override=params, test_script=SCRIPT_PARAMS)
            
            long_string = self._create_long_string(value)
            params = self.base_request['params'].copy(); params[key] = long_string; self._add_test_request(folder, self._get_test_case_name(key, "Size > 255"), params_override=params, test_script=SCRIPT_PARAMS)

    def _generate_product_tests(self):
        """Generates a sample Product Test folder."""
        folder = self.builder.add_folder("Product Tests")
        
        request_name = f"PTC001 - Sample Product Test - {self.endpoint_name}"
        test_script = "pm.test(\"Test case not yet implemented\", function () { });"
        
        self._add_test_request(folder, request_name, test_script=test_script)


# Utility functions
def _set_nested_value(d, path, value):
    for key in path[:-1]:
        d = d[key]
    d[path[-1]] = value

def _del_nested_value(d, path):
    for key in path[:-1]:
        d = d[key]
    del d[path[-1]]