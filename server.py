import os
import sys
import argparse
from mcp.server.fastmcp import FastMCP
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

# Import our custom slide generator engine
from slide_generator import parse_markdown, SlideDeckBuilder

# Initialize the FastMCP Server
mcp = FastMCP("Google Slides Generator")

SCOPES = [
    'https://www.googleapis.com/auth/presentations',
    'https://www.googleapis.com/auth/drive'
]

# Set default credentials path to ~/.gemini/credentials.json
DEFAULT_CREDENTIALS = os.path.expanduser("~/.gemini/credentials.json")
DEFAULT_TOKEN = os.path.expanduser("~/.gemini/google-slides-token.json")

def load_google_credentials(credentials_path=DEFAULT_CREDENTIALS, token_path=DEFAULT_TOKEN):
    """Loads and refreshes Google API OAuth 2.0 credentials."""
    creds = None
    # Check if we have a saved token
    if os.path.exists(token_path):
        try:
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        except Exception:
            creds = None
        
    # If no valid token exists, let the user log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                creds = None
                
        if not creds:
            if not os.path.exists(credentials_path):
                raise FileNotFoundError(
                    f"Google Cloud credentials file not found at '{os.path.abspath(credentials_path)}'.\n"
                    "To fix this:\n"
                    "1. Go to Google Cloud Console (https://console.cloud.google.com/).\n"
                    "2. Enable Google Slides and Google Drive APIs.\n"
                    "3. Go to APIs & Services > Credentials.\n"
                    "4. Create OAuth 2.0 Client credentials (Desktop App) and download the JSON file.\n"
                    "5. Place it in your ~/.gemini/ directory, named 'credentials.json'."
                )
            
            # Start the OAuth authorization flow
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
            
            # Save the token for subsequent executions
            os.makedirs(os.path.dirname(os.path.abspath(token_path)), exist_ok=True)
            with open(token_path, 'w') as token_file:
                token_file.write(creds.to_json())
                
    return creds

@mcp.tool()
def convert_markdown_to_slides(
    markdown_filepath: str,
    presentation_title: str = "Beautiful Generated Slides",
    theme_name: str = "mckinsey",
    credentials_filepath: str = DEFAULT_CREDENTIALS,
    token_filepath: str = DEFAULT_TOKEN
) -> str:
    """
    Converts a Markdown file (.md) into a highly customized, beautiful Google Slides presentation.
    
    Args:
        markdown_filepath: The absolute path to the Markdown file to convert.
        presentation_title: The name of the generated Google Slides file.
        theme_name: The style theme to use. Options: 'mckinsey' (consulting), 'academic' (serif, zero-frills), 'editorial' (warm, print-like), 'tech' (dark mode, geometric), 'zen' (strict minimalism). Defaults to 'mckinsey'.
        credentials_filepath: Optional path to the Google credentials.json (defaults to '~/.gemini/credentials.json').
        token_filepath: Optional path to local token.json for credentials cache (defaults to '~/.gemini/google-slides-token.json').
    
    Returns:
        The edit URL of the newly created Google Slides presentation.
    """
    # 1. Read Markdown content
    markdown_filepath = os.path.expanduser(markdown_filepath)
    if not os.path.isabs(markdown_filepath):
        # Resolve relative path based on workspace root
        project_root = os.path.dirname(os.path.abspath(__file__))
        markdown_filepath = os.path.join(project_root, markdown_filepath)
        
    if not os.path.exists(markdown_filepath):
        return f"Error: Markdown file not found at: {markdown_filepath}"
        
    with open(markdown_filepath, 'r', encoding='utf-8') as f:
        markdown_content = f.read()
        
    # 2. Parse Markdown into slides structures
    try:
        parsed_slides = parse_markdown(markdown_content)
    except Exception as e:
        return f"Error parsing Markdown: {str(e)}"
        
    if not parsed_slides:
        return "Error: Markdown file is empty or could not be parsed into slides."
        
    # 3. Authenticate with Google
    try:
        # Expand any tilde (~) path components
        c_path = os.path.expanduser(credentials_filepath)
        t_path = os.path.expanduser(token_filepath)
        
        dir_path = os.path.dirname(os.path.abspath(__file__))
        if not os.path.isabs(c_path):
            c_path = os.path.join(dir_path, c_path)
        if not os.path.isabs(t_path):
            t_path = os.path.join(dir_path, t_path)
            
        creds = load_google_credentials(c_path, t_path)
    except FileNotFoundError as fnf:
        return str(fnf)
    except Exception as e:
        return f"Authentication error: {str(e)}"
        
    # 4. Initialize Google Services
    try:
        slides_service = build('slides', 'v1', credentials=creds)
        drive_service = build('drive', 'v3', credentials=creds)
    except Exception as e:
        return f"Failed to initialize Google API clients: {str(e)}"
        
    # 5. Create a new presentation
    try:
        presentation_body = {'title': presentation_title}
        presentation = slides_service.presentations().create(body=presentation_body).execute()
        presentation_id = presentation.get('presentationId')
    except Exception as e:
        return f"Failed to create Google Slides presentation: {str(e)}"
        
    # 6. Generate the custom beautiful slides
    try:
        builder = SlideDeckBuilder(slides_service, theme_name=theme_name)
        presentation_url = builder.generate(parsed_slides, presentation_id)
        return f"Successfully created your presentation!\nTitle: {presentation_title}\nTheme: {theme_name}\nURL: {presentation_url}"
    except Exception as e:
        # Clean up the empty presentation if we failed during slide generation
        try:
            drive_service.files().delete(fileId=presentation_id).execute()
        except:
            pass
        return f"Error building slides: {str(e)}"

if __name__ == "__main__":
    # Support triggering one-time OAuth authentication flow easily from terminal
    parser = argparse.ArgumentParser(description="Google Slides MCP Server")
    parser.add_argument("--auth", action="store_true", help="Run the one-time Google OAuth authentication flow")
    args = parser.parse_args()
    
    if args.auth:
        print("Starting Google OAuth 2.0 authentication flow...")
        try:
            load_google_credentials()
            print("\nSuccess! Google OAuth authentication completed and token cached successfully in 'token.json'.")
            sys.exit(0)
        except Exception as e:
            print(f"\nAuthentication failed: {str(e)}")
            sys.exit(1)
            
    # Otherwise, run the FastMCP server
    mcp.run()
