"""
Simple HTTP server to serve mock resumes for testing.
Run this on port 8888 to make resumes available via HTTP.
"""

import os
from http.server import HTTPServer, SimpleHTTPRequestHandler

class CORSRequestHandler(SimpleHTTPRequestHandler):
    """HTTP handler with CORS headers."""

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET')
        self.send_header('Content-Type', 'application/pdf')
        SimpleHTTPRequestHandler.end_headers(self)

def main():
    os.chdir('mock_resumes')
    port = 8888
    server = HTTPServer(('localhost', port), CORSRequestHandler)
    print(f"=" * 80)
    print(f"Resume Server Running on http://localhost:{port}/")
    print(f"=" * 80)
    print("\nAvailable resumes:")
    for file in sorted(os.listdir('.')):
        if file.endswith('.pdf'):
            print(f"  - http://localhost:{port}/{file}")
    print(f"\n" + "=" * 80)
    print("Press Ctrl+C to stop the server")
    print("=" * 80)
    server.serve_forever()

if __name__ == "__main__":
    main()
