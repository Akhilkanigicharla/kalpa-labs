import os
import sys

def generate_security_headers(output_dir):
    """Writes a Netlify _headers file with security headers to the specified directory."""
    if not isinstance(output_dir, str):
        raise TypeError("output_dir must be a string")
    
    os.makedirs(output_dir, exist_ok=True)
    headers_path = os.path.join(output_dir, "_headers")
    content = (
        "/*\n"
        "  Content-Security-Policy: frame-ancestors 'self'\n"
        "  X-Content-Type-Options: nosniff\n"
        "  Permissions-Policy: geolocation=()\n"
    )
    with open(headers_path, "w", encoding="utf-8") as f:
        f.write(content)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(1)
    generate_security_headers(sys.argv[1])
