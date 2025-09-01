from test_generator import TestGenerator
import sys
import os

DEFAULT_COLLECTION_NAME = "API Test Collection"

def main():
    """Program entry point."""
    print("--- API Test Collection Generator ---")

    output_dir = input("Enter the folder name to save the collections (e.g., 'collections'): ")
    if not output_dir:
        output_dir = "postman_collections"
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Directory '{output_dir}' created successfully.")

    while True:
        print("\nPaste the cURL command and press Enter (use Ctrl+D or Ctrl+Z+Enter to finalize multi-line input).")
        print("Type 'exit' to quit the program.")
        
        lines = sys.stdin.readlines()
        curl_command = "".join(lines).replace('\\\n', ' ').strip()

        if curl_command.lower() == 'exit':
            print("Exiting the program.")
            break

        if not curl_command:
            print("No cURL command provided. Please try again.")
            continue
        
        if not curl_command.lower().startswith('curl'):
            print("❌ Error: The provided input does not look like a cURL command.")
            continue
            
        collection_name = input(f"\nType a name for your Postman collection (default: {DEFAULT_COLLECTION_NAME}): ")
        if not collection_name:
            collection_name = DEFAULT_COLLECTION_NAME

        try:
            generator = TestGenerator(curl_command, collection_name)
            builder = generator.run()

            filename = collection_name.replace(" ", "_").lower() + ".postman_collection.json"
            filepath = os.path.join(output_dir, filename)
            builder.save(filepath)

        except (ValueError, KeyError, IndexError) as e:
            print(f"\n❌ Error processing cURL command: {e}")
            print("Please check if the command is correct and if the body (if any) is a valid JSON.")
        except Exception as e:
            print(f"\n❌ An unexpected error occurred: {e}")

if __name__ == "__main__":
    main()