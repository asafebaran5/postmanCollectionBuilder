# Postman Test Collection Generator

[Leia em Português (Read in Portuguese)](README-PT.md)

This project is a command-line interface (CLI) tool developed in Python that automates the creation of robustness test collections in Postman. Based on a cURL command, the tool generates a complete test structure, covering success scenarios, as well as failures in headers, body, and URL parameters.

## ✨ Features

* **cURL Parsing**: Interprets complex cURL commands, including multi-line ones.
* **Automatic Test Generation**: Automatically creates a robustness test suite.
* **Organized Structure**: Organizes tests into distinct folders for easy navigation: `Operation Flow`, `Headers Tests`, `Body Tests`, and `Params Tests`.
* **Wide Test Coverage**: Generates tests for various scenarios, such as empty, null, and missing fields, invalid data types (strings, numbers, and **booleans**), and oversized values.
* **Dynamic Variable Parsing**: Supports a `{{var>>example}}` syntax to use Postman variables in the "Happy Path" while using the example value for generating robustness tests.
* **Batch Processing**: Allows you to input multiple cURL commands in a single session.
* **Custom Output**: Saves the generated collections to a user-specified directory.
* **Input Validation**: Checks if the provided input is a valid cURL command and gracefully ignores malformed headers to prevent crashes.

## 🚀 How It Works

The tool generates a Postman collection with the following structure:

### Variable Handling with Examples

To generate robust tests for fields that use Postman environment variables, the tool supports a special syntax: `{{variableName>>exampleValue}}`.

This allows the generator to understand the *data type* of the variable.

* **How it works:**
    * The "Happy Path" request will use the actual variable name (e.g., `{{documentNumber}}`).
    * All robustness tests (Invalid Type, Size, Null, etc.) will use the `exampleValue` (e.g., `12345678900`) to correctly generate tests.
* **Where to use it:** This syntax works in the URL, query parameters, headers, and the request body.

> **Important JSON Body Rule:**
> When using this syntax inside a JSON body (`--data`), you **must** enclose it in quotes (`"..."`) for the parser to work, even if the example is a number or boolean. The tool will automatically convert the type.
>
> **Example `curl --data`:**
> ```json
> {
>     "username": "{{user>>john_doe}}",
>     "age": "{{userAge>>25}}",
>     "is_active": "{{isActive>>true}}"
> }
> ```

### 📁 Body Tests
If the original request has a JSON body, this folder will contain tests for each field.
* **Per-Field Tests**: For each key in the JSON, tests are generated with an **empty** value, a **null** value, and with the **field absent**.
* **Type Tests**: Validates the behavior when sending an incorrect data type (e.g., a number for a string field).
* **Size Tests**: Sends strings longer than 255 characters and very large numbers.
* **Boolean Tests**: If a field is `true` or `false`, it generates tests with the **opposite value** (e.g., `true` -> `false`) and with an **invalid type** (e.g., "not_a_boolean").
* **Nested Structures**: The logic is applied recursively to objects and arrays within the body.

*(Other sections like Operation Flow, Headers Tests, etc., remain the same)*

## ▶️ How to Use

1.  Clone this repository to your local machine.
2.  Open a terminal in the project's root folder.
3.  Run the main script:
    ```sh
    python main.py
    ```
4.  The program will ask for the **folder name** to save the collections.
5.  **Paste the cURL command** you want to test. To finalize multi-line input, press `Enter` to skip a line and press `Ctrl+D` (Linux/macOS) or `Ctrl+Z`+`Enter` (Windows).
6.  Enter a **name for the Postman collection**.
7.  The program will ask for a new cURL. You can repeat the process or type `exit` to quit.