"""Entry point for ABONNET ISMS."""
import os
import sys

if __name__ == "__main__":
    try:
        from app import create_app
        application = create_app(os.environ.get("FLASK_CONFIG") or "config.Config")
    except Exception as e:
        print("Failed to create app:", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
    try:
        application.run(debug=True, host="0.0.0.0", port=5000)
    except OSError as e:
        if "address already in use" in str(e).lower() or e.errno == 10048:
            print("Port 5000 is in use. Trying 5001...", file=sys.stderr)
            application.run(debug=True, host="0.0.0.0", port=5001)
        else:
            raise
